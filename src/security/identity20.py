"""安全20身份面薄切片（2026-12-23）：生物识别/硬件密钥/零信任/行为风控/
SSO/MFA/异常登录/会话管理。

口径（140cov-C S1-S4/S8/S9/S17/S18）：Jarvis单主人本地、无登录墙定版；
生物识别只借OS平台认证器、永不采集存储模板；硬件密钥只存公钥指纹；
SSO默认关、自建IdP拒绝、触发时只做OIDC客户端；MFA以存量totp_core为
权威、本层只做姿态判定；会话服务端可撤销、Space隔离；一切fail-closed，
绝不存明文凭据。零新依赖。
"""
from __future__ import annotations

import hashlib
import secrets
import time
from typing import Any, Optional


# ---------------------------------------------------------------- 生物识别
def biometric_unlock_policy(request: Any) -> dict[str, Any]:
    """S1：只许OS平台认证器做敏感动作二次确认，模板永不入Jarvis。"""
    reasons: list[str] = []
    if not isinstance(request, dict):
        return {"allowed": False, "template_stored": False,
                "reasons": ["bad_request"]}
    if any(k in request for k in ("template", "face_data", "fingerprint_data",
                                  "biometric_data")):
        reasons.append("template_storage_forbidden")
    if request.get("authenticator") != "os_platform":
        reasons.append("only_os_platform_authenticator")
    if request.get("user_verification") is not True:
        reasons.append("user_verification_required")
    return {"allowed": not reasons, "template_stored": False,
            "reasons": reasons}


# ---------------------------------------------------------------- 硬件密钥
class HardwareKeyRegistry:
    """S2：WebAuthn凭证台账，只存公钥指纹，Space隔离，私钥材料拒绝。"""

    def __init__(self) -> None:
        self._keys: dict[tuple[str, str], dict[str, Any]] = {}

    def register(self, space_id: str, credential_id: str,
                 public_key_fingerprint: str, label: str) -> dict[str, Any]:
        if not space_id or not credential_id:
            raise ValueError("space_id and credential_id required")
        fp = str(public_key_fingerprint or "")
        if "PRIVATE KEY" in fp or len(fp) < 32:
            raise ValueError("only public key fingerprint accepted")
        rec = {"space_id": space_id, "credential_id": credential_id,
               "public_key_fingerprint": fp, "label": str(label or ""),
               "revoked": False}
        self._keys[(space_id, credential_id)] = rec
        return dict(rec)

    def list(self, space_id: str) -> list[dict[str, Any]]:
        return [dict(v) for (sp, _), v in self._keys.items()
                if sp == space_id and not v["revoked"]]

    def revoke(self, space_id: str, credential_id: str) -> bool:
        rec = self._keys.get((space_id, credential_id))
        if rec is None or rec["revoked"]:
            return False
        rec["revoked"] = True
        return True

    def snapshot(self) -> list[dict[str, Any]]:
        """可落盘快照（只含公钥指纹台账，无私钥材料）。"""
        return [dict(v) for v in self._keys.values()]

    @classmethod
    def restore(cls, rows: Any) -> "HardwareKeyRegistry":
        reg = cls()
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                sp, cid = row.get("space_id"), row.get("credential_id")
                fp = str(row.get("public_key_fingerprint") or "")
                if not sp or not cid or "PRIVATE KEY" in fp \
                        or len(fp) < 32:
                    continue
                reg._keys[(str(sp), str(cid))] = {
                    "space_id": str(sp), "credential_id": str(cid),
                    "public_key_fingerprint": fp,
                    "label": str(row.get("label") or ""),
                    "revoked": row.get("revoked") is True}
        return reg


# ---------------------------------------------------------------- 零信任
def zero_trust_check(ctx: Any, *, max_token_age_seconds: int = 900) -> dict[str, Any]:
    """S3：默认拒绝、逐请求校验、令牌短时、Space须一致。"""
    reasons: list[str] = []
    if not isinstance(ctx, dict):
        return {"allowed": False, "reasons": ["bad_request"]}
    if ctx.get("authenticated") is not True:
        reasons.append("not_authenticated")
    if not ctx.get("space_id") or ctx.get("space_id") != ctx.get("request_space_id"):
        reasons.append("space_mismatch")
    age = ctx.get("token_age_seconds")
    if not isinstance(age, (int, float)) or isinstance(age, bool) \
            or age < 0 or age > max_token_age_seconds:
        reasons.append("token_stale_or_missing")
    if ctx.get("permission_checked") is not True:
        reasons.append("permission_not_checked")
    return {"allowed": not reasons, "reasons": reasons}


