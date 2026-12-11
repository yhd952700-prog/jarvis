"""Wave 5 B 线运行时探针：P2(a) 自动刷新 + P2(e)② 舞台几何。

真实网关（临时数据目录，端口 8973）+ 重建后 console/：
  几何：未来态 1440×900 未选/选 Bot、1280、1150（藏舞台）、390；
        经典态无舞台；classic 重载后侧栏切未来 -> 重载建舞台/#jf-tabs。
  刷新：access 失效重载静默续期（并发合并计数）、连续两次、
        refresh 吊销回登录、网络失败不清会话后恢复、锁定不刷新+
        解锁恢复、记住我/仅本标签页存储与新标签页寿命。
截图 + JSON 报告落 upgrade3-evidence/closing/rebuild/w5-frontend-evidence/。
Usage: TMPDIR=/tmp ~/workspace/recovery/.venv-pw/bin/python scripts/w5_frontend_check.py
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path

REPO = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave5-frontend")
OUT = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild/w5-frontend-evidence")
PORT = 8973
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "W5Probe!2026x"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"
results, pageerrors = {}, []

def wait_ready(timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"{BASE}/v1/ready", timeout=3) as r:
                if r.status == 200: return True
        except Exception: time.sleep(1)
    return False

def api(method, path, token=None, payload=None):
    req = urllib.request.Request(f"{BASE}{path}", method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}", "X-Jarvis-Token": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

GEOM_JS = """() => {
  const rect = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom,
            display: getComputedStyle(el).display}; };
  const overlap = (a, b) => (!a || !b) ? null :
    Math.max(0, Math.min(a.right, b.right) - Math.max(a.x, b.x)) *
    Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.y, b.y));
  const stage = rect(document.getElementById('jf-stage'));
  const mascot = rect(document.querySelector('.jf-mascot-wrap img'));
  const main = rect(document.querySelector('.wb-main'));
  const chat = rect(document.querySelector('.wb-chat'));
  return {stage, mascot, main, chat,
    mascot_main_overlap: overlap(mascot, main),
    stage_main_overlap: overlap(stage, main),
    mascot_chat_overlap: overlap(mascot, chat),
    has_tabs: !!document.getElementById('jf-tabs'),
    jf_on: document.body.classList.contains('jf-on'),
    vw: innerWidth, vh: innerHeight};
}"""

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="w5-pw-")); data = tmp / "data"; data.mkdir()
    env = dict(os.environ, TMPDIR="/tmp", JARVIS_DATA_DIR=str(data), PORT=str(PORT),
               PYTHONUNBUFFERED="1", JARVIS_PORT_AUTO_SWITCH="0", LIUHAO_PORT_AUTO_SWITCH="0")
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    logf = open(OUT / "w5-gateway.log", "wb")
    proc = subprocess.Popen([GATEWAY_PY, "-m", "src.gateway"], cwd=REPO, env=env,
                            stdout=logf, stderr=subprocess.STDOUT)
    print(f"[w5] gateway pid={proc.pid}", flush=True)
    try:
        assert wait_ready(), "gateway not ready"
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            refresh_reqs = []
            page.on("request", lambda r: refresh_reqs.append(r.url) if "/v1/auth/refresh" in r.url else None)
            page.on("pageerror", lambda e: pageerrors.append(str(e)))
            page.add_init_script("localStorage.setItem('jarvis.wizard.done.v1','1')")
            page.goto(BASE + "/", wait_until="networkidle")
            page.fill("#login-principal", "w5user"); page.fill("#login-password", PASSWORD)
            page.click(".os-login-card .wb-primary-btn")
            page.wait_for_timeout(4000)
            # bootstrap 恢复码页或直接进工作台
            if page.locator(".os-recovery").count():
                page.click(".os-login-card .wb-primary-btn")
            page.wait_for_selector(".wb-shell", timeout=30000)
            page.wait_for_timeout(2500)
            results["bootstrap_login"] = True
            sess = page.evaluate("() => ({local: !!localStorage.getItem('jarvis.session'), tab: !!sessionStorage.getItem('jarvis.session.tab')})")
            results["remember_default_local"] = sess
            assert sess["local"] and not sess["tab"]

            # ---- 几何：未来 1440 未选 Bot ----
            g = page.evaluate(GEOM_JS); results["geom_future_1440_unselected"] = g
            page.screenshot(path=str(OUT / "01-future-1440-unselected.png"))
            print("[w5] geom1440", json.dumps(g), flush=True)
            assert g["jf_on"] and g["stage"] and g["stage"]["display"] != "none", g  # 未选 Bot 无 .wb-right，#jf-tabs 随详情面板出现
            assert g["mascot_main_overlap"] == 0 and g["stage_main_overlap"] == 0, g

            # ---- 选 Bot（API 建 Bot 后点选）----
            token = page.evaluate("() => JSON.parse(localStorage.getItem('jarvis.session')).token")
            st, bot = api("POST", "/v1/workbench/bots", token, {"name": "W5探针Bot", "description": "probe"})
            results["bot_create_status"] = st
            page.reload(wait_until="networkidle"); page.wait_for_selector(".wb-shell"); page.wait_for_timeout(2500)
            item = page.locator("text=W5探针Bot").first
            if item.count(): item.click(); page.wait_for_timeout(1500)
            det = page.locator("button:has-text('查看详情')").first
            if det.count(): det.click(); page.wait_for_timeout(2000)
            g = page.evaluate(GEOM_JS); results["geom_future_1440_selected"] = g
            page.screenshot(path=str(OUT / "02-future-1440-selected.png"))
            assert g["mascot_main_overlap"] == 0 and g["stage_main_overlap"] == 0, g

            # ---- 窄视口 ----
            for w, h, name in [(1280, 800, "1280"), (1150, 800, "1150"), (390, 844, "390")]:
                page.set_viewport_size({"width": w, "height": h}); page.wait_for_timeout(900)
                g = page.evaluate(GEOM_JS); results[f"geom_future_{name}"] = g
                page.screenshot(path=str(OUT / f"03-future-{name}.png"))
                if name == "1280":
                    assert g["stage"]["display"] != "none" and g["stage_main_overlap"] == 0, g
                if name == "1150":
                    assert g["stage"]["display"] == "none", g  # 藏舞台带
            page.set_viewport_size({"width": 1440, "height": 900}); page.wait_for_timeout(600)

            # ---- 经典态 + classic 重载后侧栏切未来（关联缺陷）----
            page.evaluate("() => localStorage.setItem('jarvis.theme.mode.v1','classic')")
            page.reload(wait_until="networkidle"); page.wait_for_selector(".wb-shell"); page.wait_for_timeout(2000)
            g = page.evaluate(GEOM_JS); results["geom_classic_1440"] = g
            page.screenshot(path=str(OUT / "04-classic-1440.png"))
            assert not g["jf_on"] and g["stage"] is None
            page.click(".wb-theme-btn")  # 切换未来外观 -> 应重载并建舞台
            page.wait_for_selector("#jf-stage", state="attached", timeout=30000)
            page.wait_for_timeout(2500)
            g = page.evaluate(GEOM_JS); results["geom_classic_to_future"] = g
            page.screenshot(path=str(OUT / "05-classic-to-future.png"))
            assert g["jf_on"] and g["stage_main_overlap"] == 0, g

            # ---- 刷新：access 失效重载静默续期 + 并发合并计数 ----
            def break_access():
                page.evaluate("""() => { const k = localStorage.getItem('jarvis.session') ? 'jarvis.session' : null;
                  const s = JSON.parse(localStorage.getItem(k)); s.token = 'bogus-access';
                  s.expiresAt = Math.floor(Date.now()/1000) - 60;
                  localStorage.setItem(k, JSON.stringify(s)); return s.refreshToken; }""")
            for round_no in (1, 2):  # 连续两次刷新
                before = len(refresh_reqs); break_access()
                page.reload(wait_until="networkidle")
                page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(2000)
                used = len(refresh_reqs) - before
                tok = page.evaluate("() => JSON.parse(localStorage.getItem('jarvis.session')).token")
                results[f"refresh_round{round_no}"] = {"refresh_requests": used, "token_rotated": tok != "bogus-access"}
                assert tok != "bogus-access" and used >= 1
            page.screenshot(path=str(OUT / "06-after-refresh.png"))

            # ---- 网络失败：refresh 被 abort -> 会话保留；恢复后重载成功 ----
            break_access()
            page.route("**/v1/auth/refresh", lambda r: r.abort())
            page.reload(wait_until="networkidle"); page.wait_for_timeout(2500)
            kept = page.evaluate("() => !!localStorage.getItem('jarvis.session')")
            results["refresh_network_fail_session_kept"] = kept
            assert kept, "network failure must not clear session"
            page.unroute("**/v1/auth/refresh")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(1500)
            results["refresh_network_recovered"] = True

            # ---- 锁定不刷新 + 解锁恢复 ----
            token = page.evaluate("() => JSON.parse(localStorage.getItem('jarvis.session')).token")
            st, _ = api("POST", "/v1/auth/lock", token, {})
            results["lock_status"] = st
            before = len(refresh_reqs)
            page.reload(wait_until="networkidle"); page.wait_for_timeout(3500)
            locked_ui = page.evaluate("() => document.body.innerText.includes('解锁') || !!document.querySelector('.os-lock, .wb-lock, [class*=lock]')")
            results["locked_refresh_requests"] = len(refresh_reqs) - before
            results["locked_ui_seen"] = locked_ui
            page.screenshot(path=str(OUT / "07-locked.png"))
            assert len(refresh_reqs) - before == 0, "refresh while locked!"
            pw = page.locator("input[type=password]").first
            if pw.count():
                pw.fill(PASSWORD)
                page.locator("button:has-text('解锁继续')").first.click()
                page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(1500)
                results["unlock_recovered"] = True
            page.screenshot(path=str(OUT / "08-unlocked.png"))

            # ---- refresh 吊销 -> 回登录 ----
            sess = page.evaluate("() => JSON.parse(localStorage.getItem('jarvis.session'))")
            st, _ = api("POST", "/v1/auth/logout", sess["token"], {"refresh_token": sess["refreshToken"]})
            results["logout_revoke_status"] = st
            break_access()
            page.reload(wait_until="networkidle"); page.wait_for_timeout(3000)
            login_seen = page.locator("#login-principal").count() > 0
            cleared = page.evaluate("() => !localStorage.getItem('jarvis.session')")
            results["revoked_back_to_login"] = {"login_seen": login_seen, "session_cleared": cleared}
            page.screenshot(path=str(OUT / "09-revoked-login.png"))
            assert login_seen and cleared

            # ---- 仅本标签页：未勾记住我 ----
            page.fill("#login-principal", "w5user"); page.fill("#login-password", PASSWORD)
            page.uncheck(".os-remember input[type=checkbox]")
            page.click(".os-login-card .wb-primary-btn")
            page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(2000)
            sess = page.evaluate("() => ({local: !!localStorage.getItem('jarvis.session'), tab: !!sessionStorage.getItem('jarvis.session.tab')})")
            results["tab_only_storage"] = sess
            assert sess["tab"] and not sess["local"]
            page.evaluate("""() => { const s = JSON.parse(sessionStorage.getItem('jarvis.session.tab'));
              s.token='bogus-access'; s.expiresAt=Math.floor(Date.now()/1000)-60;
              sessionStorage.setItem('jarvis.session.tab', JSON.stringify(s)); }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(1500)
            sess = page.evaluate("() => ({local: !!localStorage.getItem('jarvis.session'), tab: !!sessionStorage.getItem('jarvis.session.tab'), token: JSON.parse(sessionStorage.getItem('jarvis.session.tab')).token})")
            results["tab_only_refresh_keeps_tab"] = sess
            assert sess["tab"] and not sess["local"] and sess["token"] != "bogus-access"
            # 新标签页：仅本标签页会话不跨标签页
            page2 = ctx.new_page(); page2.goto(BASE + "/", wait_until="networkidle"); page2.wait_for_timeout(2500)
            results["tab_only_new_tab_login"] = page2.locator("#login-principal").count() > 0
            assert results["tab_only_new_tab_login"]
            page2.close()

            # ---- 记住我跨标签页 ----
            page.evaluate("() => { sessionStorage.removeItem('jarvis.session.tab'); }")
            page.reload(wait_until="networkidle"); page.wait_for_timeout(2000)
            page.fill("#login-principal", "w5user"); page.fill("#login-password", PASSWORD)
            page.click(".os-login-card .wb-primary-btn")
            page.wait_for_selector(".wb-shell", timeout=30000); page.wait_for_timeout(1500)
            page3 = ctx.new_page(); page3.goto(BASE + "/", wait_until="networkidle")
            page3.wait_for_selector(".wb-shell", timeout=30000); page3.wait_for_timeout(1500)
            results["remember_new_tab_authed"] = True
            page3.close()
            results["pageerrors"] = pageerrors
            browser.close()
        print(json.dumps(results, ensure_ascii=False, indent=1)[:4000])
        (OUT / "w5-report.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
        assert not pageerrors, pageerrors
        print("[w5] ALL PASS")
    finally:
        proc.terminate()
        try: proc.wait(timeout=15)
        except Exception: proc.kill()
        print(f"[w5] gateway pid={proc.pid} stopped rc={proc.returncode}")

if __name__ == "__main__":
    main()
