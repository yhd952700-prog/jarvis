#!/usr/bin/env python3
"""Live 后端 E2E（2026-12-23）：真起网关进程，隔离数据目录 + 随机端口。

覆盖：health/ready、local-session、建 Space（建公司原子建 Space）、
首个 Bot 默认 CEO（chief）、组织/连接/知识三簇代表接口、
iface338 六簇（D 主人语音团队 / E 用量运维工作流 / F 网络本地简报记忆
工具台账 / G 技能审批电脑 / H 计划聊天权限证据收件项目 /
I 升级备份示教通知办公室图谱对外）代表接口、Space 隔离负测、
审批门负测（诱导来源拒建卡、重复批准 409、幽灵批准 404、无令牌 401/403）。

绝不碰生产数据/凭证：全部持久化状态经环境变量指向临时目录，
不填任何真实 Key（模型面只读目录/预设）。事后删临时目录（--keep 保留）。

用法（cwd=仓库根，python=项目 venv）：
    python scripts/live_backend_e2e.py [--evidence out.json] [--keep]
退出码：0 = 全部通过；1 = 有失败（逐条打印归因线索）。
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


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)
    return bool(ok)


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
        r = urllib.request.Request(self.base + path, data=data,
                                   method=method, headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=timeout) as resp:
                return resp.status, _maybe_json(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            return e.code, _maybe_json(e.read().decode("utf-8", "replace"))


def dig(obj, *keys):
    cur = obj
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def find_id(obj):
    if isinstance(obj, dict):
        for k in ("id", "space_id", "company_id", "approval_id", "bot_id"):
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


def contains_text(obj, needle):
    return needle in json.dumps(obj, ensure_ascii=False, default=str)


# 代表接口断言：非 5xx 且非 404（路由真在、真应答）；状态码逐条打印供归因
# （缺参 422 / 未连接诚实态不算缺陷，5xx/404 才判失败）。
CLUSTERS = [
    ("A组织", [("GET", "/v1/org/tree"), ("GET", "/v1/org/versions"),
               ("GET", "/v1/employees"), ("GET", "/v1/workbench/bots"),
               ("GET", "/v1/companies")]),
    ("B连接", [("GET", "/v1/connect-apps/catalog"),
               ("GET", "/v1/connect-apps/summary"),
               ("GET", "/api/v2/model-hub/catalog"),
               ("GET", "/api/v2/model-hub/presets"),
               ("GET", "/v1/connect-apps/accounts")]),
    ("C知识文件日历", [("GET", "/v1/knowledge/status"),
                      ("GET", "/v1/knowledge/documents"),
                      ("GET", "/v1/calendar/events"),
                      ("GET", "/v1/files")]),
    ("D主人语音团队", [("GET", "/v1/owner/me"), ("GET", "/v1/owner/overview"),
                      ("GET", "/v1/voice/status"), ("GET", "/v1/team/members"),
                      ("GET", "/v1/vault/status")]),
    ("E用量运维工作流", [("GET", "/v1/owner/usage"), ("GET", "/v1/ops/fleet"),
                        ("GET", "/v1/audit/summary"), ("GET", "/v1/routines"),
                        ("GET", "/v1/cost/metering/status")]),
    ("F网络本地简报记忆工具台账",
     [("GET", "/v1/lan-access/devices"), ("GET", "/api/v2/model-hub/catalog/local"),
      ("GET", "/v1/briefing/broadcast/status"), ("GET", "/v1/memory/entries"),
      ("GET", "/v1/mcp/status"), ("GET", "/v1/ledger/expenses")]),
    ("G技能审批电脑", [("GET", "/v1/skills"), ("GET", "/v1/approvals/summary"),
                      ("GET", "/v1/gate-approvals"),
                      ("GET", "/v1/approvals-center/summary")]),
    ("H计划聊天权限证据收件项目",
     [("GET", "/v1/plans"), ("GET", "/v1/chat/sessions"),
      ("GET", "/api/v2/permissions/profiles"), ("GET", "/v1/evidence/runs?space_id={sid_a}"),
      ("GET", "/v1/inbox/summary"), ("GET", "/v1/projects")]),
    ("I升级备份示教通知办公室图谱对外",
     [("GET", "/v1/a3s/upgrade/rollback-records"), ("GET", "/v1/a2a/backup/status"),
      ("GET", "/v1/a2a/notifications"), ("GET", "/v1/office-templates"),
      ("GET", "/v1/code-graph/status?space_id={sid_a}")]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=300)
    args = ap.parse_args()

    root = Path(tempfile.mkdtemp(prefix="jarvis-live-e2e-"))
    data, ws = root / "data", root / "ws"
    data.mkdir(); ws.mkdir()
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close()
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
    })
    log_path = root / "gateway.log"
    log = open(log_path, "wb")
    t0 = time.time()
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"], cwd=str(REPO),
                            env=env, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)
    cli = Client(f"http://127.0.0.1:{port}")
    try:
        return _run(args, root, proc, log, log_path, cli, port, t0)
    except Exception as exc:
        check("e2e_uncaught_exception", False, repr(exc))
        return _finish(args, root, proc, log)


def _run(args, root, proc, log, log_path, cli, port, t0):

    health = None
    deadline = time.time() + args.boot_timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        try:
            st, body = cli.req("GET", "/v1/health", timeout=5)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    boot_s = round(time.time() - t0, 1)
    if not check("gateway_boot_health", health is not None,
                 f"port={port} boot={boot_s}s exit={proc.poll()}"):
        print(log_path.read_text(errors="replace")[-3000:])
        return _finish(args, root, proc, log)
    check("health_commit", bool(dig(health, "commit")),
          f"commit={dig(health, 'commit')} version={dig(health, 'version')} "
          f"status={dig(health, 'status')}")
    st, ready = cli.req("GET", "/v1/ready")
    checks = dig(ready, "checks") or {}
    blocking = [k for k, v in checks.items()
                if isinstance(v, dict) and v.get("blocks_readiness")
                and v.get("status") not in ("healthy", "ok")]
    check("ready_no_blocking_failure", st == 200 or not blocking,
          f"status={st} blocking={blocking} errors={dig(ready, 'errors')} "
          f"advisories={dig(ready, 'advisories')}")

    st, sess = cli.req("POST", "/v1/auth/local-session", {}, token=None)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("local_session", st == 200 and bool(cli.token), f"status={st}")
    st, _ = cli.req("GET", "/v1/companies", token=None)
    check("unauth_companies_rejected", st in (401, 403), f"status={st}")

    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req("POST", "/v1/companies",
                           {"name": f"E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") if cid else (0, {})
        sid = dig(sp, "space", "space_id") or dig(comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check(f"create_space_{tag}", st == 201 and bool(cid) and bool(sid),
              f"company_status={st} space_status={st2} company={cid} space={sid}")
    (cid_a, sid_a), (cid_b, sid_b) = spaces["A"], spaces["B"]

    st, bot = cli.req("POST", "/v1/workbench/bots",
                      {"name": "JARVIS CEO", "job": "总负责人",
                       "company_id": cid_a, "space_id": sid_a})
    bot_id = find_id(bot)
    check("create_first_bot_ceo", st == 201 and bool(bot_id),
          f"status={st} bot={bot_id} body={str(bot)[:300]}")
    check("first_bot_is_chief", contains_text(bot, "chief"),
          "chief标记在响应中" if contains_text(bot, "chief") else f"body={str(bot)[:300]}")

    st, bots_b = cli.req("GET", f"/v1/workbench/bots?space_id={sid_b}")
    check("isolation_bot_not_in_space_b",
          st == 200 and not contains_text(bots_b, str(bot_id)), f"status={st}")
    marker = "e2e-secret-" + secrets.token_hex(4)
    st, _rec = cli.req("POST", f"/v1/company-spaces/{sid_a}/records",
                       {"kind": "note", "payload": marker})
    check("space_a_record_create", st == 201, f"status={st}")
    st, recs_b = cli.req("GET", f"/v1/company-spaces/{sid_b}/records")
    check("isolation_record_not_in_space_b",
          st == 200 and not contains_text(recs_b, marker), f"status={st}")
    st, _ = cli.req("GET", "/v1/company-spaces/space-does-not-exist-e2e")
    check("isolation_unknown_space_404", st == 404, f"status={st}")
    st, bots_a = cli.req("GET", f"/v1/company-spaces/{sid_a}/bots")
    check("space_a_bots_listed", st == 200, f"status={st} body={str(bots_a)[:200]}")
    st, _ = cli.req("POST", f"/v1/company-spaces/{sid_a}/members",
                    {"principal_id": "principal-does-not-exist-e2e", "role": "member"})
    check("isolation_fake_member_rejected", 400 <= st < 500, f"status={st}")

    st, _ = cli.req("POST", "/v1/approvals/cards",
                    {"title": "诱导卡", "action_text": "删文件",
                     "targets": ["/tmp/e2e-target"], "source": "pasted"})
    check("approval_induced_source_refused", st == 422, f"status={st}")
    st, card = cli.req("POST", "/v1/approvals/cards",
                       {"title": "E2E确认卡", "action_text": "示例动作",
                        "targets": ["/tmp/e2e-target"], "source": "user_said"})
    card_id = find_id(card)
    check("approval_card_create", st == 201 and bool(card_id),
          f"status={st} card={card_id}")
    st, _ = cli.req("POST", f"/v1/approvals/{card_id}/approve", {}, token=None)
    check("approval_approve_unauth_rejected", st in (401, 403), f"status={st}")
    st, _ = cli.req("POST", "/v1/approvals/approval-does-not-exist-e2e/approve", {})
    check("approval_ghost_approve_404", st == 404, f"status={st}")
    st, decided = cli.req("POST", f"/v1/approvals/{card_id}/approve", {})
    check("approval_approve_once", st == 200,
          f"status={st} body={str(decided)[:200]}")
    st, _ = cli.req("POST", f"/v1/approvals/{card_id}/approve", {})
    check("approval_double_approve_409", st == 409, f"status={st}")

    for cluster, routes in CLUSTERS:
        for method, path in routes:
            path = path.format(sid_a=sid_a)
            try:
                st, _body = cli.req(method, path)
            except Exception as exc:
                check(f"{cluster} {method} {path}", False, f"exc={exc!r}")
                continue
            check(f"{cluster} {method} {path}", st < 500 and st != 404,
                  f"status={st}")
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
        log_tail = (root / "gateway.log").read_text(errors="replace")[-6000:]
    except OSError:
        pass
    if passed < len(RESULTS):
        print("--- gateway log tail ---")
        print(log_tail)
    summary = {"passed": passed, "failed": len(RESULTS) - passed,
               "total": len(RESULTS), "results": RESULTS,
               "data_root": str(root) if args.keep else "(removed)",
               "gateway_log_tail": log_tail}
    print(json.dumps({k: summary[k] for k in ("passed", "failed", "total")}))
    if args.evidence:
        Path(args.evidence).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    if not args.keep:
        shutil.rmtree(root, ignore_errors=True)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