# ---------------------------------------------------------------- 行为风控/异常登录
def _login_events(events: Any, space_id: str) -> list[dict[str, Any]]:
    if not isinstance(events, list) or not space_id:
        return []
    return [e for e in events if isinstance(e, dict)
            and e.get("kind") == "login" and e.get("space_id") == space_id
            and isinstance(e.get("ts"), (int, float))]


def anomaly_login_alerts(events: Any, *, space_id: str) -> list[dict[str, Any]]:
    """S17：可解释规则告警，只产payload不外发（通知走现有通道权威）。"""
    evs = sorted(_login_events(events, space_id), key=lambda e: e["ts"])
    alerts: list[dict[str, Any]] = []
    failures = [e for e in evs if e.get("success") is False]
    for i, e in enumerate(failures):
        window = [f for f in failures if e["ts"] - 600 <= f["ts"] <= e["ts"]]
        if len(window) >= 5:
            alerts.append({"kind": "failure_burst", "space_id": space_id,
                           "ts": e["ts"], "count": len(window),
                           "external_send": False})
            break
    seen_devices: set[str] = set()
    prev_country: Optional[str] = None
    prev_ts: Optional[float] = None
    for e in evs:
        dev = e.get("device_id")
        if e.get("success") is not True:
            if dev:
                seen_devices.add(str(dev))
            continue
        if dev and seen_devices and dev not in seen_devices:
            alerts.append({"kind": "new_device", "space_id": space_id,
                           "ts": e["ts"], "external_send": False})
        if dev:
            seen_devices.add(str(dev))
        country = e.get("country")
        if country and prev_country and country != prev_country \
                and prev_ts is not None and e["ts"] - prev_ts < 7200:
            alerts.append({"kind": "impossible_travel", "space_id": space_id,
                           "ts": e["ts"], "external_send": False})
        if country:
            prev_country, prev_ts = str(country), e["ts"]
    return alerts


def behavior_risk(events: Any, *, space_id: str) -> dict[str, Any]:
    """S4：规则层风险分级（拒绝黑盒ML/设备指纹），信号可解释。"""
    if not space_id or not isinstance(events, list):
        return {"level": "critical", "signals": ["bad_input"],
                "external_send": False}
    alerts = anomaly_login_alerts(events, space_id=space_id)
    signals = sorted({a["kind"] for a in alerts})
    if "failure_burst" in signals and len(signals) >= 2:
        level = "critical"
    elif signals:
        level = "high"
    else:
        level = "low"
    return {"level": level, "signals": signals, "external_send": False,
            "action": "require_approval" if level != "low" else "allow"}


# ---------------------------------------------------------------- SSO
def sso_gate(config: Any) -> dict[str, Any]:
    """S8：与无登录墙定版冲突默认关；触发须Hughes批准且只做OIDC客户端。"""
    if not isinstance(config, dict) or not config:
        return {"enabled": False, "reason": "disabled_by_default"}
    if config.get("mode") == "self_hosted_idp":
        return {"enabled": False, "reason": "self_hosted_idp_rejected"}
    if config.get("mode") != "oidc_client":
        return {"enabled": False, "reason": "only_oidc_client"}
    if config.get("hughes_approved") is not True:
        return {"enabled": False, "reason": "hughes_approval_required"}
    issuer = str(config.get("issuer") or "")
    if not issuer.startswith("https://") or not config.get("client_id"):
        return {"enabled": False, "reason": "https_issuer_and_client_required"}
    return {"enabled": True, "identity_authority": "external_idp",
            "issuer": issuer}


# ---------------------------------------------------------------- MFA
def assess_mfa_posture(config: Any) -> dict[str, Any]:
    """S9：TOTP权威为存量totp_core；恢复码只存哈希；短信OTP拒绝。"""
    reasons: list[str] = []
    if not isinstance(config, dict):
        return {"ready": False, "reasons": ["bad_config"]}
    if config.get("sms_enabled"):
        reasons.append("sms_otp_rejected")
    if config.get("totp_enabled") is not True and \
            config.get("webauthn_enabled") is not True:
        reasons.append("totp_or_webauthn_required")
    if "recovery_codes" in config:
        reasons.append("recovery_codes_must_be_hashed")
    hashes = config.get("recovery_code_hashes")
    if not isinstance(hashes, list) or not hashes or not all(
            isinstance(h, str) and len(h) == 64
            and all(c in "0123456789abcdef" for c in h.lower())
            for h in hashes):
        reasons.append("recovery_code_hashes_required")
    if config.get("rate_limited") is not True:
        reasons.append("rate_limit_required")
    return {"ready": not reasons, "reasons": reasons}


