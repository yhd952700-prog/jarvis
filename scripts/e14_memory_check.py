"""E14 (Wave 3): Playwright 记忆页 + 删除预览验证。

起测试网关（临时数据目录，端口 8970）+ 本波重建后 console/：
  1. 首启 bootstrap 建机主账号并登录（走真实 UI）。
  2. 经 API 种一条记忆 + 一条决定规则。
  3. #/p/Memory：时间线出现种子记忆、决定规则出现、分层计数出现。
  4. 点“导出 JSON”：下载文件内容含种子记忆文本。
  5. 点记忆卡“遗忘”两次（两步确认），重载后该条记忆消失。
  6. #/p/MyData：点“预览删除范围”，dry_run 对话框出现且含计数
     （只预览，不执行真删除；真删除由后端单测覆盖）。
  7. 切 EN：Memory 与 MyData 两页可见文本零中文残留（浮钮豁免）。

用法：TMPDIR=/tmp ~/workspace/recovery/venv-step2-early/bin/python \\
  scripts/e14_memory_check.py
截图与 JSON 报告落在 ~/workspace/recovery/upgrade3-evidence/closing/rebuild/
（FULLMARKS-w3-e14-*）。网关日志同目录。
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
PORT = 8970
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "e14-test-password"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"
SEED_TEXT = "e14check-seed-memory-remind-me-to-bring-my-notebook-before-meetings"
SEED_TRIGGER = "e14check-seed-decision-meeting"
CJK = re.compile(r"[\u2e80-\u2fff\u3001-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")


def wait_ready(timeout=600.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/v1/ready", timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def api(method, path, token, body=None):
    req = urllib.request.Request(
        f"{BASE}{path}",
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "X-Jarvis-Token": f"Bearer {token}",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read() or b"{}")


def login(page):
    page.fill("#login-principal", "e14user")
    page.fill("#login-password", PASSWORD)
    for _ in range(4):
        if page.locator(".wb-shell").count():
            return
        btn = page.locator(".os-login-card .wb-primary-btn")
        if btn.count() and btn.is_enabled():
            btn.click(timeout=5000)
        try:
            page.wait_for_selector(".wb-shell", timeout=15000)
            return
        except Exception:
            continue
    page.wait_for_selector(".wb-shell", timeout=30000)


def visible_text(page):
    return page.evaluate(
        """() => {
          const clone = document.body.cloneNode(true);
          const sw = clone.querySelector('#ji18n-switch');
          if (sw) sw.remove();
          return clone.innerText || '';
        }"""
    )


def main():
    tmp = Path(tempfile.mkdtemp(prefix="e14-check-"))
    data = tmp / "data"
    data.mkdir()
    env = dict(os.environ)
    env["TMPDIR"] = "/tmp"
    env["JARVIS_DATA_DIR"] = str(data)
    env["PORT"] = str(PORT)
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    log_path = OUTDIR / "FULLMARKS-w3-e14-gateway.log"
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        [GATEWAY_PY, "-m", "src.gateway"],
        cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    print(f"[e14-check] gateway pid={proc.pid} data={data} log={log_path}", flush=True)
    try:
        assert wait_ready(), "gateway did not become ready"
        print("[e14-check] gateway ready", flush=True)
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')"
            )
            page.on("pageerror", lambda e: print(f"[e14-check] PAGEERROR: {e}", flush=True))
            page.goto(BASE + "/", wait_until="networkidle")
            login(page)
            print("[e14-check] logged in", flush=True)
            token = page.evaluate(
                "() => { const s = JSON.parse(localStorage.getItem('jarvis.session') || 'null');"
                " return s ? s.token : null; }"
            )
            assert token, "no session token"
            status, entry = api("POST", "/v1/memory/entries", token, {
                "text": SEED_TEXT, "source": "e14-check", "tags": ["e14-check"]})
            assert status == 201, f"seed memory failed: {status} {entry}"
            entry_id = entry["entry"]["id"]
            status, rule = api("POST", "/v1/memory/decisions", token, {
                "trigger": SEED_TRIGGER, "action": "auto-remind to bring the notebook"})
            assert status == 201, f"seed decision failed: {status} {rule}"
            print("[e14-check] seeded entry + decision", flush=True)

            # 记忆页：时间线 / 决定规则 / 分层计数。
            page.goto(BASE + "/#/p/Memory", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            text = visible_text(page)
            assert SEED_TEXT in text, "seed memory not in timeline"
            assert SEED_TRIGGER in text, "seed decision not rendered"
            assert "长期记忆" in text, "layers summary missing"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w3-e14-zh-Memory.png"))
            print("[e14-check] memory timeline + decisions + layers OK", flush=True)

            # 导出 JSON：下载内容含种子文本。
            with page.expect_download(timeout=15000) as dl_info:
                page.get_by_text("导出 JSON", exact=True).click()
            download = dl_info.value
            path = tmp / download.suggested_filename
            download.save_as(path)
            content = path.read_text(encoding="utf-8")
            assert SEED_TEXT in content, "exported JSON lacks seed memory"
            print(f"[e14-check] export JSON OK ({download.suggested_filename})", flush=True)

            # 遗忘：两步确认，重载后消失。
            card = page.locator(".a3-card", has_text=SEED_TEXT)
            assert card.count() == 1, "seed card not found"
            card.get_by_text("遗忘", exact=True).click()
            page.wait_for_timeout(300)
            card.get_by_text("确认遗忘？", exact=True).click()
            page.wait_for_timeout(1000)
            page.reload(wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            assert SEED_TEXT not in visible_text(page), "forgotten memory still listed"
            print("[e14-check] forget two-step OK", flush=True)

            # MyData 删除预览（dry_run，不执行真删除）。
            page.goto(BASE + "/#/p/MyData", wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            page.get_by_text("预览删除范围", exact=True).click()
            page.wait_for_selector(".wb-dialog", timeout=15000)
            dlg = page.locator(".wb-dialog").inner_text()
            assert "删除" in dlg, "delete preview dialog empty"
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w3-e14-zh-MyData.png"))
            print("[e14-check] delete preview dialog OK", flush=True)
            page.get_by_text("取消", exact=True).click()

            # EN：两页零中文残留。
            page.evaluate("window.__jarvisSetLang('en')")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1000)
            for pid in ["Memory", "MyData"]:
                page.goto(BASE + f"/#/p/{pid}", wait_until="networkidle")
                page.wait_for_selector("section.wb-page", timeout=30000)
                page.wait_for_timeout(1200)
                text = visible_text(page)
                hits = CJK.findall(text)
                assert not hits, f"EN {pid} still has CJK: {''.join(hits[:40])!r}"
                page.screenshot(path=str(OUTDIR / f"FULLMARKS-w3-e14-en-{pid}.png"))
                print(f"[e14-check] EN {pid}: CJK=0", flush=True)
            browser.close()
        print("[e14-check] PASS", flush=True)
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
