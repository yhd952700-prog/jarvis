#!/usr/bin/env python3
"""候选104安全簇逐项 live E2E（2026-12-24）：真起隔离网关逐项真调用。

安全簇 23 唯一项 = 安全5（保险库/钓鱼/权限审计/脱敏/异地灾备）
+ 安全20 去重18（脱敏/最小权限审计与安全5重叠保留不重造）。
网关暴露面走 HTTP 真调用（/v1/security/*）；状态型台账
（硬件密钥/隐私预算/分级限流/HMAC/审计链追加/会话注册表）网关
诚实 not_exposed，本脚本核 overview 登记 + 库级真调用并明确标注
「网关未接通」，不冒充用户可用。

隔离：临时数据目录+随机端口+安全种子数据，不碰生产数据/凭证，
不填真实 Key。事后删临时目录（--keep 保留）。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/candidate_security_e2e.py [--evidence out.json] [--keep]
退出码：0=全部通过；1=有失败。
"""
from __future__ import annotations

import argparse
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
                # 高载下网关可能被 OOM 杀后由 supervisor 拉起或短暂断连；
                # 有限重试，仍失败如实抛（不假绿）。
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


def assess(cli, item, kind, payload, space_id=None):
    body = {"kind": kind, "payload": payload}
    if space_id:
        body["space_id"] = space_id
    st, resp = cli.req("POST", "/v1/security/assess", body)
    return st, dig(resp, "result"), resp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--boot-timeout", type=float, default=600)
    args = ap.parse_args()
    root = Path(tempfile.mkdtemp(prefix="jarvis-sec-e2e-"))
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
            st, body = cli.req("GET", "/v1/health", timeout=5)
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
                           {"name": f"安全E2E公司{tag}-{secrets.token_hex(3)}"})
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

    secret = "e2e-fake-" + secrets.token_hex(6)

    # --- 权限负例：无令牌不得看安全簇 ---
    st, _ = cli.req("GET", "/v1/security/overview", token=None)
    check("权限门", "unauth_overview_rejected", st in (401, 403),
          f"status={st}")
    st, _ = cli.req("POST", "/v1/security/assess",
                    {"kind": "sso", "payload": {}}, token=None)
    check("权限门", "unauth_assess_rejected", st in (401, 403),
          f"status={st}")

    # --- 安全5 ---
    st, ov = cli.req("GET", f"/v1/security/overview?space_id={sid_a}")
    ok = check("总览", "overview_real", st == 200
               and isinstance(dig(ov, "vault"), dict)
               and isinstance(dig(ov, "permission_audit"), dict)
               and isinstance(dig(ov, "dr_readiness"), dict),
               f"status={st} vault={str(dig(ov,'vault'))[:160]}")
    not_exposed = dig(ov, "not_exposed") or []
    check("总览", "not_exposed_honest", set(not_exposed) == {
        "hardware_key_registry", "session_registry", "privacy_budget_dp",
        "tiered_rate_limiter", "hmac_verify_needs_vault_key",
        "audit_chain_append"}, f"not_exposed={not_exposed}")
    st, _ = cli.req("GET", "/v1/security/overview?space_id=nope-e2e")
    check("总览", "fake_space_404", st == 404, f"status={st}")

    st, vp = cli.req("GET", f"/v1/security/vault-posture?space_id={sid_a}")
    ok = check("密码保险库", "vault_posture_real_store", st == 200
               and dig(vp, "values_read") is False
               and isinstance(dig(vp, "summary"), dict),
               f"status={st} summary={dig(vp,'summary')}")
    verdict("密码保险库", "E2E通过" if ok else "缺陷")

    st, ph = cli.req("POST", "/v1/security/phishing/check", {
        "url": f"https://user:{secret}@paypa1.example.net/login"
               f"?password={secret}",
        "text": "紧急：您的账户将被冻结，请立即输入密码验证",
        "known_domains": ["paypal.com"]})
    ok = check("钓鱼识别", "phishing_block_no_echo", st == 200
               and dig(ph, "url", "verdict") == "block"
               and secret not in json.dumps(ph),
               f"status={st} url={dig(ph,'url')} text={dig(ph,'text')}")
    st, ph2 = cli.req("POST", "/v1/security/phishing/check",
                      {"url": "https://example.com/about"})
    ok2 = check("钓鱼识别", "phishing_benign_not_block", st == 200
                and dig(ph2, "url", "verdict") != "block",
                f"verdict={dig(ph2,'url','verdict')}")
    verdict("钓鱼识别", "E2E通过" if ok and ok2 else "缺陷")

    st, pa = cli.req("GET", f"/v1/security/permission-audit?space_id={sid_a}")
    ok = check("权限审计", "permission_audit_real", st == 200
               and dig(pa, "read_only") is True
               and isinstance(dig(pa, "summary"), dict),
               f"status={st} summary={dig(pa,'summary')}")
    st, _ = cli.req("GET", "/v1/security/permission-audit?space_id=nope-e2e")
    ok2 = check("权限审计", "fake_space_404", st == 404, f"status={st}")
    verdict("权限审计/最小权限审计", "E2E通过" if ok and ok2 else "缺陷")

    phone = "13800138000"
    st, rd = cli.req("POST", "/v1/security/redaction/pii",
                     {"text": f"联系电话 {phone}，邮箱 a@b.example.com"})
    ok = check("数据脱敏", "pii_redacted_no_echo", st == 200
               and phone not in json.dumps(rd) and bool(dig(rd, "counts")),
               f"status={st} counts={dig(rd,'counts')}")
    verdict("数据脱敏", "E2E通过" if ok else "缺陷")

    st, dr = cli.req("GET", "/v1/security/dr-readiness")
    ok = check("异地灾备", "dr_readiness_honest", st == 200
               and dig(dr, "offsite", "uploaded") is False,
               f"status={st} dr={str(dr)[:240]}")
    verdict("异地灾备", "E2E通过" if ok else "缺陷")

    # --- 安全20 网关判定面 ---
    def kind_check(item, kind, payload, key, want, space_id=None):
        st, res, _ = assess(cli, item, kind, payload, space_id)
        ok = check(item, kind, st == 200 and isinstance(res, dict)
                   and res.get(key) == want,
                   f"status={st} result={str(res)[:200]}")
        verdict(item, "E2E通过" if ok else "缺陷")
        return ok

    kind_check("生物识别", "biometric",
               {"authenticator": "os_platform", "user_verification": True},
               "allowed", True)
    st, res, _ = assess(cli, "生物识别", "biometric",
                        {"authenticator": "os_platform",
                         "user_verification": True,
                         "template": "fake-biometric-template"})
    check("生物识别", "template_rejected",
          st == 422 or (isinstance(res, dict)
                        and res.get("allowed") is False),
          f"status={st} result={str(res)[:160]}")

    kind_check("零信任", "zero_trust",
               {"authenticated": True, "space_id": sid_a,
                "request_space_id": sid_b, "token_age_seconds": 10,
                "permission_checked": True}, "allowed", False)

    now = int(time.time())
    ev_fail_b = [{"kind": "login", "space_id": sid_b, "ts": now + i,
                  "success": False, "device_id": "d1"} for i in range(6)]
    st, res, _ = assess(cli, "异常登录告警", "anomaly_login",
                        {"events": ev_fail_b}, space_id=sid_a)
    ok = check("异常登录告警", "cross_space_filtered",
               st == 200 and res == [], f"status={st} result={res}")
    ev_fail_a = [dict(e, space_id=sid_a) for e in ev_fail_b]
    st, res, _ = assess(cli, "异常登录告警", "anomaly_login",
                        {"events": ev_fail_a}, space_id=sid_a)
    ok2 = check("异常登录告警", "burst_alerts_in_space",
                st == 200 and isinstance(res, list) and len(res) > 0,
                f"status={st} alerts={str(res)[:200]}")
    st, _, _ = assess(cli, "异常登录告警", "anomaly_login",
                      {"events": []})
    ok3 = check("异常登录告警", "missing_space_422", st == 422,
                f"status={st}")
    verdict("异常登录告警",
            "E2E通过" if ok and ok2 and ok3 else "缺陷")

    st, res, _ = assess(cli, "行为风控", "behavior_risk",
                        {"events": ev_fail_a}, space_id=sid_a)
    ok = check("行为风控", "behavior_risk_real", st == 200
               and isinstance(res, (dict, list)),
               f"status={st} result={str(res)[:240]}")
    verdict("行为风控", "E2E通过" if ok else "缺陷")

    st, res, resp = assess(cli, "密钥轮换", "key_rotation",
                           {"keys": [{"key_id": "k1", "space_id": sid_a,
                                      "value": secret}]}, space_id=sid_a)
    ok = check("密钥轮换", "plaintext_rejected_no_echo",
               st == 422 and secret not in json.dumps(resp),
               f"status={st}")
    st, res, _ = assess(cli, "密钥轮换", "key_rotation",
                        {"keys": [{"key_id": "k1", "space_id": sid_a,
                                   "created_at": now - 86400 * 400,
                                   "algorithm": "aes-256"}]},
                        space_id=sid_a)
    ok2 = check("密钥轮换", "rotation_plan_real", st == 200
                and isinstance(res, dict),
                f"status={st} result={str(res)[:240]}")
    verdict("密钥轮换", "E2E通过" if ok and ok2 else "缺陷")

    kind_check("SSO", "sso", {}, "enabled", False)
    kind_check("MFA", "mfa", {"sms_enabled": True}, "ready", False)
    kind_check("会话管理", "session_policy", {}, "ready", False)
    verdict("会话管理", "E2E通过(判定面);注册表网关未接通")

    st, res, _ = assess(cli, "入侵检测", "intrusion",
                        {"events": ev_fail_a}, space_id=sid_a)
    ok = check("入侵检测", "intrusion_real", st == 200
               and isinstance(res, (dict, list)),
               f"status={st} result={str(res)[:240]}")
    verdict("入侵检测", "E2E通过" if ok else "缺陷")

    kind_check("漏洞扫描", "vuln_report",
               {"source": "osv", "report": {"results": []}}, "gate", "pass")
    st, res, _ = assess(cli, "漏洞扫描", "vuln_report",
                        {"source": "osv", "report": {"results": [
                            {"packages": [{"package": {"name": "x"},
                                           "vulnerabilities": [
                                               {"id": "CVE-FAKE",
                                                "severity": "critical"}]}]}]}})
    check("漏洞扫描", "critical_report_handled", st in (200, 422),
          f"status={st} result={str(res)[:200]}")

    kind_check("依赖供应链检查", "lockfile",
               {"text": "requests>=2\n"}, "ok", False)
    st, res, _ = assess(cli, "依赖供应链检查", "sbom",
                        {"sbom": {"bomFormat": "CycloneDX",
                                  "components": [{"name": "x",
                                                  "licenses": [
                                                      {"license": {
                                                          "id": "MIT"}}]}]}})
    ok = check("依赖供应链检查", "sbom_check_real", st == 200
               and isinstance(res, dict),
               f"status={st} result={str(res)[:200]}")
    if ok:
        verdict("依赖供应链检查", "E2E通过")

    digest = hashlib.sha256(b"hello").hexdigest()
    st, res, _ = assess(cli, "签名验证", "verify_digest",
                        {"data": "hello", "expected_sha256": digest})
    ok = check("签名验证", "digest_ok", st == 200 and res == {"ok": True},
               f"status={st} result={res}")
    st, res, _ = assess(cli, "签名验证", "verify_digest",
                        {"data": "tampered", "expected_sha256": digest})
    ok2 = check("签名验证", "digest_tamper_rejected",
                st == 200 and res == {"ok": False},
                f"status={st} result={res}")
    verdict("签名验证",
            "E2E通过(摘要面);HMAC网关未接通" if ok and ok2 else "缺陷")

    kind_check("安全沙箱", "sandbox",
               {"manifest": {"network": "deny", "timeout_seconds": 60,
                             "memory_mb": 256},
                "request": {"network": True}}, "allowed", False)

    kind_check("防篡改审计日志", "audit_chain_verify",
               {"chain": []}, "ok", True)
    verdict("防篡改审计日志", "E2E通过(校验面);追加网关未接通")

    kind_check("反爬", "fetch_decision",
               {"url": "https://example.com/login", "robots_text": ""},
               "allowed", False)
    st, res, _ = assess(cli, "反爬", "public_headers", {})
    ok = check("反爬", "public_headers", st == 200
               and isinstance(res, dict)
               and res.get("X-Robots-Tag") == "noindex, nofollow",
               f"status={st} result={str(res)[:160]}")
    st, res, _ = assess(cli, "反爬", "robots",
                        {"text": "User-agent: *\nDisallow: /private\n"})
    ok2 = check("反爬", "robots_parse", st == 200
                and isinstance(res, dict),
                f"status={st} result={str(res)[:200]}")
    if ok and ok2:
        verdict("反爬", "E2E通过")

    st, _, _ = assess(cli, "白名单门", "nope-kind", {})
    check("白名单门", "unknown_kind_422", st == 422, f"status={st}")

    # --- 状态型台账：网关未接通诚实 + 库级真调用 ---
    sys.path.insert(0, str(REPO))
    try:
        from src.security.identity20 import HardwareKeyRegistry
        reg = HardwareKeyRegistry()
        reg.register(space_id=sid_a, credential_id="hk1",
                     public_key_fingerprint="a" * 64, label="e2e")
        listed = reg.list(space_id=sid_a)
        other = reg.list(space_id=sid_b)
        ok = check("硬件密钥", "registry_lib_real_space_isolated",
                   len(listed) == 1 and len(other) == 0,
                   f"a={len(listed)} b={len(other)}")
        try:
            reg.register(space_id=sid_a, credential_id="hk2",
                         public_key_fingerprint="-----BEGIN " + "PRIVATE KEY-----"
                         + "b" * 64, label="e2e")
            ok2 = check("硬件密钥", "private_key_rejected", False,
                        "未拒绝私钥材料")
        except Exception as exc:
            ok2 = check("硬件密钥", "private_key_rejected", True,
                        type(exc).__name__)
        verdict("硬件密钥",
                "库级通过;网关未接通" if ok and ok2 else "缺陷")
    except Exception as exc:
        check("硬件密钥", "registry_lib_real", False, repr(exc))
        verdict("硬件密钥", "缺陷")

    try:
        from src.security.data_protection20 import PrivacyBudget
        budget = PrivacyBudget(total_epsilon=1.0)
        r1 = budget.spend(space_id=sid_a, epsilon=0.5)
        r2 = budget.spend(space_id=sid_a, epsilon=0.6)
        ok = check("隐私计算", "privacy_budget_lib_real",
                   r1 is True and r2 is False
                   and budget.remaining(space_id=sid_b) == 1.0,
                   f"spend1={r1} overspend={r2}")
        verdict("隐私计算", "库级通过;网关未接通" if ok else "缺陷")
    except Exception as exc:
        check("隐私计算", "privacy_budget_lib_real", False, repr(exc))
        verdict("隐私计算", "缺陷")

    try:
        from src.security.platform20 import TieredRateLimiter
        limiter = TieredRateLimiter(
            {"standard": {"limit": 2, "window": 60}})
        r1 = limiter.check(space_id=sid_a, bot_id="bot1",
                           tier="standard", tool="t1")
        limiter.check(space_id=sid_a, bot_id="bot1",
                      tier="standard", tool="t1")
        r3 = limiter.check(space_id=sid_a, bot_id="bot1",
                           tier="standard", tool="t1")
        r_other = limiter.check(space_id=sid_b, bot_id="bot1",
                                tier="standard", tool="t1")
        ok = check("限流", "tiered_limiter_lib_real",
                   isinstance(r1, dict) and r1.get("allowed") is True
                   and isinstance(r3, dict)
                   and r3.get("allowed") is False
                   and isinstance(r_other, dict)
                   and r_other.get("allowed") is True,
                   f"first={str(r1)[:120]} third={str(r3)[:120]}")
        verdict("限流", "库级通过;网关未接通" if ok else "缺陷")
    except Exception as exc:
        check("限流", "tiered_limiter_lib_real", False, repr(exc))
        verdict("限流", "缺陷")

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
