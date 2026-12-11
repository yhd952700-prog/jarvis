"""E6A 501-550 runtime check: gateway 8971 temp data + Playwright UI + API.
Usage: TMPDIR=/tmp venv-step2-early/bin/python scripts/e6a_check.py [1|2]
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
OUT = Path("/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild")
PORT = 8971; BASE = f"http://127.0.0.1:{PORT}"
PASSWORD = "E6aCheck-2026!x"
PY = "/home/hatch/workspace/recovery/venv-v6/bin/python"
BATCH = sys.argv[1] if len(sys.argv) > 1 else "1"
R = {}
def check(name, ok, detail=""):
    R[name] = {"ok": bool(ok), "detail": str(detail)[:300]}
    print(f"[e6a] {'PASS' if ok else 'FAIL'} {name} {detail}", flush=True)
def api(method, path, token=None, payload=None):
    req = urllib.request.Request(BASE+path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type":"application/json", **({"Authorization":f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")
def wait_ready():
    for _ in range(120):
        try:
            with urllib.request.urlopen(BASE+"/v1/ready", timeout=3) as r:
                if r.status == 200: return True
        except Exception: time.sleep(1)
    return False
def main():
    tmp = Path(tempfile.mkdtemp(prefix="e6a-")); data = tmp/"data"; data.mkdir()
    env = dict(os.environ); env.update(TMPDIR="/tmp", JARVIS_DATA_DIR=str(data),
        PORT=str(PORT), PYTHONUNBUFFERED="1", JARVIS_PORT_AUTO_SWITCH="0", LIUHAO_PORT_AUTO_SWITCH="0", JARVIS_SECRET_DEV_EPHEMERAL="1")
    env.pop("JARVIS_IDLE_LOCK_TIMEOUT_SECONDS", None)
    logf = open(OUT/f"FULLMARKS-w5-e6a{ BATCH}-gateway.log","wb")
    proc = subprocess.Popen([PY,"-m","src.gateway"], cwd=REPO, env=env, stdout=logf, stderr=subprocess.STDOUT)
    print(f"[e6a] gateway pid={proc.pid}", flush=True)
    try:
        assert wait_ready(), "gateway not ready"
        from playwright.sync_api import sync_playwright
        errors = []
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True); page = b.new_page(viewport={"width":1280,"height":900})
            page.add_init_script("localStorage.setItem('jarvis.wizard.done.v1','1')")
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE+"/", wait_until="networkidle")
            page.fill("#login-principal","e6auser"); page.fill("#login-password",PASSWORD)
            page.click(".os-login-card .wb-primary-btn"); page.click(".os-login-card .wb-primary-btn", timeout=15000)
            page.wait_for_selector(".wb-shell", timeout=30000)
            st, login = api("POST","/v1/auth/login",payload={"principal":"e6auser","secret":PASSWORD})
            token = login.get("token") or login.get("access_token") or ""
            check("login_token", bool(token), st)
            if BATCH == "1":
                st, d = api("POST","/v1/routines",token,{"name":"e6a-b","trigger_type":"schedule","schedule":"0 9 * * *","action_kind":"chat_message","action_text":"second","window_start":"00:00","window_end":"00:00"})
                bid = d.get("routine",{}).get("routine_id",""); check("routine_create_b", st==201 and bid, st)
                st, d = api("POST","/v1/routines",token,{"name":"e6a-a","trigger_type":"schedule","schedule":"0 8 * * *","action_kind":"chat_message","action_text":"first","window_start":"00:00","window_end":"00:00","e6":{"condition":"weekday","chain_to":bid,"notify":True,"quiet":False}})
                aid = d.get("routine",{}).get("routine_id",""); check("routine_create_e6", st==201 and d.get("routine",{}).get("e6",{}).get("chain_to")==bid, (st,d.get("routine",{}).get("e6")))
                st, d = api("POST",f"/v1/routines/{aid}/skip-next",token,{})
                check("501_skip_next", st==200 and d.get("skip_next") is True, st)
                st, d = api("PATCH",f"/v1/routines/{aid}",token,{"e6":{"skip_next":False,"quiet":True}})
                check("503_506_patch", st==200 and d.get("routine",{}).get("e6",{}).get("quiet") is True, st)
                st, d = api("GET",f"/v1/routines/{aid}/share",token)
                share = d.get("share",{}); check("510_share", st==200 and share.get("name")=="e6a-a" and "webhook" not in json.dumps(share), st)
                st, d = api("POST","/v1/routines/import-share",token,{"share":share})
                check("510_import", st==201, st)
                st, d = api("GET","/v1/routines",token)
                check("507_spend_view", st==200 and all("spend" in r for r in d.get("routines",[])), st)
                st, d = api("POST",f"/v1/routines/{aid}/run",token,{})
                st2, runs = api("GET",f"/v1/routines/{bid}/runs",token)
                check("504_chain_run", st==200 and any(r.get("status")=="success" for r in runs.get("runs",[])), (st,runs.get("runs")))
                # skills: create, rate, trial, list fields, delete
                st, d = api("POST","/v1/skills",token,{"name":"e6a-skill","description":"demo"})
                sid = d.get("id") or d.get("skill",{}).get("id",""); check("skill_create", st in (200,201) and sid, (st,d))
                if sid:
                    st, d = api("POST",f"/v1/skills/{sid}/rating",token,{"stars":5,"comment":"好用"})
                    check("513_514_rating", st==200 and d.get("rating_avg")==5, (st,d.get("rating_avg")))
                    st, d = api("POST",f"/v1/skills/{sid}/rating",token,{"stars":9})
                    check("rating_reject_9", st==422, st)
                    st, d = api("POST",f"/v1/skills/{sid}/test",token,{})
                    check("520_trial", st==200 and "passed" in d, (st,d.get("detail")))
                    st, d = api("GET","/v1/skills?q=e6a",token)
                    check("511_search_api", st==200 and d.get("total",0)>=1, st)
                for path, words in [("/#/p/routines",["跳过下一次","分享","删除","条件","串联","静默","导入"]),
                                    ("/#/p/CapabilityCenter",["搜索","分类","我的技能","排行榜","作者","权限","评分","试用核对","卸载"])]:
                    page.goto(BASE+path, wait_until="networkidle"); page.wait_for_timeout(2500)
                    text = page.evaluate("() => document.body.innerText || ''")
                    check(f"ui_{path}", all(w in text for w in words), [w for w in words if w not in text])
                if sid:
                    st, d = api("DELETE",f"/v1/skills/{sid}",token)
                    check("517_uninstall", st==200, st)
                st, d = api("DELETE",f"/v1/routines/{aid}",token)
                check("509_delete", st==200, st)
            else:
                st, d = api("POST","/v1/vault/entries",token,{"type":"login","label":"e6a-site","fields":{"username":"u1","password":"Secret-123!","url":"https://example.com"}})
                vid = d.get("id",""); check("528_vault_add", st==201 and vid and "Secret" not in json.dumps(d), st)
                st, d = api("GET","/v1/vault/entries?q=e6a-site",token)
                check("526_vault_search", st==200 and d.get("total")==1, st)
                st, d = api("GET","/v1/vault/entries?type=login",token)
                check("527_vault_category", st==200 and d.get("total")>=1, st)
                st, d = api("PATCH",f"/v1/vault/entries/{vid}",token,{"label":"e6a-site2"})
                check("529_vault_edit", st==200 and d.get("label")=="e6a-site2", st)
                st, d = api("POST","/v1/vault/generate-password",token,{"length":20})
                check("531_gen_password", st==200 and len(d.get("password",""))==20 and d.get("strength",{}).get("score",0)>=3, st)
                st, d = api("POST","/v1/vault/strength",token,{"password":"abc"})
                check("532_strength_weak", st==200 and d.get("score",9)<=1, (st,d))
                st, d = api("GET","/v1/vault/export",token)
                check("534_export_masked", st==200 and d.get("masked") is True and "Secret-123" not in json.dumps(d), st)
                st, d = api("POST","/v1/vault/lock",token,{})
                st2, d2 = api("GET","/v1/vault/entries",token)
                check("535_lock_blocks", st==200 and st2==423, (st,st2))
                st, d = api("POST","/v1/vault/unlock",token,{})
                st2, d2 = api("GET",f"/v1/vault/entries/{vid}",token)
                check("535_unlock_full", st==200 and st2==200 and d2.get("fields",{}).get("password")=="Secret-123!", (st,st2))
                st, d = api("GET","/v1/usage/report?days=30",token)
                check("537_550_report", st==200 and "daily" in d and "forecast" in d and "allocation" in d and d.get("free_quota") is None, st)
                st, d = api("GET","/v1/usage/summary?days=30",token)
                check("536_usage_overview", st==200 and "by_model" in d and "by_bot" in d, st)
                for path, words in [("/#/p/settings",["搜索","分类","锁定凭据库","导出（掩码）","生成强密码","自动填充"]),
                                    ("/#/p/usage",["用量曲线","用量日报","用量预测","用量对比","用量导出","免费额度","充值","账单历史","发票","成本分摊","省钱报告","按模型","按 Bot","按任务"])]:
                    page.goto(BASE+path, wait_until="networkidle"); page.wait_for_timeout(3000)
                    text = page.evaluate("() => document.body.innerText || ''")
                    check(f"ui_{path}", all(w in text for w in words), [w for w in words if w not in text])
                st, d = api("DELETE",f"/v1/vault/entries/{vid}",token)
                check("530_vault_delete", st==200, st)
            check("zero_pageerror", not errors, errors[:3])
            page.screenshot(path=str(OUT/f"FULLMARKS-w5-e6a{BATCH}.png"))
            b.close()
    finally:
        proc.terminate()
        try: proc.wait(timeout=15)
        except Exception: proc.kill()
    ok = all(v["ok"] for v in R.values())
    (OUT/f"FULLMARKS-w5-e6a{BATCH}-report.json").write_text(json.dumps({"batch":BATCH,"ok":ok,"results":R},ensure_ascii=False,indent=1))
    print("[e6a] RESULT", "PASS" if ok else "FAIL", flush=True)
    sys.exit(0 if ok else 1)
if __name__ == "__main__":
    main()
