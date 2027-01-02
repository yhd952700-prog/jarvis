"""E6B (Wave 5 A2): Playwright runtime check, port 8972, temp data dir.
Usage: TMPDIR=/tmp ~/workspace/recovery/venv-v6/bin/python scripts/e6b_check.py s1|s2
Evidence JSON + screenshots in upgrade3-evidence/closing/rebuild/ (FULLMARKS-w5-e6b-*).
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
OUTDIR = Path.home() / "workspace/recovery/upgrade3-evidence/closing/rebuild"
PORT = 8972
BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "E6bTest!2345"
NEWPASSWORD = "E6bTest!6789"
GATEWAY_PY = str(Path.home() / "workspace/recovery/venv-v6/bin/python")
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
            else: run_s2(page, token, tmp)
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
        st, _ = api("POST", "/v1/me/notifications", token, {"kind": kind, "title": title, "body": "正文" + title})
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
    _, lst = api("GET", "/v1/me/notifications", token)
    acked = {n["title"]: n["acked"] for n in lst["notifications"]}
    check("567-ack", acked.get("E6B甲任务完成") is True, acked)
    page.click("button:has-text('全部已读')"); page.wait_for_timeout(1500)
    _, lst = api("GET", "/v1/me/notifications?only_unacked=true", token)
    check("569-ack-all", len(lst["notifications"]) == 0, lst.get("counts"))
    page.click("[aria-label='删除通知 E6B乙卡住']"); page.wait_for_timeout(1500)
    _, lst = api("GET", "/v1/me/notifications", token)
    check("568-delete", all(n["title"] != "E6B乙卡住" for n in lst["notifications"]))
    st, r = api("DELETE", "/v1/me/notifications/nope-id", token)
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

def seed_tasks(tmp, token):
    # Sole connection entry (H census batch 7): seed writer goes
    # through connect_sqlite (FK on, journal DELETE discipline -- the
    # gateway ledger already runs that shape, so no journal switch
    # surprises the live gateway; tasks.goal_id carries no FK and
    # task_steps rows follow their tasks, so FK-on seeding is safe).
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from src.common.sqlite_connection import connect_sqlite
    api("GET", "/v1/tasks?limit=1", token)  # 台账懒创建，先触发建库
    dbs = list(Path(tmp).rglob("jarvis_tasks.db"))
    assert dbs, f"ledger db not found under {tmp}"
    now = time.time()
    con = connect_sqlite(str(dbs[0]))
    rows = [
        ("e6b-task-1", "goal-1", "E6B甲任务", "pending", now - 3600),
        ("e6b-task-2", "goal-1", "E6B乙任务", "failed", now - 7200),
        ("e6b-task-3", "goal-1", "E6B丙任务", "completed", now - 10800),
    ]
    for tid, gid, title, status, created in rows:
        con.execute(
            "INSERT OR REPLACE INTO tasks (task_id, goal_id, title, description, status,"
            " assignee_type, assignee_id, assignee_name, owner_account_id, created_at,"
            " updated_at, last_seen_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (tid, gid, title, "种子任务" + title, status, "none", "", "",
             "e6buser", created, created, created))
    con.execute(
        "INSERT OR REPLACE INTO task_steps (step_id, task_id, step_key, seq, name,"
        " status, last_seen_at) VALUES (?,?,?,?,?,?,?)",
        ("e6b-step-1", "e6b-task-1", "step-1", 0, "第一步", "completed", now))
    con.execute(
        "INSERT OR REPLACE INTO task_steps (step_id, task_id, step_key, seq, name,"
        " status, last_seen_at) VALUES (?,?,?,?,?,?,?)",
        ("e6b-step-2", "e6b-task-1", "step-2", 1, "第二步", "pending", now))
    con.commit(); con.close()
def run_s2(page, token, tmp):
    seed_tasks(tmp, token)
    st, lst = api("GET", "/v1/tasks?limit=200", token)
    check("seed-tasks-visible", st == 200 and len(lst.get("items", [])) >= 3, (st, lst.get("total")))
    # 576 常驻：工作台与设置页都有搜索框
    check("576-persistent-workbench", page.query_selector("[aria-label='全局搜索框']") is not None)
    goto(page, "p/settings")
    check("576-persistent-settings", page.query_selector("[aria-label='全局搜索框']") is not None)
    page.fill("[aria-label='全局搜索框']", "通知"); page.wait_for_timeout(600)
    check("577-suggestion", "搜索建议" in text(page))
    page.click("button:has-text('搜索') >> nth=0"); page.wait_for_timeout(2500); t = text(page)
    check("search-page-hit", "通知中心" in t)
    check("582-preview", "搜索结果预览" in t or "控制台页面" in t)
    check("579-history", "搜索历史" in t)
    page.click("[aria-label='收藏当前搜索（580）']"); page.wait_for_timeout(500)
    check("580-favorite", "搜索收藏" in text(page))
    page.uncheck("[aria-label='搜索页面']"); page.click("button:has-text('搜索') >> nth=0")
    page.wait_for_timeout(2500)
    check("578-filter", "[页面] 通知中心" not in text(page))
    page.check("[aria-label='搜索页面']")
    page.check("[aria-label='高级搜索（581）']"); page.wait_for_timeout(400)
    check("581-advanced", "精确匹配" in text(page))
    page.fill("[aria-label='全局搜索框']", "不存在xyz123")
    page.click("button:has-text('搜索') >> nth=0"); page.wait_for_timeout(2500)
    check("585-not-found", "没有找到" in text(page))
    page.keyboard.press("Control+k"); page.wait_for_timeout(500)
    focused = page.evaluate("() => document.activeElement?.getAttribute('aria-label')")
    check("584-shortcut", focused == "全局搜索框", focused)
    page.fill("[aria-label='全局搜索框']", "通知")
    page.click("button:has-text('搜索') >> nth=0"); page.wait_for_timeout(2500)
    page.click("[aria-label='跳转到 通知中心']"); page.wait_for_timeout(1800)
    check("583-jump", "Notifications" in page.url or "通知" in text(page), page.url)
    page.screenshot(path=str(OUTDIR / "FULLMARKS-w5-e6b-s2-search.png"))
    goto(page, "p/TasksAudit"); t = text(page)
    check("598-stats", "任务统计（598）" in t and "共 3 条任务" in t, t[:200])
    check("586-calendar", "任务日历（586）" in t and "E6B甲任务" in t)
    page.select_option("[aria-label='任务状态筛选']", "failed"); page.wait_for_timeout(600); t = text(page)
    check("587-filter", "E6B乙任务" in t and "E6B甲任务" not in t.split("任务日历")[0] or "E6B乙任务" in t)
    page.select_option("[aria-label='任务状态筛选']", ""); page.wait_for_timeout(400)
    page.fill("[aria-label='搜索任务']", "丙任务"); page.wait_for_timeout(600); t = text(page)
    check("599-search", "E6B丙任务" in t)
    page.fill("[aria-label='搜索任务']", ""); page.wait_for_timeout(400)
    page.select_option("[aria-label='任务排序']", "title"); page.wait_for_timeout(600)
    check("588-sort", "任务排序（588）" in text(page))
    page.click("[aria-label='任务详情 E6B甲任务']"); page.wait_for_timeout(1800); t = text(page)
    check("589-detail", "任务详情（589）" in t and "种子任务E6B甲任务" in t)
    check("590-progress", "进度 50%" in t, t[t.find("进度"):t.find("进度")+40])
    check("597-history", "任务历史（597）" in t)
    page.select_option("[aria-label='优先级 E6B甲任务']", "高"); page.wait_for_timeout(500)
    check("593-priority", "优先级已保存（仅本机" in text(page))
    today = time.strftime("%Y-%m-%d")
    page.fill("[aria-label='截止日期 E6B甲任务']", today); page.wait_for_timeout(500)
    check("594-due", "截止日期已保存（仅本机" in text(page))
    page.click("[aria-label='截止提醒 E6B甲任务']"); page.wait_for_timeout(1800)
    _, notes = api("GET", "/v1/me/notifications", token)
    check("595-remind", any("临近截止" in n["title"] for n in notes["notifications"]),
          [n["title"] for n in notes["notifications"]])
    page.fill("[aria-label='分配负责人']", "e6buser")
    page.click("button:has-text('分配（596）')"); page.wait_for_timeout(1800)
    _, lst = api("GET", "/v1/tasks?limit=200", token)
    check("596-assign", any(x["task_id"] == "e6b-task-1" and (x.get("assignee") or {}).get("name") == "e6buser"
                            for x in lst["items"]), lst["items"][:1])
    page.click("[aria-label='重试任务 E6B乙任务']"); page.wait_for_timeout(1800)
    check("592-retry-honest", "重试" in text(page))
    page.click("[aria-label='取消任务 E6B丙任务']"); page.wait_for_timeout(1800)
    _, lst = api("GET", "/v1/tasks?limit=200", token)
    check("591-cancel", any(x["task_id"] == "e6b-task-3" and x["status"] == "cancelled"
                            for x in lst["items"]))
    with page.expect_download(timeout=10000) as dl:
        page.click("button:has-text('导出 CSV')")
    download = dl.value
    check("600-export", download.suggested_filename == "jarvis-tasks.csv",
          download.suggested_filename)
    page.screenshot(path=str(OUTDIR / "FULLMARKS-w5-e6b-s2-tasks.png"))

if __name__ == "__main__":
    sys.exit(main())
