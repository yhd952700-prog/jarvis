"""E12 (Wave 3): Playwright 双语验证。

起测试网关（临时数据目录，端口 8962）+ 本波重建后 console/：
  1. 首启 bootstrap 建机主账号并登录（走真实 UI，中文默认）。
  2. 中文模式：工作台 / 审批中心 / 全部任务与审计 / 总览 / 设置
     各截图一张，断言每页都有中文（页面确实渲染了中文原文）。
  3. 调叠加层 window.__jarvisSetLang('en') 切英文（与设置页语言
     开关同一入口、同一 localStorage 键 jarvis.lang.v1）。
  4. 英文模式：同 5 页各截图一张，断言可见文本零中文残留。
     豁免只有语言浮钮 #ji18n-switch 本身（EN 模式下它故意显示
     “中文”，即切回中文的入口）；品牌名 Jarvis 是拉丁字母，不在
     中文检测范围内。
  5. 在设置页点中文按钮切回中文，断言中文恢复（设置语言开关
     端到端可用）。

用法：TMPDIR=/tmp ~/workspace/recovery/venv-step2-early/bin/python \\
  scripts/e12_bilingual_check.py
截图与 JSON 报告落在 ~/workspace/recovery/upgrade3-evidence/closing/rebuild/
（FULLMARKS-w3-e12-*）。网关日志同目录。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave3-e11e14")
OUTDIR = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild")
PORT = 8962
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "e12-test-password"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"

PAGES = ["workbench", "approvals", "TasksAudit", "Overview", "settings"]
# 工作台根是 div.wb-shell（内含 .wb-composer），其余四页根是 section.wb-page。
WAIT_FOR = {
    "workbench": ".wb-composer",
    "approvals": "section.wb-page",
    "TasksAudit": "section.wb-page",
    "Overview": "section.wb-page",
    "settings": "section.wb-page",
}
# 中文（含全角标点）检测：CJK 统一表意 + 扩展 + 兼容 + 全角形 + CJK 标点。
# U+3000 表意空格是排版空白、不算中文残留，故从检测中排除（\u3001 起）。
CJK = re.compile(r"[\u2e80-\u2fff\u3001-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")


def wait_ready(timeout=120.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/v1/ready", timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def visible_text(page):
    """去掉语言浮钮后的 body 可见文本（浮钮在 EN 下故意显示“中文”）。"""
    return page.evaluate(
        """() => {
          const el = document.querySelector('#ji18n-switch');
          const clone = document.body.cloneNode(true);
          const sw = clone.querySelector('#ji18n-switch');
          if (sw) sw.remove();
          return clone.innerText || '';
        }"""
    )


def check_page(page, page_id, lang, results):
    page.goto(BASE + f"/#/p/{page_id}", wait_until="networkidle")
    page.wait_for_selector(WAIT_FOR[page_id], timeout=30000)
    page.wait_for_timeout(1500)
    shot = OUTDIR / f"FULLMARKS-w3-e12-{lang}-{page_id}.png"
    page.screenshot(path=str(shot))
    text = visible_text(page)
    hits = CJK.findall(text)
    results.append({
        "page": page_id, "lang": lang,
        "cjk_chars": len(hits),
        "cjk_sample": "".join(hits[:20]),
        "screenshot": shot.name,
    })
    print(f"[e12-pw] {lang} {page_id}: CJK={len(hits)}"
          + (f" sample={''.join(hits[:12])!r}" if hits else ""), flush=True)
    return text


def main():
    tmp = Path(tempfile.mkdtemp(prefix="e12-pw-"))
    data = tmp / "data"
    data.mkdir()
    env = dict(os.environ)
    env["TMPDIR"] = "/tmp"
    env["JARVIS_DATA_DIR"] = str(data)
    env["PORT"] = str(PORT)
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    log_path = OUTDIR / "FULLMARKS-w3-e12-gateway.log"
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        [GATEWAY_PY, "-m", "src.gateway"],
        cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    print(f"[e12-pw] gateway pid={proc.pid} data={data} log={log_path}", flush=True)
    results = []
    try:
        assert wait_ready(), "gateway did not become ready"
        print("[e12-pw] gateway ready", flush=True)
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')"
            )
            page.on("pageerror", lambda e: print(f"[e12-pw] PAGEERROR: {e}", flush=True))
            page.goto(BASE + "/", wait_until="networkidle")
            page.fill("#login-principal", "e12user")
            page.fill("#login-password", PASSWORD)
            page.click(".os-login-card .wb-primary-btn")
            page.click(".os-login-card .wb-primary-btn", timeout=15000)
            page.wait_for_selector(".wb-shell", timeout=30000)
            print("[e12-pw] logged in, workbench visible", flush=True)

            # 1. 中文模式：每页应有中文（sanity：页面确实渲染了中文原文）。
            for pid in PAGES:
                text = check_page(page, pid, "zh", results)
                assert CJK.search(text), f"ZH page {pid} has no CJK at all"

            # 2. 切英文（与设置页开关同一入口）。当前页是设置页，其根
            # 是 section.wb-page（.wb-shell 只在工作台存在）。
            page.evaluate("window.__jarvisSetLang('en')")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1000)
            assert page.evaluate(
                "localStorage.getItem('jarvis.lang.v1')"
            ) == "en", "lang key did not switch to en"

            # 3. 英文模式：同 5 页零中文残留。
            for pid in PAGES:
                text = check_page(page, pid, "en", results)
                hits = CJK.findall(text)
                assert not hits, (
                    f"EN page {pid} still has CJK: {''.join(hits[:40])!r}"
                )

            # 4. 设置页中文按钮切回中文（语言开关端到端）。
            page.goto(BASE + "/#/p/settings", wait_until="networkidle")
            page.wait_for_selector("#settings-language", timeout=30000)
            page.click("#settings-language button:first-of-type")
            page.wait_for_selector("#settings-language", timeout=30000)
            page.wait_for_timeout(1000)
            assert page.evaluate(
                "localStorage.getItem('jarvis.lang.v1')"
            ) == "zh", "lang key did not switch back to zh"
            text = visible_text(page)
            assert CJK.search(text), "settings page has no CJK after switching back"
            print("[e12-pw] settings language switch round-trip OK", flush=True)
            browser.close()
        report = OUTDIR / "FULLMARKS-w3-e12-report.json"
        report.write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[e12-pw] PASS report={report}", flush=True)
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        logf.close()


if __name__ == "__main__":
    sys.exit(main())
