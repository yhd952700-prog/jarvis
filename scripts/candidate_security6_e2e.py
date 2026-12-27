#!/usr/bin/env python3
"""安全簇6项网关接通 live E2E（2026-12-24）：真起隔离网关逐项真调用。

会话注册表/HMAC签验/防篡改审计链/硬件钥匙账本/隐私预算/分级限流
全部走 HTTP 真调用 /v1/security/*；HMAC 钥匙为真保险库 env 条目
（绑 Space A），跨 Space/legacy/假 Space/无令牌/未知 tier 负例全核，
密钥与 session_id 不回显。隔离：临时数据目录+随机端口，不碰生产，
不索取真实 Key。用法（cwd=仓库根）：
    python scripts/candidate_security6_e2e.py [--evidence out.json] [--keep]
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
NO_TOKEN = "__none__"


def check(item, name, ok, detail=""):
    RESULTS.append({"item": item, "name": name, "ok": bool(ok),
                    "detail": str(detail)[:600]})
    print(f"[{'PASS' if ok else 'FAIL'}] {item} {name} {detail}",
          flush=True)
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

    def req(self, method, path, body=None, token="__default__",
            timeout=120):
        data = json.dumps(body).encode() if body is not None else None
        headers = {"Content-Type": "application/json"}
        tok = self.token if token == "__default__" else token
        if tok and tok != NO_TOKEN:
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
    root = Path(tempfile.mkdtemp(prefix="jarvis-sec6-e2e-"))
    data, ws = root / "data", root / "ws"
    data.mkdir()
    ws.mkdir()
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    env = dict(os.environ)
    env.update({
        "APP_ENV": "development", "HOST": "127.0.0.1",
        "PORT": str(port), "LOG_LEVEL": "warning", "TMPDIR": "/tmp",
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
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"],
                            cwd=str(REPO), env=env, stdout=log,
                            stderr=subprocess.STDOUT,
                            start_new_session=True)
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
            st, body = cli.req("GET", "/v1/health", timeout=5)
            if st == 200:
                health = body
                break
        except Exception:
            pass
        time.sleep(0.5)
    if not check("harness", "gateway_boot_health", health is not None,
                 f"port={port} boot={round(time.time() - t0, 1)}s "
                 f"exit={proc.poll()}"):
        print(log_path.read_text(errors="replace")[-3000:])
        return _finish(args, root, proc, log)

    st, sess = cli.req("POST", "/v1/auth/local-session", {},
                       token=NO_TOKEN)
    cli.token = (dig(sess, "token") or dig(sess, "access_token")
                 or dig(sess, "session", "token"))
    check("harness", "local_session", st == 200 and bool(cli.token),
          f"status={st}")

    spaces = {}
    for tag in ("A", "B"):
        st, comp = cli.req(
            "POST", "/v1/companies",
            {"name": f"安全6E2E公司{tag}-{secrets.token_hex(3)}"})
        cid = dig(comp, "company", "company_id") or find_id(comp)
        st2, sp = cli.req("GET", f"/v1/companies/{cid}/space") \
            if cid else (0, {})
        sid = dig(sp, "space", "space_id") \
            or dig(comp, "company", "space_id")
        spaces[tag] = (cid, sid)
        check("harness", f"create_space_{tag}",
              st == 201 and bool(cid) and bool(sid), f"space={sid}")
    (cid_a, sid_a), (_, sid_b) = spaces["A"], spaces["B"]
    st, _bot = cli.req("POST", "/v1/workbench/bots",
                       {"name": "JARVIS CEO", "job": "总负责人",
                        "company_id": cid_a, "space_id": sid_a})
    check("harness", "create_bot", st == 201, f"status={st}")

    secret = "e2e-hmac-" + secrets.token_hex(8)

    # --- 权限负例 ---
    st, _ = cli.req("GET", f"/v1/security/sessions?space_id={sid_a}",
                    token=NO_TOKEN)
    check("权限门", "unauth_401", st in (401, 403), f"status={st}")
    st, _ = cli.req("POST", "/v1/security/sessions",
                    {"space_id": "nope-e2e", "subject": "x"})
    check("权限门", "fake_space_404", st == 404, f"status={st}")
    st, _ = cli.req("POST", "/v1/security/sessions", {"subject": "x"})
    check("权限门", "missing_space_422", st == 422, f"status={st}")
    st, _ = cli.req("POST", "/v1/security/assess",
                    {"kind": "nope-kind", "payload": {}})
    check("权限门", "unknown_kind_422", st == 422, f"status={st}")

    # --- overview ---
    st, ov = cli.req("GET", f"/v1/security/overview?space_id={sid_a}")
    check("总览", "not_exposed_empty_security6_exposed",
          st == 200 and dig(ov, "not_exposed") == []
          and len(dig(ov, "security6", "exposed") or []) == 6,
          f"status={st} security6={dig(ov, 'security6')}")

    # --- 1 会话注册表 ---
    st, created = cli.req("POST", "/v1/security/sessions",
                          {"space_id": sid_a, "subject": "alice"})
    sid = dig(created, "session_id")
    ok1 = check("会话注册表", "create_201_hash_only",
                st == 201 and bool(sid)
                and dig(created, "stored") == "sha256_hash_only",
                f"status={st}")
    st, val = cli.req("POST", "/v1/security/sessions/validate",
                      {"space_id": sid_a, "session_id": sid})
    ok2 = check("会话注册表", "validate_in_space",
                st == 200 and dig(val, "valid") is True
                and sid not in json.dumps(val), f"status={st}")
    st, val_b = cli.req("POST", "/v1/security/sessions/validate",
                        {"space_id": sid_b, "session_id": sid})
    ok3 = check("会话注册表", "cross_space_invalid",
                st == 200 and dig(val_b, "valid") is False,
                f"status={st}")
    st, lst = cli.req("GET", f"/v1/security/sessions?space_id={sid_a}")
    ok4 = check("会话注册表", "list_no_id_echo",
                st == 200 and dig(lst, "count") == 1
                and sid not in json.dumps(lst), f"status={st}")
    st, rev = cli.req("POST", "/v1/security/sessions/revoke-all",
                      {"space_id": sid_a, "subject": "alice"})
    st2, val2 = cli.req("POST", "/v1/security/sessions/validate",
                        {"space_id": sid_a, "session_id": sid})
    ok5 = check("会话注册表", "revoke_all_then_invalid",
                dig(rev, "revoked_count") == 1
                and dig(val2, "valid") is False, f"rev={rev}")
    verdict("会话注册表",
            "E2E通过" if all([ok1, ok2, ok3, ok4, ok5]) else "缺陷")

    # --- 2 HMAC（真保险库 env 条目绑 Space A） ---
    st, entry = cli.req("POST", "/v1/vault/entries", {
        "type": "env", "label": "e2e-hmac",
        "fields": {"name": "hmac-key", "value": secret},
        "space_id": sid_a})
    ok0 = check("HMAC签名", "vault_env_entry_created",
                st == 201 and secret not in json.dumps(entry),
                f"status={st} entry={str(entry)[:200]}")
    st, signed = cli.req("POST", "/v1/security/hmac/sign", {
        "space_id": sid_a, "key_name": "hmac-key", "data": "hello"})
    sig = dig(signed, "signature_hex")
    ok1 = check("HMAC签名", "sign_real_no_key_echo",
                st == 200 and dig(signed, "ok") is True and bool(sig)
                and secret not in json.dumps(signed),
                f"status={st}")
    st, ver = cli.req("POST", "/v1/security/hmac/verify", {
        "space_id": sid_a, "key_name": "hmac-key", "data": "hello",
        "signature_hex": sig or ""})
    ok2 = check("HMAC签名", "verify_ok",
                st == 200 and dig(ver, "ok") is True, f"status={st}")
    st, ver2 = cli.req("POST", "/v1/security/hmac/verify", {
        "space_id": sid_a, "key_name": "hmac-key", "data": "tampered",
        "signature_hex": sig or ""})
    ok3 = check("HMAC签名", "verify_tamper_rejected",
                st == 200 and dig(ver2, "ok") is False, f"status={st}")
    st, cross = cli.req("POST", "/v1/security/hmac/sign", {
        "space_id": sid_b, "key_name": "hmac-key", "data": "hello"})
    ok4 = check("HMAC签名", "cross_space_key_invisible",
                st == 200 and dig(cross, "ok") is False
                and secret not in json.dumps(cross), f"status={st}")
    verdict("HMAC签名",
            "E2E通过" if all([ok0, ok1, ok2, ok3, ok4]) else "缺陷")

    # --- 3 防篡改审计链 ---
    st, app1 = cli.req("POST", "/v1/security/audit-chain/append", {
        "space_id": sid_a, "event_type": "login", "actor": "alice",
        "detail": {"result": "ok"}})
    ok1 = check("防篡改审计链", "append_201_verify_ok",
                st == 201 and dig(app1, "verify", "ok") is True
                and dig(app1, "runtime_audit_trail") is False,
                f"status={st}")
    st, app2 = cli.req("POST", "/v1/security/audit-chain/append", {
        "space_id": sid_a, "event_type": "export", "detail": {}})
    ok2 = check("防篡改审计链", "chain_grows_linked",
                st == 201 and dig(app2, "verify", "records") == 2
                and dig(app2, "record", "prev_hash")
                == dig(app1, "record", "hash"), f"status={st}")
    st, chain_b = cli.req(
        "GET", f"/v1/security/audit-chain?space_id={sid_b}")
    ok3 = check("防篡改审计链", "cross_space_empty",
                st == 200 and dig(chain_b, "count") == 0,
                f"status={st}")
    st, bad = cli.req("POST", "/v1/security/audit-chain/append", {
        "space_id": sid_a, "event_type": "x",
        "detail": {"api_key": secret}})
    ok4 = check("防篡改审计链", "plaintext_field_422_no_echo",
                st == 422 and secret not in json.dumps(bad),
                f"status={st}")
    verdict("防篡改审计链",
            "E2E通过" if all([ok1, ok2, ok3, ok4]) else "缺陷")

    # --- 4 硬件钥匙账本 ---
    fp = "a" * 64
    st, hk = cli.req("POST", "/v1/security/hardware-keys", {
        "space_id": sid_a, "credential_id": "hk1",
        "public_key_fingerprint": fp, "label": "e2e"})
    ok1 = check("硬件钥匙账本", "register_201_honest",
                st == 201 and dig(hk, "webauthn_ceremony") is False
                and dig(hk, "private_key_stored") is False,
                f"status={st}")
    st, hk_b = cli.req(
        "GET", f"/v1/security/hardware-keys?space_id={sid_b}")
    ok2 = check("硬件钥匙账本", "cross_space_empty",
                st == 200 and dig(hk_b, "count") == 0, f"status={st}")
    st, hk_bad = cli.req("POST", "/v1/security/hardware-keys", {
        "space_id": sid_a, "credential_id": "hk2",
        "public_key_fingerprint": "-----BEGIN " + "PRIVATE KEY-----" + fp})
    ok3 = check("硬件钥匙账本", "private_key_422_no_echo",
                st == 422 and "PRIVATE KEY" not in json.dumps(hk_bad),
                f"status={st}")
    st, hk_rev = cli.req("POST", "/v1/security/hardware-keys/revoke", {
        "space_id": sid_a, "credential_id": "hk1"})
    ok4 = check("硬件钥匙账本", "revoke",
                st == 200 and dig(hk_rev, "revoked") is True,
                f"status={st}")
    verdict("硬件钥匙账本",
            "E2E通过" if all([ok1, ok2, ok3, ok4]) else "缺陷")

    # --- 5 隐私计算 ---
    st, budget = cli.req(
        "GET", f"/v1/security/privacy-budget?space_id={sid_a}")
    ok1 = check("隐私计算", "budget_status_honest",
                st == 200 and dig(budget, "remaining_epsilon") == 1.0
                and dig(budget, "formal_guarantee") is False,
                f"status={st}")
    st, small = cli.req("POST", "/v1/security/privacy-budget/count", {
        "space_id": sid_a, "count": 3, "epsilon": 0.5})
    ok2 = check("隐私计算", "small_cell_suppressed_no_spend",
                st == 200 and dig(small, "released") is False
                and dig(small, "reason") == "small_cell"
                and dig(small, "remaining_epsilon") == 1.0,
                f"status={st}")
    st, rel = cli.req("POST", "/v1/security/privacy-budget/count", {
        "space_id": sid_a, "count": 100, "epsilon": 0.6})
    ok3 = check("隐私计算", "dp_count_released_spends",
                st == 200 and dig(rel, "released") is True
                and isinstance(dig(rel, "noisy_count"), int),
                f"status={st} rel={rel}")
    st, over = cli.req("POST", "/v1/security/privacy-budget/count", {
        "space_id": sid_a, "count": 100, "epsilon": 0.5})
    ok4 = check("隐私计算", "overspend_fail_closed",
                st == 200 and dig(over, "released") is False
                and dig(over, "reason") == "budget_exceeded",
                f"status={st}")
    st, budget_b = cli.req(
        "GET", f"/v1/security/privacy-budget?space_id={sid_b}")
    ok5 = check("隐私计算", "cross_space_budget_independent",
                st == 200 and dig(budget_b, "remaining_epsilon") == 1.0,
                f"status={st}")
    verdict("隐私计算",
            "E2E通过" if all([ok1, ok2, ok3, ok4, ok5]) else "缺陷")

    # --- 6 分级限流 ---
    st, tiers = cli.req(
        "GET", f"/v1/security/rate-limit/tiers?space_id={sid_a}")
    ok1 = check("分级限流", "tiers_honest_scope",
                st == 200 and dig(tiers, "distributed") is False
                and dig(tiers, "scope") == "gateway_process",
                f"status={st}")
    body = {"space_id": sid_a, "bot_id": "bot1", "tier": "strict",
            "tool": "t1"}
    allowed = 0
    for _ in range(10):
        st, r = cli.req("POST", "/v1/security/rate-limit/check", body)
        if dig(r, "allowed") is True:
            allowed += 1
    st, r11 = cli.req("POST", "/v1/security/rate-limit/check", body)
    ok2 = check("分级限流", "strict_limit_enforced",
                allowed == 10 and dig(r11, "allowed") is False
                and dig(r11, "reason") == "rate_limited",
                f"allowed={allowed}")
    st, r_b = cli.req("POST", "/v1/security/rate-limit/check",
                      {**body, "space_id": sid_b})
    ok3 = check("分级限流", "cross_space_independent",
                st == 200 and dig(r_b, "allowed") is True,
                f"status={st}")
    st, _ = cli.req("POST", "/v1/security/rate-limit/check",
                    {**body, "tier": "nope"})
    ok4 = check("分级限流", "unknown_tier_422", st == 422,
                f"status={st}")
    verdict("分级限流",
            "E2E通过" if all([ok1, ok2, ok3, ok4]) else "缺陷")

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
               "total": len(RESULTS), "items": ITEMS,
               "results": RESULTS,
               "data_root": str(root) if args.keep else "(removed)",
               "gateway_log_tail": log_tail}
    print(json.dumps({"passed": passed,
                      "failed": summary["failed"],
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
