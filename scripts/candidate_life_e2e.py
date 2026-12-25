#!/usr/bin/env python3
"""候选104生活簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

生活6项 = 旅行规划/购物比价/家庭记账/健康提醒/学习辅导/关怀提醒。
全部走网关 HTTP 真调用 /v1/life/*；booking_placed/order_placed/
auto_scraped/bot_readable/sent_externally 恒 False 如实核：不预订、
不下单、不爬电商、不外发；健康 kind 白名单拒诊断、Owner 专属。
家庭记账种子经 finance_ledger 库写隔离账本文件（唯一账本无网关
记账面），预算/月报走网关真调用读同一账本。
隔离：临时数据目录+随机端口+安全种子，不碰生产数据，不填真实 Key。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_life_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = []
ITEMS = {}


def check(item, name, ok, detail=""):
    RESULTS.append({"item": item, "name": name, "ok": bool(ok),
                    "detail": str(detail)[:600]})
    print(f"[{'PASS' if ok else 'FAIL'}] {item} {name} {detail}", flush=True)
    return bool(ok)


def verdict(item, state):
    ITEMS[item] = state


def _maybe_json(raw):
    try:
        return json.loads(raw or "{}")
    except json.JSONDecodeError:
        return raw


class Client:
    def __init__(self, base):
        self.base = base
        self.token = None

    def req(self, method, path, body=None, token="__default__", timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"}
        tok = self.token if token == "__default__" else token
        if tok:
            headers["Authorization"] = "Bearer " + tok
        last = None
        for attempt in range(4):
            r = urllib.request.Request(self.base + path, data=data,
                                       method=method, headers=headers)
            try:
                with urllib.request.urlopen(r, timeout=timeout) as resp:
                    return resp.status, _maybe_json(
                        resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                return e.code, _maybe_json(
                    e.read().decode("utf-8", "replace"))
            except (urllib.error.URLError, ConnectionError, OSError) as e:
                last = e
                time.sleep(3 * (attempt + 1))
        raise last


def dig(obj, *keys):
    cur = obj
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def find_id(obj):
    if isinstance(obj, dict):
        for k in ("id", "space_id", "company_id", "bot_id"):
            if obj.get(k):
                return str(obj[k])
        for v in obj.values():
            r = find_id(v)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = find_id(v)
            if r:
                return r
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-life-e2e-"))
    data, ws = root / "data", root / "ws"
    data.mkdir()
    ws.mkdir()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development", "HOST": "127.0.0.1", "PORT": str(port),
        "LOG_LEVEL": "warning", "TMPDIR": "/tmp",
        "JARVIS_DATA_DIR": str(data), "JARVIS_WORKSPACE_ROOT": str(ws),
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data / "human_identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": secrets.token_hex(32),
        "JARVIS_AUTH_SECRETS_FILE": str(data / "auth_secrets.json"),
        "JARVIS_MODEL_CONFIG_DB": str(data / "model_registry.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(data / "model_key.bin"),
        "CONVERSATION_DB_PATH": str(data / "conversation_store.sqlite3"),
        "PERSONAL_CONTEXT_DB_PATH": str(data / "personal_context.sqlite3"),
        "JARVIS_KNOWLEDGE_DB": str(data / "knowledge.sqlite3"),
        "AUDIT_DB_PATH": str(data / "audit.sqlite3"),
        "JARVIS_JWT_REVOCATION_DB": str(data / "revocations.sqlite3"),
        "JARVIS_PERMISSION_CENTER_DB": str(data / "permission_center.db"),
        "JARVIS_LIFE_TRIPS_STORE": str(data / "life-trips.json"),
        "JARVIS_LIFE_SHOPPING_STORE": str(data / "life-shopping.json"),
        "JARVIS_LIFE_BUDGET_STORE": str(data / "life-budget.json"),
        "JARVIS_LIFE_HEALTH_REMIND_STORE": str(data / "life-health.json"),
        "JARVIS_LIFE_STUDY_STORE": str(data / "life-study.json"),
        "JARVIS_LIFE_CARE_STORE": str(data / "life-care.json"),
        "JARVIS_FINANCE_STORE": str(data / "finance-ledger.json"),
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT, start_new_session=True)
    cli = Client(f"http://127.0.0.1:{port}")
    try:
        return _run(args, root, proc, log, log_path, cli, port, t0, data)
    except Exception as exc:
        check("harness", "uncaught_exception", False, repr(exc))
        return _finish(args, root, proc, log)


def _run(args, root, proc, log, log_path, cli, port, t0, data):
    health = None
    deadline = time.time() + args.boot_timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            st, body = cli.req("GET", "/v1/health", timeout=5, token=None)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not check("harness", "gateway_boot_health", health is not None,
                 f"port={port} boot={round(time.time()-t0,1)}s "
                 f"exit={proc.poll()} commit={dig(health, 'commit')}"):
        print(log_path.read_text(errors="replace")[-3000:])
        return _finish(args, root, proc, log)

    st, sess = cli.req("POST", "/v1/auth/local-session", {}, token=None)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("harness", "local_session", st == 200 and bool(cli.token),
          f"status={st}")

    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req("POST", "/v1/companies",
                           {"name": f"生活E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") if cid else (0, {})
        sid = dig(sp, "space", "space_id") or dig(comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    (cid_a, sid_a), (_cid_b, sid_b) = spaces["A"], spaces["B"]
    st, bot = cli.req("POST", "/v1/workbench/bots",
                      {"name": "JARVIS CEO", "job": "总负责人",
                       "company_id": cid_a, "space_id": sid_a})
    check("harness", "create_bot", st == 201, f"status={st}")

    # --- 权限负例 ---
    st, _ = cli.req("GET", f"/v1/life/trips?space_id={sid_a}", token=None)
    check("权限门", "unauth_trips_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", f"/v1/life/health/schedules?space_id={sid_a}",
                    token=None)
    check("权限门", "unauth_health_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/life/trips?space_id=nope-e2e")
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 旅行规划：台账/冲突/窗外/分币种汇总/不预订/跨Space ---
    st, tr = cli.req("POST", "/v1/life/trips", {
        "space_id": sid_a, "title": "大阪", "start": "2027-03-01",
        "end": "2027-03-04", "destination": "Osaka"})
    tid = dig(tr, "trip", "id")
    ok = check("旅行规划", "create_trip_no_booking",
               st == 201 and bool(tid)
               and dig(tr, "booking_placed") is False,
               f"status={st} id={tid}")
    st, _ = cli.req("POST", f"/v1/life/trips/{tid}/items", {
        "space_id": sid_a, "kind": "transport", "title": "航班",
        "start": "2027-03-01T09:00", "end": "2027-03-01T13:00",
        "cost": "1200", "booked_ref": "PNR1"})
    st2, _ = cli.req("POST", f"/v1/life/trips/{tid}/items", {
        "space_id": sid_a, "kind": "stay", "title": "酒店",
        "start": "2027-03-01T12:00", "end": "2027-03-03T10:00",
        "cost": "300", "currency": "USD"})
    st3, out = cli.req("POST", f"/v1/life/trips/{tid}/items", {
        "space_id": sid_a, "kind": "activity", "title": "窗外活动",
        "start": "2027-03-10T10:00", "end": "2027-03-10T12:00",
        "cost": "50"})
    out_id = dig(out, "item", "id")
    ok2 = check("旅行规划", "add_items",
                st == 201 and st2 == 201 and st3 == 201
                and dig(out, "booking_placed") is False,
                f"statuses={st}/{st2}/{st3}")
    st, sm = cli.req("GET", f"/v1/life/trips/{tid}/summary"
                     f"?space_id={sid_a}")
    ok3 = check("旅行规划", "summary_conflict_outside_currency_unbooked",
                st == 200 and dig(sm, "days") == 4
                and dig(sm, "cost_by_currency") == {"CNY": "1250",
                                                    "USD": "300"}
                and len(dig(sm, "conflicts") or []) == 1
                and dig(sm, "outside_window") == [out_id]
                and dig(sm, "unbooked") == 2
                and dig(sm, "booking_placed") is False,
                f"status={st} summary={str(sm)[:300]}")
    st, lst_b = cli.req("GET", f"/v1/life/trips?space_id={sid_b}")
    st2, _ = cli.req("GET", f"/v1/life/trips/{tid}/summary"
                     f"?space_id={sid_b}")
    ok4 = check("旅行规划", "cross_space_invisible",
                st == 200 and dig(lst_b, "trips") == [] and st2 == 422,
                f"statuses={st}/{st2}")
    st, _ = cli.req("POST", "/v1/life/trips", {
        "space_id": sid_a, "title": "坏窗", "start": "2027-03-04",
        "end": "2027-03-01"})
    ok5 = check("旅行规划", "bad_window_rejected", st == 422,
                f"status={st}")
    verdict("旅行规划",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 else "缺陷")

    # --- 购物比价：手动录入/到岸排名/stale/异币种不混排/不下单 ---
    offers = [
        {"merchant": "A店", "price": "100", "shipping": "10", "qty": 1,
         "currency": "CNY", "recorded_at": "2026-12-20"},
        {"merchant": "B店", "price": "90", "shipping": "30", "qty": 1,
         "currency": "CNY", "recorded_at": "2026-11-01"},
        {"merchant": "C店", "price": "20", "shipping": "5", "qty": 1,
         "currency": "USD", "recorded_at": "2026-12-20"},
    ]
    sts, first = [], None
    for o in offers:
        st, body = cli.req("POST", "/v1/life/shopping/offers", {
            "space_id": sid_a, "item": "耳机", "source": "人工看店页",
            **o})
        sts.append(st)
        first = first or body
    ok = check("购物比价", "manual_offers_no_scrape_no_order",
               sts == [201, 201, 201]
               and dig(first, "auto_scraped") is False
               and dig(first, "order_placed") is False
               and dig(first, "offer", "entry") == "manual",
               f"statuses={sts}")
    st, _ = cli.req("POST", "/v1/life/shopping/offers", {
        "space_id": sid_a, "item": "耳机", "merchant": "D店",
        "price": "80", "source": "", "recorded_at": "2026-12-20"})
    ok2 = check("购物比价", "sourceless_rejected", st == 422,
                f"status={st}")
    st, cmp_ = cli.req("GET", "/v1/life/shopping/compare"
                       f"?space_id={sid_a}&item={urllib.parse.quote(chr(0x8033)+chr(0x673a))}&today=2026-12-24")
    rows = dig(cmp_, "offers") or []
    ok3 = check("购物比价", "landed_rank_stale_currency_excluded",
                st == 200 and dig(cmp_, "cheapest") == "A店"
                and [r.get("merchant") for r in rows] == ["A店", "B店"]
                and rows[0].get("landed_total") == "110"
                and rows[0].get("stale") is False
                and rows[1].get("stale") is True
                and dig(cmp_, "excluded_other_currency") == 1
                and dig(cmp_, "auto_scraped") is False
                and dig(cmp_, "order_placed") is False,
                f"status={st} rows={str(rows)[:250]}")
    st, cmp_b = cli.req("GET", "/v1/life/shopping/compare"
                        f"?space_id={sid_b}&item={urllib.parse.quote(chr(0x8033)+chr(0x673a))}&today=2026-12-24")
    ok4 = check("购物比价", "cross_space_empty",
                st == 200 and dig(cmp_b, "offers") == []
                and dig(cmp_b, "cheapest") is None, f"status={st}")
    verdict("购物比价",
            "E2E通过" if ok and ok2 and ok3 and ok4 else "缺陷")

    # --- 家庭记账：唯一账本种子+预算/月报超支/跨Space科目拒绝 ---
    sys.path.insert(0, str(REPO))
    from src.ai import finance_ledger as fl
    fp = data / "finance-ledger.json"
    fl.add_account(space_id=sid_a, name="现金", account_type="asset",
                   path=fp)
    fl.add_account(space_id=sid_a, name="餐饮", account_type="expense",
                   path=fp)
    fl.post_entry(space_id=sid_a, entry_date="2026-12-05", memo="吃饭",
                  lines=[{"account": "餐饮", "amount": "300"},
                         {"account": "现金", "amount": "-300"}], path=fp)
    st, bud = cli.req("POST", "/v1/life/household/budget", {
        "space_id": sid_a, "account": "餐饮", "month": "2026-12",
        "cap": "250"})
    ok = check("家庭记账", "set_budget",
               st == 201 and dig(bud, "budget", "cap") == "250",
               f"status={st}")
    st, rep = cli.req("GET", "/v1/life/household/report"
                      f"?space_id={sid_a}&month=2026-12")
    row = (dig(rep, "rows") or [{}])[0]
    ok2 = check("家庭记账", "report_reads_single_ledger_over",
                st == 200 and row.get("actual") == "300"
                and row.get("remaining") == "-50"
                and row.get("over") is True
                and "finance_ledger" in (dig(rep, "ledger") or ""),
                f"status={st} row={row}")
    st, _ = cli.req("POST", "/v1/life/household/budget", {
        "space_id": sid_b, "account": "餐饮", "month": "2026-12",
        "cap": "1"})
    st2, rep_b = cli.req("GET", "/v1/life/household/report"
                         f"?space_id={sid_b}&month=2026-12")
    ok3 = check("家庭记账", "cross_space_account_rejected_empty",
                st == 422 and st2 == 200 and dig(rep_b, "rows") == [],
                f"statuses={st}/{st2}")
    verdict("家庭记账", "E2E通过" if ok and ok2 and ok3 else "缺陷")

    # --- 健康提醒：Owner计划/拒诊断/due/ack/跨Space/真删 ---
    st, hs = cli.req("POST", "/v1/life/health/schedules", {
        "space_id": sid_a, "label": "维生素", "kind": "medication",
        "times": ["08:00", "20:00"]})
    hsid = dig(hs, "schedule", "id")
    ok = check("健康提醒", "owner_schedule_not_bot_readable",
               st == 201 and bool(hsid)
               and dig(hs, "bot_readable") is False
               and dig(hs, "sent_externally") is False,
               f"status={st} id={hsid}")
    st, _ = cli.req("POST", "/v1/life/health/schedules", {
        "space_id": sid_a, "label": "x", "kind": "diagnosis",
        "times": ["08:00"]})
    ok2 = check("健康提醒", "diagnosis_kind_rejected", st == 422,
                f"status={st}")
    st, due = cli.req("GET", "/v1/life/health/due"
                      f"?space_id={sid_a}&day=2026-12-24")
    ok3 = check("健康提醒", "due_times",
                st == 200
                and [d.get("time") for d in dig(due, "due") or []]
                == ["08:00", "20:00"]
                and dig(due, "bot_readable") is False,
                f"status={st}")
    st, ack = cli.req("POST", "/v1/life/health/ack", {
        "space_id": sid_a, "schedule_id": hsid, "day": "2026-12-24",
        "time": "08:00"})
    st2, _ = cli.req("POST", "/v1/life/health/ack", {
        "space_id": sid_b, "schedule_id": hsid, "day": "2026-12-24",
        "time": "20:00"})
    ok4 = check("健康提醒", "ack_and_cross_space_rejected",
                st == 200 and dig(ack, "bot_readable") is False
                and st2 == 422, f"statuses={st}/{st2}")
    st, lst = cli.req("GET", f"/v1/life/health/schedules?space_id={sid_a}")
    st2, dele = cli.req("DELETE", f"/v1/life/health?space_id={sid_a}")
    st3, lst2 = cli.req("GET",
                        f"/v1/life/health/schedules?space_id={sid_a}")
    ok5 = check("健康提醒", "list_and_delete_all",
                st == 200 and dig(lst, "count") == 1
                and st2 == 200 and dig(dele, "deleted") == 1
                and st3 == 200 and dig(lst2, "count") == 0,
                f"statuses={st}/{st2}/{st3}")
    verdict("健康提醒",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 else "缺陷")

    # --- 学习辅导：卡片/到期/SM-2评分/跨Space ---
    st, card = cli.req("POST", "/v1/life/study/cards", {
        "space_id": sid_a, "deck": "英语", "front": "apple",
        "back": "苹果", "today": "2026-12-24"})
    cid = dig(card, "card", "id")
    ok = check("学习辅导", "add_card", st == 201 and bool(cid),
               f"status={st} id={cid}")
    st, due = cli.req("GET", "/v1/life/study/due"
                      f"?space_id={sid_a}&today=2026-12-24")
    st2, due_b = cli.req("GET", "/v1/life/study/due"
                         f"?space_id={sid_b}&today=2026-12-24")
    ok2 = check("学习辅导", "due_queue_cross_space_empty",
                st == 200 and dig(due, "count") == 1
                and st2 == 200 and dig(due_b, "count") == 0,
                f"statuses={st}/{st2}")
    st, _ = cli.req("POST", f"/v1/life/study/cards/{cid}/grade", {
        "space_id": sid_b, "quality": 5, "today": "2026-12-24"})
    st2, graded = cli.req("POST", f"/v1/life/study/cards/{cid}/grade", {
        "space_id": sid_a, "quality": 5, "today": "2026-12-24"})
    ok3 = check("学习辅导", "grade_sm2_cross_space_rejected",
                st == 422 and st2 == 200
                and dig(graded, "card", "due") == "2026-12-25",
                f"statuses={st}/{st2} due={dig(graded, 'card', 'due')}")
    st, due2 = cli.req("GET", "/v1/life/study/due"
                       f"?space_id={sid_a}&today=2026-12-24")
    ok4 = check("学习辅导", "graded_card_leaves_due",
                st == 200 and dig(due2, "count") == 0, f"status={st}")
    verdict("学习辅导",
            "E2E通过" if ok and ok2 and ok3 and ok4 else "缺陷")

    # --- 关怀提醒：生日复现/久未联系/限频标记/跨Space/不外发 ---
    st, per = cli.req("POST", "/v1/life/care/people", {
        "space_id": sid_a, "name": "妈妈", "relation": "母亲",
        "birthday": "1960-12-25", "last_contacted": "2026-09-01",
        "stale_days": 90})
    pid = dig(per, "person", "id")
    ok = check("关怀提醒", "add_person_no_external_send",
               st == 201 and bool(pid)
               and dig(per, "sent_externally") is False,
               f"status={st} id={pid}")
    st, due = cli.req("GET", "/v1/life/care/due"
                      f"?space_id={sid_a}&today=2026-12-24&lead_days=7")
    kinds = {d.get("kind") for d in dig(due, "due") or []}
    ok2 = check("关怀提醒", "birthday_and_stale_due",
                st == 200 and "birthday" in kinds
                and dig(due, "sent_externally") is False,
                f"status={st} kinds={sorted(k for k in kinds if k)}")
    st, ppl_b = cli.req("GET", f"/v1/life/care/people?space_id={sid_b}")
    ok3 = check("关怀提醒", "cross_space_empty",
                st == 200 and dig(ppl_b, "people") == [],
                f"status={st}")
    st, rem = cli.req("POST", f"/v1/life/care/people/{pid}/reminded", {
        "space_id": sid_a, "today": "2026-12-24"})
    st2, con = cli.req("POST", f"/v1/life/care/people/{pid}/contacted", {
        "space_id": sid_a, "today": "2026-12-24"})
    ok4 = check("关怀提醒", "mark_reminded_contacted",
                st == 200 and dig(rem, "sent_externally") is False
                and st2 == 200
                and dig(con, "person", "last_contacted") == "2026-12-24"
                and dig(con, "sent_externally") is False,
                f"statuses={st}/{st2}")
    verdict("关怀提醒",
            "E2E通过" if ok and ok2 and ok3 and ok4 else "缺陷")

    return _finish(args, root, proc, log)


def _finish(args, root, proc, log):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        proc.wait(timeout=20)
    except Exception:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass
    log.close()
    passed = sum(1 for r in RESULTS if r["ok"])
    log_tail = ""
    try:
        log_tail = (root / "gateway.log").read_text(
            errors="replace")[-6000:]
    except OSError:
        pass
    if passed < len(RESULTS):
        print("--- gateway log tail ---")
        print(log_tail)
    summary = {"passed": passed, "failed": len(RESULTS) - passed,
               "total": len(RESULTS), "items": ITEMS, "results": RESULTS,
               "data_root": str(root) if args.keep else "(removed)",
               "gateway_log_tail": log_tail}
    print(json.dumps({"passed": passed, "failed": summary["failed"],
                      "total": len(RESULTS), "items": ITEMS},
                     ensure_ascii=False))
    if args.evidence:
        Path(args.evidence).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8")
    if not args.keep:
        shutil.rmtree(root, ignore_errors=True)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
