#!/usr/bin/env python3
"""候选104数据簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

数据5项 = 报表生成/异常告警/竞品监控/市场情报/问卷分析。
全部走网关 HTTP 真调用 /v1/data/*；fetched/external_send 恒 False
如实核，不抓取、不外发、不假 PDF、问卷 PII 脱敏+小样本抑制。
隔离：临时数据目录+随机端口+安全种子，不碰生产数据，不填真实 Key。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_data_e2e.py [--evidence out.json] [--keep]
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


ROWS = [{"sku": "A", "qty": 2, "price": 10.0},
        {"sku": "B", "qty": 3, "price": 20.0},
        {"sku": "=cmd", "qty": 1, "price": 5.0}]
ENTRIES = [
    {"title": "AI 芯片涨价", "url": "https://a.example/1",
     "source": "feed-a", "summary": "GPU 价格上行"},
    {"title": "AI芯片涨价 ", "url": "https://b.example/2",
     "source": "feed-b", "summary": "重复报道"},
    {"title": "新能源补贴新政", "url": "https://a.example/3",
     "source": "feed-a", "summary": "政策发布"},
    {"title": "无链接条目", "url": "", "source": "feed-c", "summary": ""},
]
QUESTIONS = [
    {"id": "q1", "type": "choice", "options": ["满意", "一般", "不满"]},
    {"id": "q2", "type": "scale", "min": 1, "max": 5},
    {"id": "q3", "type": "text"},
]
RESPONSES = [
    {"q1": "满意", "q2": 5, "q3": "联系我 a@b.com 或 13812345678"},
    {"q1": "满意", "q2": 4, "q3": "很好"},
    {"q1": "一般", "q2": 3, "q3": ""},
    {"q1": "满意", "q2": 5, "q3": "希望更快"},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-data-e2e-"))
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
        "JARVIS_ANOMALY_STORE": str(data / "anomaly-alerts.json"),
        "JARVIS_COMPETITOR_WATCH_STORE": str(data / "competitor-watch.json"),
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT, start_new_session=True)
    cli = Client(f"http://127.0.0.1:{port}")
    try:
        return _run(args, root, proc, log, log_path, cli, port, t0)
    except Exception as exc:
        check("harness", "uncaught_exception", False, repr(exc))
        return _finish(args, root, proc, log)


def _run(args, root, proc, log, log_path, cli, port, t0):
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
                           {"name": f"数据E2E公司{tag}-{secrets.token_hex(3)}"})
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
    st, _ = cli.req("POST", "/v1/data/report/render",
                    {"space_id": sid_a, "rows": ROWS,
                     "columns": ["sku"]}, token=None)
    check("权限门", "unauth_report_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", f"/v1/data/competitor/watches?space_id={sid_a}",
                    token=None)
    check("权限门", "unauth_watches_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/data/report/render",
                    {"space_id": "nope-e2e", "rows": ROWS,
                     "columns": ["sku"]})
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 报表生成：markdown/汇总/CSV注入/HTML转义/pdf拒绝 ---
    st, rep = cli.req("POST", "/v1/data/report/render", {
        "space_id": sid_a, "title": "周报", "rows": ROWS,
        "columns": ["sku", "qty", "price"], "format": "markdown"})
    ok = check("报表生成", "markdown_and_summary",
               st == 200 and dig(rep, "row_count") == 3
               and "| sku | qty | price |" in (dig(rep, "content") or "")
               and dig(rep, "summary", "qty", "sum") == 6.0
               and dig(rep, "summary", "qty", "avg") == 2.0,
               f"status={st} summary={dig(rep, 'summary')}")
    st, rep2 = cli.req("POST", "/v1/data/report/render", {
        "space_id": sid_a, "title": "t", "rows": ROWS,
        "columns": ["sku", "qty"], "format": "csv"})
    content2 = dig(rep2, "content") or ""
    ok2 = check("报表生成", "csv_formula_injection_escaped",
                st == 200 and "'=cmd" in content2
                and "\n=cmd" not in content2, f"status={st}")
    st, rep3 = cli.req("POST", "/v1/data/report/render", {
        "space_id": sid_a, "title": "<b>x</b>",
        "rows": [{"a": "<script>"}], "columns": ["a"], "format": "html"})
    content3 = dig(rep3, "content") or ""
    ok3 = check("报表生成", "html_escaped",
                st == 200 and "<script>" not in content3
                and "&lt;script&gt;" in content3, f"status={st}")
    st, _ = cli.req("POST", "/v1/data/report/render", {
        "space_id": sid_a, "title": "t", "rows": ROWS,
        "columns": ["sku"], "format": "pdf"})
    ok4 = check("报表生成", "pdf_honestly_rejected", st == 422,
                f"status={st}")
    st, _ = cli.req("POST", "/v1/data/report/render", {
        "space_id": sid_a, "title": "t", "rows": ROWS,
        "columns": ["nope"], "format": "markdown"})
    ok5 = check("报表生成", "unknown_column_rejected", st == 422,
                f"status={st}")
    verdict("报表生成",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 else "缺陷")

    # --- 异常告警：阈值触发/冷却/跨Space冷却隔离/不外发/坏op拒绝 ---
    rule = {"metric": "error_rate", "op": ">", "threshold": 0.05,
            "cooldown_s": 3600}
    st, an = cli.req("POST", "/v1/data/anomaly/evaluate", {
        "space_id": sid_a, "rules": [rule],
        "series": {"error_rate": [0.01, 0.09]}})
    alerts = dig(an, "alerts") or []
    ok = check("异常告警", "threshold_fires_no_external_send",
               st == 200 and dig(an, "count") == 1
               and alerts and alerts[0].get("metric") == "error_rate"
               and alerts[0].get("external_send") is False
               and dig(an, "external_send") is False,
               f"status={st} alerts={str(alerts)[:200]}")
    st, an2 = cli.req("POST", "/v1/data/anomaly/evaluate", {
        "space_id": sid_a, "rules": [rule],
        "series": {"error_rate": [0.2]}})
    ok2 = check("异常告警", "cooldown_suppresses_repeat",
                st == 200 and dig(an2, "count") == 0,
                f"status={st} count={dig(an2, 'count')}")
    st, an3 = cli.req("POST", "/v1/data/anomaly/evaluate", {
        "space_id": sid_b, "rules": [rule],
        "series": {"error_rate": [0.2]}})
    ok3 = check("异常告警", "other_space_cooldown_isolated",
                st == 200 and dig(an3, "count") == 1,
                f"status={st} count={dig(an3, 'count')}")
    st, an4 = cli.req("POST", "/v1/data/anomaly/evaluate", {
        "space_id": sid_a,
        "rules": [{"metric": "m", "op": "zscore", "threshold": 2.0}],
        "series": {"m": [10, 10, 10, 10, 10, 100]}})
    ok4 = check("异常告警", "zscore_fires",
                st == 200 and dig(an4, "count") == 1
                and (dig(an4, "alerts") or [{}])[0].get("value") == 100,
                f"status={st} count={dig(an4, 'count')}")
    st, _ = cli.req("POST", "/v1/data/anomaly/evaluate", {
        "space_id": sid_a,
        "rules": [{"metric": "m", "op": "eval", "threshold": 1}],
        "series": {"m": [1]}})
    ok5 = check("异常告警", "eval_op_rejected", st == 422, f"status={st}")
    verdict("异常告警",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 else "缺陷")

    # --- 竞品监控：登记/不抓取/快照diff/跨Space/电商私网拒绝/删 ---
    st, w = cli.req("POST", "/v1/data/competitor/watches", {
        "space_id": sid_a, "name": "对手官网",
        "url": "https://example.com/pricing"})
    watch = dig(w, "watch") or {}
    wid = watch.get("id")
    ok = check("竞品监控", "add_watch_not_fetched",
               st == 201 and bool(wid) and dig(w, "fetched") is False,
               f"status={st} id={wid}")
    st, lst_b = cli.req(
        "GET", f"/v1/data/competitor/watches?space_id={sid_b}")
    ok2 = check("竞品监控", "cross_space_invisible",
                st == 200 and dig(lst_b, "watches") == []
                and dig(lst_b, "fetched") is False,
                f"status={st} count={dig(lst_b, 'count')}")
    st, snap1 = cli.req(
        "POST", f"/v1/data/competitor/watches/{wid}/snapshot",
        {"space_id": sid_a, "text": "Plan A $10\nPlan B $20"})
    ok3 = check("竞品监控", "first_snapshot_changed",
                st == 200 and dig(snap1, "changed") is True
                and dig(snap1, "first") is True
                and dig(snap1, "fetched") is False,
                f"status={st} snap={str(snap1)[:200]}")
    st, snap2 = cli.req(
        "POST", f"/v1/data/competitor/watches/{wid}/snapshot",
        {"space_id": sid_a, "text": "Plan A $10\nPlan B $20"})
    ok4 = check("竞品监控", "same_snapshot_unchanged",
                st == 200 and dig(snap2, "changed") is False,
                f"status={st}")
    st, snap3 = cli.req(
        "POST", f"/v1/data/competitor/watches/{wid}/snapshot",
        {"space_id": sid_a, "text": "Plan A $12\nPlan B $20"})
    ok5 = check("竞品监控", "diff_lines",
                st == 200 and dig(snap3, "changed") is True
                and dig(snap3, "added_lines") == ["Plan A $12"]
                and dig(snap3, "removed_lines") == ["Plan A $10"],
                f"status={st} added={dig(snap3, 'added_lines')}")
    st, _ = cli.req("POST", f"/v1/data/competitor/watches/{wid}/snapshot",
                    {"space_id": sid_b, "text": "x"})
    ok6 = check("竞品监控", "cross_space_snapshot_404", st == 404,
                f"status={st}")
    bad = []
    for url in ("https://www.amazon.com/dp/x", "http://example.com/",
                "https://user:pw@example.com/",
                "https://169.254.169.254/latest"):
        st_bad, _ = cli.req("POST", "/v1/data/competitor/watches", {
            "space_id": sid_a, "name": "x", "url": url})
        bad.append(st_bad)
    ok7 = check("竞品监控", "ecommerce_private_credential_urls_rejected",
                all(s == 422 for s in bad), f"statuses={bad}")
    st, _ = cli.req(
        "DELETE", f"/v1/data/competitor/watches/{wid}?space_id={sid_b}")
    ok8 = check("竞品监控", "cross_space_delete_404", st == 404,
                f"status={st}")
    st, dl = cli.req(
        "DELETE", f"/v1/data/competitor/watches/{wid}?space_id={sid_a}")
    st2, lst_a = cli.req(
        "GET", f"/v1/data/competitor/watches?space_id={sid_a}")
    ok9 = check("竞品监控", "delete_in_space",
                st == 200 and dig(dl, "deleted") is True
                and dig(lst_a, "count") == 0,
                f"status={st} count={dig(lst_a, 'count')}")
    verdict("竞品监控",
            "E2E通过" if ok and ok2 and ok3 and ok4 and ok5 and ok6
            and ok7 and ok8 and ok9 else "缺陷")

    # --- 市场情报：去重/主题/来源保留/他Space条目丢弃 ---
    st, dg = cli.req("POST", "/v1/data/market-intel/digest", {
        "space_id": sid_a, "entries": ENTRIES,
        "topics": {"芯片": ["芯片", "GPU"], "政策": ["补贴", "政策"]}})
    items = dig(dg, "items") or []
    by_title = {(i.get("title") or "").strip(): i for i in items}
    ok = check("市场情报", "dedupe_topics_source_kept",
               st == 200 and dig(dg, "total_in") == 4
               and dig(dg, "kept") == 3
               and dig(dg, "duplicates_dropped") == 1
               and by_title.get("AI 芯片涨价", {}).get("topics") == ["芯片"]
               and by_title.get("新能源补贴新政", {}).get("topics") == ["政策"]
               and by_title.get("AI 芯片涨价", {}).get("source") == "feed-a"
               and "AI 芯片涨价" in (dig(dg, "digest_markdown") or ""),
               f"status={st} kept={dig(dg, 'kept')}")
    mixed = ENTRIES + [{"title": "他空间", "url": "https://x.example/9",
                        "source": "f", "space_id": sid_b}]
    st, dg2 = cli.req("POST", "/v1/data/market-intel/digest", {
        "space_id": sid_a, "entries": mixed})
    ok2 = check("市场情报", "foreign_space_entry_dropped",
                st == 200 and dig(dg2, "foreign_dropped") == 1
                and all(i.get("title") != "他空间"
                        for i in (dig(dg2, "items") or [])),
                f"status={st} foreign={dig(dg2, 'foreign_dropped')}")
    verdict("市场情报", "E2E通过" if ok and ok2 else "缺陷")

    # --- 问卷分析：计数/量表/PII脱敏/小样本抑制/越界明示 ---
    st, sv = cli.req("POST", "/v1/data/survey/analyze", {
        "space_id": sid_a, "questions": QUESTIONS,
        "responses": RESPONSES})
    q1 = dig(sv, "questions", "q1") or {}
    q2 = dig(sv, "questions", "q2") or {}
    q3 = dig(sv, "questions", "q3") or {}
    joined = " ".join(q3.get("samples") or [])
    ok = check("问卷分析", "counts_scale_pii_redacted",
               st == 200 and dig(sv, "response_count") == 4
               and q1.get("counts") == {"满意": 3, "一般": 1, "不满": 0}
               and dig(q1, "percents", "满意") == 75.0
               and q2.get("mean") == 4.25 and q2.get("median") == 4.5
               and q3.get("answered") == 3
               and "a@b.com" not in joined
               and "13812345678" not in joined
               and "[已脱敏]" in joined,
               f"status={st} q1={str(q1)[:160]}")
    st, sv2 = cli.req("POST", "/v1/data/survey/analyze", {
        "space_id": sid_a, "questions": QUESTIONS,
        "responses": RESPONSES[:2], "min_sample": 3})
    ok2 = check("问卷分析", "small_sample_suppressed",
                st == 200
                and dig(sv2, "questions", "q1", "suppressed") is True
                and "counts" not in (dig(sv2, "questions", "q1") or {}),
                f"status={st}")
    st, sv3 = cli.req("POST", "/v1/data/survey/analyze", {
        "space_id": sid_a, "questions": QUESTIONS,
        "responses": [{"q2": 99}, {"q2": 3}, {"q2": 4}, {"q2": 5}]})
    ok3 = check("问卷分析", "out_of_range_invalid_counted",
                st == 200
                and dig(sv3, "questions", "q2", "invalid") == 1
                and dig(sv3, "questions", "q2", "count") == 3,
                f"status={st}")
    st, _ = cli.req("POST", "/v1/data/survey/analyze", {
        "space_id": sid_a,
        "questions": [{"id": "q", "type": "eval"}], "responses": []})
    ok4 = check("问卷分析", "bad_question_type_rejected", st == 422,
                f"status={st}")
    verdict("问卷分析",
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
