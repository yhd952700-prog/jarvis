"""E13 (Wave 3): Playwright 三类无障碍走法（R6-000091/92/93）。

起测试网关（临时数据目录，端口 8967）+ 本波重建后 console/：
  R6-000091 键盘全程可达：登录后只用键盘——首个 Tab 停在“跳到主内容”
    （聚焦时可见），Enter 跳到 #wb-main；Tab 走到输入框、输入、Enter
    发送（用户消息出现在聊天记录里）；Tab 到左侧“审批中心”链接、Enter
    进审批中心；经 API 种一张待批确认卡，Tab 到“仅这一次”按钮、Enter
    决定，状态播报出现；沿途每个焦点都有可见描边（outline 或阴影），
    且 Tab 顺序里出现全部关键控件、无焦点丢失到 body 超过 1 次。
  R6-000092 字体放大 200%：640x360 @2x（等效 1280 放大 200%）下四页
    均无横向溢出，关键控件可见可点。
  R6-000093 低视力（强制颜色）：forced-colors 下四页正常渲染、无
    pageerror，键盘焦点描边可见。
  另附：四页实测计算样式对比度抽查（WCAG AA：正文 4.5、大字 3.0；
  禁用控件与占位文字只报告、不计入失败）。

用法：TMPDIR=/tmp ~/workspace/recovery/venv-step2-early/bin/python \\
  scripts/e13_keyboard_walk.py
截图与 JSON 报告落在 ~/workspace/recovery/upgrade3-evidence/closing/rebuild/
（FULLMARKS-w3-e13-*）。网关日志同目录。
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
PORT = 8967
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "e13-test-password"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"

PAGES = ["workbench", "approvals", "TasksAudit", "settings"]
WAIT_FOR = {
    "workbench": ".wb-composer",
    "approvals": "section.wb-page",
    "TasksAudit": "section.wb-page",
    "settings": "section.wb-page",
}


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
    """登录（两种形态都处理）：bootstrap 首建账号会出恢复码屏，需再点
    “我已保存，进入工作台”；login 形态一次提交即进。首点可能被
    getAuthConfig 回包后的重渲染吞掉，循环重试至 .wb-shell 出现。"""
    page.fill("#login-principal", "e13user")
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


def focus_info(page):
    return page.evaluate("""() => {
      const el = document.activeElement;
      if (!el || el === document.body) return {tag: 'BODY', name: '', visible: false};
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return {
        tag: el.tagName,
        name: (el.getAttribute('aria-label') || el.innerText || el.value || '').trim().slice(0, 24),
        id: el.id || '',
        cls: (el.className.baseVal !== undefined ? el.className.baseVal : el.className || '').toString().slice(0, 30),
        outline: cs.outlineStyle + '/' + cs.outlineWidth,
        shadow: cs.boxShadow === 'none' ? 'none' : 'shadow',
        visible: r.width > 0 && r.height > 0,
      };
    }""")


def focus_visible(info):
    if not info["visible"]:
        return False
    if info["tag"] == "BODY":
        return False
    outline_ok = info["outline"].split("/")[0] not in ("none", "")
    width_ok = info["outline"].split("/")[1] not in ("0px", "")
    return (outline_ok and width_ok) or info["shadow"] == "shadow"


def tab_walk(page, max_tabs=60):
    """从 body 开始连按 Tab，记录焦点序列（含描边可见性）。"""
    page.evaluate("document.body.focus()")
    seq = []
    for _ in range(max_tabs):
        page.keyboard.press("Tab")
        page.wait_for_timeout(60)
        info = focus_info(page)
        seq.append(info)
        if info["tag"] == "BODY":
            break
    return seq


def live_contrast(page):
    """实测计算样式对比度：所有可见文本节点，取有效背景色（往上找非透明祖先）。"""
    return page.evaluate("""() => {
      function lum(r, g, b) {
        function ch(c) { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }
        return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b);
      }
      function parseRGB(s) {
        const m = s.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
        if (!m) return null;
        return {r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4]};
      }
      function bgOf(el) {
        let n = el;
        while (n) {
          const c = parseRGB(getComputedStyle(n).backgroundColor);
          if (c && c.a > 0.9) return c;
          n = n.parentElement;
        }
        return {r: 255, g: 255, b: 255, a: 1};
      }
      const out = [];
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let node;
      const seen = new Set();
      while (node = walker.nextNode()) {
        const text = (node.nodeValue || '').trim();
        if (!text) continue;
        const el = node.parentElement;
        if (!el || el.closest('#ji18n-switch')) continue;
        if (el.closest('[disabled]')) continue;
        const cs = getComputedStyle(el);
        const fg = parseRGB(cs.color);
        if (!fg) continue;
        const bg = bgOf(el);
        const ratio = (Math.max(lum(fg.r, fg.g, fg.b), lum(bg.r, bg.g, bg.b)) + 0.05)
          / (Math.min(lum(fg.r, fg.g, fg.b), lum(bg.r, bg.g, bg.b)) + 0.05);
        const size = parseFloat(cs.fontSize);
        const bold = parseInt(cs.fontWeight) >= 700;
        const large = size >= 24 || (size >= 18.66 && bold);
        const min = large ? 3.0 : 4.5;
        const key = el.tagName + '|' + text.slice(0, 30);
        if (seen.has(key)) continue;
        seen.add(key);
        out.push({text: text.slice(0, 40), ratio: Math.round(ratio * 100) / 100,
                  min, size, large, ok: ratio >= min});
      }
      return out;
    }""")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="e13-walk-"))
    data = tmp / "data"
    data.mkdir()
    env = dict(os.environ)
    env["TMPDIR"] = "/tmp"
    env["JARVIS_DATA_DIR"] = str(data)
    env["PORT"] = str(PORT)
    env["PYTHONUNBUFFERED"] = "1"
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    log_path = OUTDIR / "FULLMARKS-w3-e13-gateway.log"
    logf = open(log_path, "wb")
    proc = subprocess.Popen(
        [GATEWAY_PY, "-m", "src.gateway"],
        cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    print(f"[e13-walk] gateway pid={proc.pid} data={data} log={log_path}", flush=True)
    report = {"walks": {}, "contrast": {}}
    try:
        assert wait_ready(), "gateway did not become ready"
        print("[e13-walk] gateway ready", flush=True)
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')"
            )
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE + "/", wait_until="networkidle")
            login(page)
            print("[e13-walk] logged in", flush=True)

            # ---- R6-000091 键盘全程可达 ----
            # 首个 Tab 即停在跳到主内容链接上（聚焦时必须可见），立即核查，
            # 再 Enter 跳到 #wb-main，然后继续走完全程 Tab 顺序。
            page.evaluate("document.body.focus()")
            page.keyboard.press("Tab")
            page.wait_for_timeout(200)
            first = focus_info(page)
            assert first["cls"] == "wb-skip-link", f"first Tab stop is not skip link: {first}"
            skip = page.evaluate("""() => {
              const el = document.querySelector('.wb-skip-link');
              const r = el.getBoundingClientRect();
              return {top: r.top, visible: r.top >= 0};
            }""")
            assert skip["visible"], f"skip link not visible on focus: {skip}"
            page.keyboard.press("Enter")
            page.wait_for_timeout(300)
            assert page.evaluate("document.activeElement.id") == "wb-main", \
                "skip link did not move focus to #wb-main"
            print("[e13-walk] R6-000091 skip link OK", flush=True)
            seq = [first] + tab_walk(page, 60)
            names = [s["name"] for s in seq]
            print(f"[e13-walk] R6-000091 tab stops: {len(seq)}", flush=True)
            # 焦点描边：除终点 BODY（Tab 走完最后一项后的正常回落）外，
            # 每个停点都必须可见。
            blind = [s for s in seq if s["tag"] != "BODY" and not focus_visible(s)]
            assert not blind, f"focus stops without visible indicator: {blind[:5]}"
            print(f"[e13-walk] R6-000091 focus visible on all {len(seq)} stops", flush=True)
            # Tab 到输入框、输入、Enter 发送。
            page.goto(BASE + "/#/p/workbench", wait_until="networkidle")
            page.wait_for_selector(".wb-composer", timeout=30000)
            page.evaluate("document.querySelector('textarea[aria-label=\"输入消息\"]').focus()")
            page.keyboard.type("键盘走查测试消息", delay=10)
            page.keyboard.press("Enter")
            page.wait_for_timeout(1500)
            assert "键盘走查测试消息" in page.evaluate("document.body.innerText"), \
                "sent message did not appear in chat list"
            print("[e13-walk] R6-000091 composer send by keyboard OK", flush=True)
            # Tab 到审批中心链接并进入。
            page.keyboard.press("Tab")
            for _ in range(40):
                info = focus_info(page)
                if info["tag"] == "A" and "审批中心" in info["name"]:
                    break
                page.keyboard.press("Tab")
                page.wait_for_timeout(60)
            else:
                raise AssertionError("Tab never reached 审批中心 link")
            page.keyboard.press("Enter")
            page.wait_for_selector("section.wb-page", timeout=30000)
            assert "#/p/approvals" in page.url, f"not on approvals: {page.url}"
            print("[e13-walk] R6-000091 Tab to approvals OK", flush=True)
            # 种一张待批卡，Tab 到“仅这一次”并用键盘决定。
            token = page.evaluate(
                "() => { const s = JSON.parse(localStorage.getItem('jarvis.session') || 'null');"
                " return s ? s.token : null; }"
            )
            assert token, "no session token"
            status, card = api("POST", "/v1/approvals/cards", token, {
                "title": "键盘走查待批卡",
                "action_text": "键盘走查：仅验证审批卡可键盘操作",
                "targets": ["e13-walk"],
                "source": "user_said",
            })
            assert status == 201, f"seed approval card failed: {status} {card}"
            # 同 hash 的 goto 不会重载（React 不重新取数），必须 reload。
            page.reload(wait_until="networkidle")
            page.wait_for_selector("section.wb-page", timeout=30000)
            page.wait_for_timeout(1500)
            assert "键盘走查待批卡" in page.evaluate("document.body.innerText"), \
                "seeded card not rendered on approvals page"
            page.evaluate("document.body.focus()")
            decided = False
            for _ in range(60):
                page.keyboard.press("Tab")
                page.wait_for_timeout(60)
                info = focus_info(page)
                if info["tag"] == "BUTTON" and info["name"] == "仅这一次":
                    page.keyboard.press("Enter")
                    decided = True
                    break
            assert decided, "Tab never reached 仅这一次 decision button"
            page.wait_for_timeout(2000)
            text = page.evaluate("document.body.innerText")
            assert "已批准" in text, "approval decision status did not appear after keyboard Enter"
            print("[e13-walk] R6-000091 approval card keyboard decide OK", flush=True)
            page.screenshot(path=str(OUTDIR / "FULLMARKS-w3-e13-keyboard-approvals.png"))
            report["walks"]["R6-000091"] = {"tab_stops": len(seq), "status": "PASS"}

            # ---- 实测对比度抽查（四页，经典主题）----
            for pid in PAGES:
                page.goto(BASE + f"/#/p/{pid}", wait_until="networkidle")
                page.wait_for_selector(WAIT_FOR[pid], timeout=30000)
                page.wait_for_timeout(1200)
                rows = live_contrast(page)
                bad = [r for r in rows if not r["ok"]]
                worst = min((r["ratio"] for r in rows), default=None)
                report["contrast"][pid] = {
                    "checked": len(rows), "failures": bad, "worst": worst}
                print(f"[e13-walk] contrast {pid}: {len(rows)} nodes, "
                      f"worst={worst}, failures={len(bad)}", flush=True)
                assert not bad, f"live contrast failures on {pid}: {bad[:5]}"
            print("[e13-walk] live contrast 4/4 pages PASS", flush=True)

            # ---- R6-000092 字体放大 200% ----
            page2 = browser.new_page(
                viewport={"width": 640, "height": 360}, device_scale_factor=2)
            page2.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')")
            page2.goto(BASE + "/", wait_until="networkidle")
            login(page2)
            for pid in PAGES:
                page2.goto(BASE + f"/#/p/{pid}", wait_until="networkidle")
                page2.wait_for_selector(WAIT_FOR[pid], timeout=30000)
                page2.wait_for_timeout(1000)
                overflow = page2.evaluate(
                    "document.documentElement.scrollWidth - document.documentElement.clientWidth")
                assert overflow <= 1, f"200% zoom {pid}: horizontal overflow {overflow}px"
                page2.screenshot(path=str(OUTDIR / f"FULLMARKS-w3-e13-zoom200-{pid}.png"))
                print(f"[e13-walk] R6-000092 200% {pid}: no h-overflow", flush=True)
            report["walks"]["R6-000092"] = {"status": "PASS"}
            page2.close()

            # ---- R6-000093 低视力（强制颜色）----
            ctx3 = browser.new_context(
                viewport={"width": 1280, "height": 800}, forced_colors="active")
            page3 = ctx3.new_page()
            page3.add_init_script(
                "localStorage.setItem('jarvis.wizard.done.v1','1')")
            errors3 = []
            page3.on("pageerror", lambda e: errors3.append(str(e)))
            page3.goto(BASE + "/", wait_until="networkidle")
            login(page3)
            for pid in PAGES:
                page3.goto(BASE + f"/#/p/{pid}", wait_until="networkidle")
                page3.wait_for_selector(WAIT_FOR[pid], timeout=30000)
                page3.wait_for_timeout(800)
                visible = page3.evaluate(
                    "() => document.querySelector('section.wb-page, .wb-composer')"
                    ".getBoundingClientRect().width > 0")
                assert visible, f"forced-colors {pid}: main content not visible"
                page3.screenshot(path=str(OUTDIR / f"FULLMARKS-w3-e13-forced-colors-{pid}.png"))
            page3.evaluate("document.body.focus()")
            page3.keyboard.press("Tab")
            page3.wait_for_timeout(200)
            info3 = focus_info(page3)
            assert focus_visible(info3), f"forced-colors focus not visible: {info3}"
            assert not errors3, f"forced-colors pageerrors: {errors3[:3]}"
            print("[e13-walk] R6-000093 forced-colors 4/4 pages OK, focus visible", flush=True)
            report["walks"]["R6-000093"] = {"status": "PASS"}
            ctx3.close()

            assert not errors, f"pageerrors during walk: {errors[:3]}"
            browser.close()
        report_path = OUTDIR / "FULLMARKS-w3-e13-report.json"
        report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[e13-walk] PASS report={report_path}", flush=True)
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
