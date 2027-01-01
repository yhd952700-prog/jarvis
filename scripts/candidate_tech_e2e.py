#!/usr/bin/env python3
"""候选104技术簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

技术簇 26 项 = 技术20（七薄切片网关面 /v1/tech-cluster/* +
存量保留13项唯一权威核实）+ 技术组6（日志/API调试/DB只读网关面
/v1/tech-ops/* + 代码审查/自动测试/服务器监控存量权威核实）。
存量保留项只核 overview 登记 + 权威路径实盘在位，不冒充网关
E2E；committed_to_disk/bypasses_release_gate/egress/auto_merged
恒 False 如实核。隔离：临时数据目录+随机端口+双 Space 种子，
不碰生产数据，不填真实 Key，不外发。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_tech_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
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
sys.path.insert(0, str(REPO))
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
    root = Path(tempfile.mkdtemp(prefix="jarvis-tech-e2e-"))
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
        "JARVIS_TECH_OPS_DB_DIR": str(data / "tech-ops-db"),
        "JARVIS_METRICS_TOKEN": "e2e-metrics-token",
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
                           {"name": f"技术E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") if cid else (0, {})
        sid = dig(sp, "space", "space_id") or dig(comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    (cid_a, sid_a), (_, sid_b) = spaces["A"], spaces["B"]
    st, bot = cli.req("POST", "/v1/workbench/bots",
                      {"name": "JARVIS CEO", "job": "总负责人",
                       "company_id": cid_a, "space_id": sid_a})
    check("harness", "create_bot", st == 201, f"status={st}")

    # --- 权限负例 ---
    st, _ = cli.req("GET", f"/v1/tech-cluster/overview?space_id={sid_a}",
                    token=None)
    check("权限门", "unauth_overview_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/tech-ops/logs/analyze",
                    {"space_id": sid_a, "lines": []}, token=None)
    check("权限门", "unauth_logs_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("GET", "/v1/tech-cluster/overview?space_id=nope-e2e")
    check("权限门", "fake_space_404", st == 404, f"status={st}")

    # --- 总览：wired7 + retained 登记 + not_exposed 诚实 ---
    st, ov = cli.req("GET", f"/v1/tech-cluster/overview?space_id={sid_a}")
    retained = {x.get("key") for x in dig(ov, "retained") or []}
    ok_ov = check(
        "总览", "overview_wired_retained_not_exposed",
        st == 200 and len(dig(ov, "wired") or []) == 7
        and {"performance_tuning", "dr_drill", "offline_sync",
             "plugin_sandbox", "tracing", "chaos_test", "data_migration",
             "message_queue", "fulltext_search", "vector_search",
             "checkpoint_resume", "hot_update", "i18n"} <= retained
        and "flag_persistence_restart_clears" in (dig(ov, "not_exposed")
                                                  or [])
        and dig(ov, "bypasses_release_gate") is False
        and dig(ov, "committed_to_disk") is False
        and dig(ov, "egress") is False,
        f"status={st} retained={len(retained)}")

    # --- 功能开关：owner 定义/评估/未定义默认关/他Space作用域外 ---
    st, fd = cli.req("POST", "/v1/tech-cluster/feature-flags/define", {
        "space_id": sid_a, "key": "e2e_flag", "spaces": [sid_a],
        "approval_required": True})
    ok = check("功能开关", "define_not_persisted_honest",
               st == 200 and dig(fd, "defined") is True
               and dig(fd, "persisted") is False, f"status={st}")
    st, fe = cli.req("POST", "/v1/tech-cluster/feature-flags/evaluate",
                     {"space_id": sid_a, "key": "e2e_flag"})
    st2, fe2 = cli.req("POST", "/v1/tech-cluster/feature-flags/evaluate",
                       {"space_id": sid_a, "key": "undefined_e2e"})
    st3, fe3 = cli.req("POST", "/v1/tech-cluster/feature-flags/evaluate",
                       {"space_id": sid_b, "key": "e2e_flag"})
    ok2 = check("功能开关", "evaluate_scope_default_off_approval_passthrough",
                st == 200 and dig(fe, "enabled") is True
                and dig(fe, "approval_required") is True
                and dig(fe2, "enabled") is False
                and dig(fe3, "enabled") is False,
                f"statuses={st}/{st2}/{st3}")
    verdict("功能开关", "E2E通过" if ok and ok2 else "缺陷")

    # --- 时区货币：UTC转本地/整数最小单位/裸时间拒/过期汇率拒 ---
    st, mt = cli.req("POST", "/v1/tech-cluster/money-time/convert", {
        "space_id": sid_a, "timestamp_utc": "2026-12-24T12:00:00Z",
        "zone": "Asia/Shanghai", "minor": 12345, "currency": "USD"})
    ok = check("时区货币", "utc_to_local_minor_units",
               st == 200
               and str(dig(mt, "local") or "").startswith("2026-12-24 20:00")
               and dig(mt, "money") == "USD 123.45"
               and dig(mt, "converted") is None, f"status={st}")
    st, _ = cli.req("POST", "/v1/tech-cluster/money-time/convert", {
        "space_id": sid_a, "timestamp_utc": "2026-12-24T12:00:00",
        "zone": "Asia/Shanghai", "minor": 100, "currency": "USD"})
    st2, _ = cli.req("POST", "/v1/tech-cluster/money-time/convert", {
        "space_id": sid_a, "timestamp_utc": "2026-12-24T12:00:00Z",
        "zone": "UTC", "minor": 10000, "currency": "USD",
        "to_currency": "CNY", "now_utc": "2026-12-24T12:00:00Z",
        "fx_snapshot": {"from": "USD", "to": "CNY", "rate": "7.2",
                        "source": "e2e",
                        "as_of_utc": "2026-12-20T00:00:00Z"},
        "max_age_seconds": 3600})
    st3, _ = cli.req("POST", "/v1/tech-cluster/money-time/convert", {
        "space_id": sid_a, "timestamp_utc": "2026-12-24T12:00:00Z",
        "zone": "UTC", "minor": 10000, "currency": "USD",
        "to_currency": "CNY"})
    ok2 = check("时区货币", "naive_stale_fx_sourceless_fx_rejected",
                st == 422 and st2 == 422 and st3 == 422,
                f"statuses={st}/{st2}/{st3}")
    verdict("时区货币", "E2E通过" if ok and ok2 else "缺陷")

    # --- 断点续传：账本 offset/SHA/跨Space/不落盘诚实 ---
    st, up = cli.req("POST", "/v1/tech-cluster/uploads/ledger", {
        "space_id": sid_a, "total_bytes": 5, "filename": "a.txt"})
    uid = dig(up, "upload_id")
    ok = check("断点续传", "ledger_create_no_disk_commit",
               st == 201 and bool(uid)
               and dig(up, "committed_to_disk") is False
               and dig(up, "transport_authority") == "/v1/files/tus",
               f"status={st}")
    chunk = base64.b64encode(b"hello").decode()
    st, _ = cli.req("POST", f"/v1/tech-cluster/uploads/ledger/{uid}/append",
                    {"space_id": sid_b, "offset": 0, "chunk_base64": chunk})
    st2, _ = cli.req("POST",
                     f"/v1/tech-cluster/uploads/ledger/{uid}/append",
                     {"space_id": sid_a, "offset": 3, "chunk_base64": chunk})
    st3, ap = cli.req("POST",
                      f"/v1/tech-cluster/uploads/ledger/{uid}/append",
                      {"space_id": sid_a, "offset": 0, "chunk_base64": chunk})
    ok2 = check("断点续传", "cross_space_wrong_offset_rejected_append_ok",
                st == 422 and st2 == 422 and st3 == 200
                and dig(ap, "offset") == 5,
                f"statuses={st}/{st2}/{st3}")
    st, done = cli.req("POST",
                       f"/v1/tech-cluster/uploads/ledger/{uid}/complete",
                       {"space_id": sid_a})
    ok3 = check("断点续传", "complete_sha256_no_disk_commit",
                st == 200
                and dig(done, "sha256")
                == hashlib.sha256(b"hello").hexdigest()
                and dig(done, "committed_to_disk") is False,
                f"status={st}")
    verdict("断点续传", "E2E通过" if ok and ok2 and ok3 else "缺陷")

    # --- 实时协作编辑：并发冲突不自动合并/在场跨Space过滤 ---
    st, col = cli.req("POST", "/v1/tech-cluster/collab/check", {
        "space_id": sid_a, "vector_a": {"a": 2}, "vector_b": {"b": 1},
        "peers": [{"actor": "x", "space_id": sid_a, "last_seen_utc": 100},
                  {"actor": "y", "space_id": sid_b, "last_seen_utc": 100}],
        "now": 110, "ttl_seconds": 60})
    ok = check("实时协作编辑", "concurrent_conflict_presence_isolated",
               st == 200 and dig(col, "relation") == "concurrent"
               and dig(col, "conflict") is True
               and dig(col, "auto_merged") is False
               and [p.get("actor") for p in
                    dig(col, "presence", "online") or []] == ["x"]
               and dig(col, "presence", "other_space") == 1,
               f"status={st}")
    verdict("实时协作编辑", "E2E通过" if ok else "缺陷")

    # --- 边缘计算：云边缘须批准/NC权重拒/egress恒False ---
    st, ed = cli.req("POST", "/v1/tech-cluster/edge/readiness", {
        "space_id": sid_a, "target": "cloud_edge",
        "model": {"license": "MIT", "size_mb": 100},
        "device": {"ram_mb": 4096, "disk_free_mb": 10000}})
    st2, ed2 = cli.req("POST", "/v1/tech-cluster/edge/readiness", {
        "space_id": sid_a,
        "model": {"license": "CC-BY-NC-4.0", "size_mb": 100},
        "device": {"ram_mb": 4096, "disk_free_mb": 10000}})
    ok = check("边缘计算", "cloud_needs_approval_nc_rejected_no_egress",
               st == 200 and dig(ed, "ready") is False
               and dig(ed, "egress") is False
               and dig(ed, "hughes_approval_required") is True
               and st2 == 200 and dig(ed2, "ready") is False,
               f"statuses={st}/{st2}")
    verdict("边缘计算", "E2E通过" if ok else "缺陷")

    # --- 容量规划：超预算 block/无预算拒 ---
    st, cap = cli.req("POST", "/v1/tech-cluster/capacity/assess", {
        "space_id": sid_a, "usage": {"disk_quota_pct": 101},
        "budgets": {"disk_quota_pct": 100}})
    st2, _ = cli.req("POST", "/v1/tech-cluster/capacity/assess",
                     {"space_id": sid_a, "usage": {}, "budgets": {}})
    ok = check("容量规划", "over_budget_block_empty_budgets_rejected",
               st == 200 and dig(cap, "decision") == "block"
               and st2 == 422, f"statuses={st}/{st2}")
    verdict("容量规划", "E2E通过" if ok else "缺陷")

    # --- 灰度发布：绕正式包门拒/promote不绕门 ---
    metrics = {"rollout_pct": 10, "error_rate": 0,
               "max_error_rate": 0.01, "samples": 1000, "min_samples": 100}
    st, _ = cli.req("POST", "/v1/tech-cluster/canary/decide", {
        "space_id": sid_a, "bypass_release_gate": True,
        "metrics": metrics})
    st2, can = cli.req("POST", "/v1/tech-cluster/canary/decide",
                       {"space_id": sid_a, "metrics": metrics})
    ok = check("灰度发布", "bypass_rejected_promote_keeps_release_gate",
               st == 422 and st2 == 200
               and dig(can, "decision") == "promote"
               and dig(can, "bypasses_release_gate") is False
               and dig(can, "requires_formal_release_gate") is True,
               f"statuses={st}/{st2}")
    verdict("灰度发布", "E2E通过" if ok else "缺陷")

    # --- 日志分析：聚类/跨Space丢弃/样本脱敏 ---
    lines = [
        "2026-12-24T01:00:00 ERROR worker failed id=123 took 45ms",
        "2026-12-24T01:01:00 ERROR worker failed id=987 took 12ms",
        "2026-12-24T01:02:00 INFO worker ok",
        json.dumps({"level": "ERROR", "message": "mine boom",
                    "space_id": sid_a}),
        json.dumps({"level": "ERROR", "message": "theirs boom",
                    "space_id": sid_b}),
        "ERROR auth failed token=" + "sk" + "-secretvalue123456",
    ]
    st, lg = cli.req("POST", "/v1/tech-ops/logs/analyze",
                     {"space_id": sid_a, "lines": lines})
    ok = check("日志分析", "clusters_cross_space_dropped_redacted",
               st == 200 and dig(lg, "dropped_cross_space") == 1
               and "theirs" not in str(dig(lg, "clusters"))
               and "secretvalue123456" not in str(lg)
               and dig(lg, "levels", "ERROR") == 4,
               f"status={st} total={dig(lg, 'total')}")
    verdict("日志分析", "E2E通过" if ok else "缺陷")

    # --- API调试：回环真执行本网关 health/SSRF拒/外发不自批 ---
    st, ad = cli.req("POST", "/v1/tech-ops/api-debug/execute", {
        "space_id": sid_a, "method": "GET",
        "url": f"http://127.0.0.1:{port}/v1/health",
        "expect": {"status": 200}})
    ok = check("API调试", "loopback_execute_assertions",
               st == 200 and dig(ad, "status") == 200
               and dig(ad, "assertions_passed") is True,
               f"status={st}")
    sts = []
    for url in ("http://169.254.169.254/latest/meta-data/",
                "http://10.0.0.5/admin",
                "file:///etc/passwd",
                "https://evil.example.com/"):
        stx, _ = cli.req("POST", "/v1/tech-ops/api-debug/execute",
                         {"space_id": sid_a, "method": "GET", "url": url})
        sts.append(stx)
    ok2 = check("API调试", "ssrf_external_rejected_no_self_approve",
                all(s in (403, 422) for s in sts), f"statuses={sts}")
    verdict("API调试", "E2E通过" if ok and ok2 else "缺陷")

    # --- 数据库管理：Space目录种子只读查/写拒/跨Space不可见 ---
    digest = hashlib.sha256(sid_a.encode()).hexdigest()[:32]
    db_dir = data / "tech-ops-db" / digest
    db_dir.mkdir(parents=True, exist_ok=True)
    from src.common.sqlite_connection import connect_sqlite

    conn = connect_sqlite(str(db_dir / "demo.db"))
    conn.execute("CREATE TABLE t (name TEXT, n INTEGER)")
    conn.execute("INSERT INTO t VALUES ('alpha', 3)")
    conn.commit()
    conn.close()
    st, dq = cli.req("POST", "/v1/tech-ops/db/query", {
        "space_id": sid_a, "db": "demo.db",
        "sql": "SELECT name, n FROM t"})
    ok = check("数据库管理", "readonly_select_true_rows",
               st == 200 and "alpha" in str(dq), f"status={st}")
    st, _ = cli.req("POST", "/v1/tech-ops/db/query", {
        "space_id": sid_a, "db": "demo.db",
        "sql": "DELETE FROM t"})
    st2, _ = cli.req("POST", "/v1/tech-ops/db/query", {
        "space_id": sid_b, "db": "demo.db",
        "sql": "SELECT name FROM t"})
    st3, _ = cli.req("POST", "/v1/tech-ops/db/query", {
        "space_id": sid_a, "db": "../demo.db",
        "sql": "SELECT name FROM t"})
    ok2 = check("数据库管理", "write_cross_space_escape_rejected",
                st == 422 and st2 == 422 and st3 == 422,
                f"statuses={st}/{st2}/{st3}")
    verdict("数据库管理", "E2E通过" if ok and ok2 else "缺陷")

    # --- 服务器监控：health+metrics 真面 ---
    st, _ = cli.req("GET", "/v1/health", token=None)
    st2, met = cli.req("GET", "/v1/metrics/prometheus",
                       token="e2e-metrics-token")
    ok = check("服务器监控", "health_metrics_live",
               st == 200 and st2 == 200 and bool(str(met).strip()),
               f"statuses={st}/{st2}")
    verdict("服务器监控",
            "存量权威在位+health/metrics真调用" if ok else "缺陷")

    # --- 存量保留13 + 代码审查/自动测试：权威路径实盘核实 ---
    retained_paths = {
        "性能调优": "src/performance",
        "灾备演练": "src/backup/dr_readiness.py",
        "离线同步": "src/sync",
        "插件沙箱": "src/plugins/sandbox",
        "链路追踪": "src/observability/tracing.py",
        "混沌测试": "src/reliability/chaos_drill.py",
        "数据迁移": "src/upgrade",
        "消息队列": "src/kernels",
        "全文搜索": "src/common/fulltext_search.py",
        "向量搜索": "src/knowledge/vector_store.py",
        "断点恢复": "src/tasks/checkpoint.py",
        "热更新": "src/upgrade",
        "国际化": "frontend/src/workbench/locales/en-dict.ts",
        "代码审查": "src/ai/code_graph.py",
        "自动测试": "tests/test_tech20_candidates.py",
    }
    for item, rel in retained_paths.items():
        exists = (REPO / rel).exists()
        okx = check(item, "retained_authority_on_disk",
                    exists and ok_ov, f"path={rel}")
        verdict(item, "存量权威在位核实(overview登记+路径实盘)"
                if okx else "缺陷")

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
