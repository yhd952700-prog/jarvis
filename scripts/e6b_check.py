"""E6B (Wave 5 A2): Playwright runtime check, port 8972, temp data dir.
Usage: TMPDIR=/tmp ~/workspace/recovery/venv-v6/bin/python scripts/e6b_check.py s1|s2
Evidence JSON + screenshots in upgrade3-evidence/closing/rebuild/ (FULLMARKS-w5-e6b-*).
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
OUTDIR = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild")
PORT = 8972
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "E6bTest!2345"
NEWPASSWORD = "E6bTest!6789"
GATEWAY_PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"
PHASE = sys.argv[1] if len(sys.argv) > 1 else "s1"
results = {}
errors = []
def check(name, cond, detail=""):
    results[name] = {"pass": bool(cond), "detail": str(detail)[:300]}
    print(f"[e6b-{PHASE}] {'PASS' if cond else 'FAIL'} {name} {detail}", flush=True)
    return bool(cond)
def api(method, path, token=None, payload=None):
    req = urllib.request.Request(f"{BASE}{path}", method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")
def wait_ready(timeout=150.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/v1/ready", timeout=3) as r:
                if r.status == 200: return True
        except Exception: time.sleep(1)
    return False
def text(page): return page.evaluate("() => document.body.innerText || ''")
def goto(page, hash_):
    page.goto(BASE + "/#/" + hash_, wait_until="networkidle")
    page.wait_for_timeout(1200)
def main():
    tmp = Path(tempfile.mkdtemp(prefix="e6b-pw-")); data = tmp / "data"; data.mkdir()
    env = dict(os.environ); env.update(TMPDIR="/tmp", JARVIS_DATA_DIR=str(data),
        PORT=str(PORT), PYTHONUNBUFFERED="1", JARVIS_PORT_AUTO_SWITCH="0",
        LIUHAO_PORT_AUTO_SWITCH="0")
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    logf = open(OUTDIR / f"FULLMARKS-w5-e6b-{PHASE}-gateway.log", "wb")
    proc = subprocess.Popen([GATEWAY_PY, "-m", "src.gateway"], cwd=REPO, env=env,
                            stdout=logf, stderr=subprocess.STDOUT)
    print(f"[e6b-{PHASE}] gateway pid={proc.pid}", flush=True)
    try:
        assert wait_ready(), "gateway not ready"
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                      permissions=["notifications"])
            page = ctx.new_page()
            page.add_init_script("localStorage.setItem('jarvis.wizard.done.v1','1')")
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE + "/", wait_until="networkidle")
            page.fill("#login-principal", "e6buser"); page.fill("#login-password", PASSWORD)
            page.click(".os-login-card .wb-primary-btn")
            page.wait_for_timeout(1500)
            if page.query_selector(".os-login-card .wb-primary-btn"):
                try: page.click(".os-login-card .wb-primary-btn", timeout=5000)
                except Exception: pass
            page.wait_for_selector(".wb-shell", timeout=30000)
            check("login-bootstrap", True)
            _, login = api("POST", "/v1/auth/login", payload={"principal": "e6buser", "secret": PASSWORD})
            token = login.get("access_token") or login.get("token")
            check("api-token", bool(token))
            if PHASE == "s1": run_s1(page, token)
            else: run_s2(page, token)
            check("zero-pageerror", len(errors) == 0, errors[:3])
            browser.close()
    finally:
        proc.terminate()
        try: proc.wait(timeout=15)
        except Exception: proc.kill()
    passed = sum(1 for v in results.values() if v["pass"])
    report = {"phase": PHASE, "passed": passed, "total": len(results), "results": results}
    (OUTDIR / f"FULLMARKS-w5-e6b-{PHASE}-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"[e6b-{PHASE}] RESULT {passed}/{len(results)}")
    return 0 if passed == len(results) else 1
def run_s1(page, token):
    for kind, title in [("done", "E6B甲任务完成"), ("stuck", "E6B乙卡住"), ("needs_decision", "E6B丙拍板")]:
        st, _ = api("POST", "/v1/a2a/notifications", token, {"kind": kind, "title": title, "body": "正文" + title})
        assert st == 200, st
    goto(page, "p/Notifications"); t = text(page)
    check("566-list", all(x in t for x in ["E6B甲任务完成", "E6B乙卡住", "E6B丙拍板"]))
    page.click("button:has-text('卡住了')"); page.wait_for_timeout(600); t = text(page)
    check("570-filter", "E6B乙卡住" in t and "E6B甲任务完成" not in t)
    page.click("button:has-text('全部')"); page.wait_for_timeout(600)
    page.fill("[aria-label='搜索通知']", "不存在的词xyz"); page.wait_for_timeout(600)
    check("570-search-empty", "这个筛选下没有通知" in text(page))
    page.fill("[aria-label='搜索通知']", ""); page.wait_for_timeout(600)
    page.click("[aria-label='标为已读 E6B甲任务完成']"); page.wait_for_timeout(1500)
    _, lst = api("GET", "/v1/a2a/notifications", token)
    acked = {n["title"]: n["acked"] for n in lst["notifications"]}
    check("567-ack", acked.get("E6B甲任务完成") is True, acked)
    page.click("button:has-text('全部已读')"); page.wait_for_timeout(1500)
    _, lst = api("GET", "/v1/a2a/notifications?only_unacked=true", token)
    check("569-ack-all", len(lst["notifications"]) == 0, lst.get("counts"))
    page.click("[aria-label='删除通知 E6B乙卡住']"); page.wait_for_timeout(1500)
    _, lst = api("GET", "/v1/a2a/notifications", token)
    check("568-delete", all(n["title"] != "E6B乙卡住" for n in lst["notifications"]))
    st, r = api("DELETE", "/v1/a2a/notifications/nope-id", token)
    check("568-delete-missing-fault", st == 200 and r.get("deleted") is False, (st, r))
    page.check("[aria-label='通知声音']"); page.click("button:has-text('试听提示音')"); page.wait_for_timeout(500)
    check("571-sound", "已播放测试提示音" in text(page))
    page.check("[aria-label='启用免打扰']"); page.wait_for_timeout(500)
    check("572-dnd", "免打扰已开" in text(page))
    t = text(page)
    check("573-push-honest", "手机真推送属 W12" in t and "浏览器通知" in t)
    page.fill("[aria-label='通知邮箱']", "a@example.com")
    page.click("button:has-text('保存邮箱')"); page.wait_for_timeout(500)
    check("574-email-honest", "邮件未接入" in text(page))
    check("575-record", "通知记录（575）" in text(page) and "导出通知记录" in text(page))
    page.screenshot(path=str(OUTDIR / "FULLMARKS-w5-e6b-s1-notifications.png"))
    goto(page, "p/settings"); t = text(page)
    check("556-565-headings", all(x in t for x in ["通知设置（556）", "日期格式（557）", "时区设置（558）",
        "字体设置（559）", "快捷键设置（560）", "数据设置（561）", "隐私设置（562）", "关于（563）",
        "检查更新（564）", "反馈入口（565）", "账号设置（551）"]))
    page.select_option("[aria-label='日期格式']", "DD/MM/YYYY"); page.wait_for_timeout(500)
    check("557-date-format", "日期格式已保存" in text(page))
    page.select_option("[aria-label='字体']", "衬线"); page.wait_for_timeout(500)
    fam = page.evaluate("() => document.body.style.fontFamily")
    check("559-font", "Georgia" in fam, fam)
    page.fill("[aria-label='搜索快捷键字母']", "j"); page.wait_for_timeout(500)
    check("560-shortcut", "Ctrl/⌘+J" in text(page))
    page.fill("[aria-label='反馈内容']", "E6B反馈测试一条")
    page.click("button:has-text('保存反馈')"); page.wait_for_timeout(500); t = text(page)
    check("565-feedback-local", "E6B反馈测试一条" in t and "后端工单未接入" in t)
    page.screenshot(path=str(OUTDIR / "FULLMARKS-w5-e6b-s1-settings.png"))
    goto(page, "p/MyAccountSecurity"); t = text(page)
    check("551-555-headings", all(x in t for x in ["账号设置（551）", "密码修改（552）",
        "双重验证（553）", "登录设备（554）", "退出登录（555）"]))
    check("553-totp-status", "双重验证：未开启" in t)
    check("554-login-devices", "当前设备" in t)
    page.fill("[aria-label='当前密码']", "wrong-password")
    page.fill("[aria-label='新密码']", NEWPASSWORD); page.fill("[aria-label='再输一次新密码']", NEWPASSWORD)
    page.click("button:has-text('修改密码')"); page.wait_for_timeout(1500)
    check("552-wrong-current-fault", "密码修改未成功" in text(page))
    page.fill("[aria-label='当前密码']", PASSWORD)
    page.click("button:has-text('修改密码')"); page.wait_for_timeout(3000)
    check("552-change-password-relogin", page.query_selector("#login-principal") is not None)
    page.fill("#login-principal", "e6buser"); page.fill("#login-password", NEWPASSWORD)
    page.click(".os-login-card .wb-primary-btn"); page.wait_for_selector(".wb-shell", timeout=30000)
    check("552-new-password-login", True)
    goto(page, "p/MyAccountSecurity")
    page.click("button:has-text('退出登录') >> nth=0"); page.wait_for_timeout(2500)
    check("555-logout", page.query_selector("#login-principal") is not None)
def run_s2(page, token):
    raise SystemExit("s2 not written yet")
if __name__ == "__main__":
    sys.exit(main())