# ---------------------------------------------------------------- 会话管理
def assess_session_policy(policy: Any) -> dict[str, Any]:
    """S18：服务端会话、闲置+绝对双超时、特权变更轮换、停用即撤销。"""
    reasons: list[str] = []
    if not isinstance(policy, dict):
        return {"ready": False, "reasons": ["bad_policy"]}
    idle = policy.get("idle_timeout_seconds")
    if not isinstance(idle, (int, float)) or not 60 <= idle <= 3600:
        reasons.append("idle_timeout_out_of_range")
    absolute = policy.get("absolute_timeout_seconds")
    if not isinstance(absolute, (int, float)) or not 3600 <= absolute <= 86400:
        reasons.append("absolute_timeout_out_of_range")
    if policy.get("rotate_on_privilege_change") is not True:
        reasons.append("rotation_required")
    if policy.get("revoke_on_disable") is not True:
        reasons.append("revoke_on_disable_required")
    if policy.get("cookie_httponly") is not True:
        reasons.append("httponly_required")
    if policy.get("cookie_samesite") not in ("Lax", "Strict"):
        reasons.append("samesite_required")
    return {"ready": not reasons, "reasons": reasons}


class SessionRegistry:
    """服务端会话台账：只存会话ID哈希，Space隔离，可即时撤销。"""

    def __init__(self, *, idle_timeout_seconds: int = 1800,
                 absolute_timeout_seconds: int = 43200) -> None:
        self._idle = idle_timeout_seconds
        self._absolute = absolute_timeout_seconds
        self._sessions: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _hash(session_id: str) -> str:
        return hashlib.sha256(session_id.encode()).hexdigest()

    def create(self, space_id: str, subject: str,
               now: Optional[float] = None) -> str:
        if not space_id or not subject:
            raise ValueError("space_id and subject required")
        ts = time.time() if now is None else now
        sid = secrets.token_urlsafe(32)
        self._sessions[self._hash(sid)] = {
            "space_id": space_id, "subject": subject,
            "created_at": ts, "last_seen_at": ts, "revoked": False}
        return sid

    def validate(self, space_id: str, session_id: str,
                 now: Optional[float] = None) -> bool:
        ts = time.time() if now is None else now
        rec = self._sessions.get(self._hash(str(session_id or "")))
        if rec is None or rec["revoked"] or rec["space_id"] != space_id:
            return False
        if ts - rec["last_seen_at"] > self._idle:
            return False
        if ts - rec["created_at"] > self._absolute:
            return False
        rec["last_seen_at"] = ts
        return True

    def revoke_all(self, space_id: str, subject: str) -> int:
        n = 0
        for rec in self._sessions.values():
            if rec["space_id"] == space_id and rec["subject"] == subject \
                    and not rec["revoked"]:
                rec["revoked"] = True
                n += 1
        return n

    def summary(self, space_id: str) -> list[dict[str, Any]]:
        """本 Space 会话元数据（绝不回会话 ID 或其哈希）。"""
        return [{"subject": r["subject"],
                 "created_at": r["created_at"],
                 "last_seen_at": r["last_seen_at"],
                 "revoked": r["revoked"]}
                for r in self._sessions.values()
                if r["space_id"] == space_id]

    def snapshot(self) -> dict[str, Any]:
        """可落盘快照：键为会话 ID 的 sha256 哈希，无明文会话 ID。"""
        return {"idle_timeout_seconds": self._idle,
                "absolute_timeout_seconds": self._absolute,
                "sessions": {h: dict(r)
                             for h, r in self._sessions.items()}}

    @classmethod
    def restore(cls, snap: Any) -> "SessionRegistry":
        if not isinstance(snap, dict):
            return cls()
        idle = snap.get("idle_timeout_seconds")
        absolute = snap.get("absolute_timeout_seconds")
        reg = cls(
            idle_timeout_seconds=idle if isinstance(idle, int)
            and 60 <= idle <= 3600 else 1800,
            absolute_timeout_seconds=absolute if isinstance(absolute, int)
            and 3600 <= absolute <= 86400 else 43200)
        rows = snap.get("sessions")
        if isinstance(rows, dict):
            for h, r in rows.items():
                if not isinstance(r, dict) or not r.get("space_id") \
                        or not r.get("subject"):
                    continue
                if not isinstance(r.get("created_at"), (int, float)) \
                        or not isinstance(r.get("last_seen_at"),
                                          (int, float)):
                    continue
                reg._sessions[str(h)] = {
                    "space_id": str(r["space_id"]),
                    "subject": str(r["subject"]),
                    "created_at": float(r["created_at"]),
                    "last_seen_at": float(r["last_seen_at"]),
                    "revoked": r.get("revoked") is True}
        return reg
