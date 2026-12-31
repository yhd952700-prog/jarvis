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
import math
import secrets
import time
from typing import Any, Optional

from src.common.identity_value import (
    fingerprint_or_none,
    identity_epoch_or_none,
    identity_rows_or_empty,
    identity_text_or_empty,
    identity_timeout_or_default,
    issuer_or_none,
    plain_identity_mapping,
)

_MAX_KEYS = 10000
_MAX_SESSIONS = 10000
_MAX_EVENTS = 10000


def _text(value: Any) -> str:
    return identity_text_or_empty(value)


# ---------------------------------------------------------------- 生物识别
def biometric_unlock_policy(request: Any) -> dict[str, Any]:
    """S1：只许OS平台认证器做敏感动作二次确认，模板永不入Jarvis。"""
    reasons: list[str] = []
    request = plain_identity_mapping(request)
    if request is None:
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
        space_id, credential_id = _text(space_id), _text(credential_id)
        fp = fingerprint_or_none(public_key_fingerprint)
        if label is not None and type(label) is not str:
            raise ValueError("label must be text")
        label = _text(label)
        if not space_id or not credential_id or fp is None:
            raise ValueError("space_id and credential_id required")
        if (space_id, credential_id) in self._keys:
            # Re-registering used to silently resurrect a revoked
            # key / overwrite the live one (identity-check-d).
            raise ValueError("credential already registered")
        if len(self._keys) >= _MAX_KEYS:
            raise ValueError("hardware key registry full")
        rec = {"space_id": space_id, "credential_id": credential_id,
               "public_key_fingerprint": fp, "label": label,
               "revoked": False}
        self._keys[(space_id, credential_id)] = rec
        return dict(rec)

    def list(self, space_id: str) -> list[dict[str, Any]]:
        space_id = _text(space_id)
        if not space_id:
            return []
        return [dict(v) for (sp, _), v in list(self._keys.items())
                if sp == space_id and v.get("revoked") is not True]

    def revoke(self, space_id: str, credential_id: str) -> bool:
        rec = self._keys.get((_text(space_id), _text(credential_id)))
        if rec is None or rec.get("revoked") is True:
            return False
        rec["revoked"] = True
        return True

    def snapshot(self) -> list[dict[str, Any]]:
        """可落盘快照（只含公钥指纹台账，无私钥材料）。"""
        return [dict(v) for v in self._keys.values()]

    @classmethod
    def restore(cls, rows: Any) -> "HardwareKeyRegistry":
        reg = cls()
        for raw in identity_rows_or_empty(rows)[:_MAX_KEYS]:
            row = plain_identity_mapping(raw)
            if row is None:
                continue
            sp, cid = _text(row.get("space_id")), _text(
                row.get("credential_id"))
            fp = fingerprint_or_none(row.get("public_key_fingerprint"))
            if not sp or not cid or fp is None:
                continue
            if (sp, cid) in reg._keys:
                continue
            reg._keys[(sp, cid)] = {
                "space_id": sp, "credential_id": cid,
                "public_key_fingerprint": fp,
                "label": _text(row.get("label")),
                "revoked": row.get("revoked") is True}
        return reg


# ---------------------------------------------------------------- 零信任
def zero_trust_check(ctx: Any, *, max_token_age_seconds: int = 900) -> dict[str, Any]:
    """S3：默认拒绝、逐请求校验、令牌短时、Space须一致。"""
    reasons: list[str] = []
    ctx = plain_identity_mapping(ctx)
    if ctx is None:
        return {"allowed": False, "reasons": ["bad_request"]}
    if ctx.get("authenticated") is not True:
        reasons.append("not_authenticated")
    space_id = _text(ctx.get("space_id"))
    if not space_id or space_id != _text(ctx.get("request_space_id")):
        reasons.append("space_mismatch")
    age = ctx.get("token_age_seconds")
    limit = max_token_age_seconds
    if type(limit) not in (int, float) \
            or not math.isfinite(float(limit)) \
            or not 1 <= limit <= 86400:
        reasons.append("token_stale_or_missing")
        limit = 0
    if type(age) not in (int, float) or not math.isfinite(float(age)) \
            or age < 0 or age > limit:
        reasons.append("token_stale_or_missing")
    if ctx.get("permission_checked") is not True:
        reasons.append("permission_not_checked")
    return {"allowed": not reasons, "reasons": reasons}


# ---------------------------------------------------------------- 行为风控/异常登录
def _login_events(events: Any, space_id: str) -> list[dict[str, Any]]:
    space_id = _text(space_id)
    if not space_id:
        return []
    out = []
    for raw in identity_rows_or_empty(events)[:_MAX_EVENTS]:
        e = plain_identity_mapping(raw)
        if e is None or e.get("kind") != "login":
            continue
        if _text(e.get("space_id")) != space_id:
            continue
        ts = identity_epoch_or_none(e.get("ts"))
        if ts is None:
            continue
        out.append({**e, "ts": ts, "space_id": space_id,
                    "device_id": _text(e.get("device_id")),
                    "country": _text(e.get("country"))})
    return out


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
                seen_devices.add(dev)
            continue
        if dev and seen_devices and dev not in seen_devices:
            alerts.append({"kind": "new_device", "space_id": space_id,
                           "ts": e["ts"], "external_send": False})
        if dev:
            seen_devices.add(dev)
        country = e.get("country")
        if country and prev_country and country != prev_country \
                and prev_ts is not None and e["ts"] - prev_ts < 7200:
            alerts.append({"kind": "impossible_travel", "space_id": space_id,
                           "ts": e["ts"], "external_send": False})
        if country:
            prev_country, prev_ts = country, e["ts"]
    return alerts


def behavior_risk(events: Any, *, space_id: str) -> dict[str, Any]:
    """S4：规则层风险分级（拒绝黑盒ML/设备指纹），信号可解释。"""
    if not _text(space_id) or type(events) not in (list, tuple):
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
    config = plain_identity_mapping(config)
    if not config:
        return {"enabled": False, "reason": "disabled_by_default"}
    if config.get("mode") == "self_hosted_idp":
        return {"enabled": False, "reason": "self_hosted_idp_rejected"}
    if config.get("mode") != "oidc_client":
        return {"enabled": False, "reason": "only_oidc_client"}
    if config.get("hughes_approved") is not True:
        return {"enabled": False, "reason": "hughes_approval_required"}
    issuer = issuer_or_none(config.get("issuer"))
    if issuer is None or not _text(config.get("client_id")):
        return {"enabled": False, "reason": "https_issuer_and_client_required"}
    return {"enabled": True, "identity_authority": "external_idp",
            "issuer": issuer}


# ---------------------------------------------------------------- MFA
def assess_mfa_posture(config: Any) -> dict[str, Any]:
    """S9：TOTP权威为存量totp_core；恢复码只存哈希；短信OTP拒绝。"""
    reasons: list[str] = []
    config = plain_identity_mapping(config)
    if config is None:
        return {"ready": False, "reasons": ["bad_config"]}
    # Shadow/camel spellings are the same key (mfa-check
    # 20261228): only the exact spelling was checked, so a
    # fullwidth sms_enabled / recovery_codes rode past the
    # rejection while exact-True gates failed closed.
    from src.common.catalog_value import shadow_known_key

    def _shadow_present(name: str) -> bool:
        return any(shadow_known_key(key, (name,))
                   for key in list(config)[:10000])

    if config.get("sms_enabled") is True \
            or _shadow_present("sms_enabled"):
        reasons.append("sms_otp_rejected")
    if config.get("totp_enabled") is not True and \
            config.get("webauthn_enabled") is not True:
        reasons.append("totp_or_webauthn_required")
    if "recovery_codes" in config \
            or _shadow_present("recovery_codes"):
        reasons.append("recovery_codes_must_be_hashed")
    hashes = identity_rows_or_empty(config.get("recovery_code_hashes"))
    # Duplicate hashes are one recovery code, not many, and
    # the all-zero placeholder is not a recovery hash.
    lowered = [h.lower() for h in hashes if type(h) is str]
    if not hashes or len(hashes) > 64 or not all(
            type(h) is str and len(h) == 64
            and all(c in "0123456789abcdef" for c in h.lower())
            for h in hashes) \
            or len(set(lowered)) != len(hashes) \
            or "0" * 64 in lowered:
        reasons.append("recovery_code_hashes_required")
    if config.get("rate_limited") is not True:
        reasons.append("rate_limit_required")
    return {"ready": not reasons, "reasons": reasons}


# ---------------------------------------------------------------- 会话管理
def assess_session_policy(policy: Any) -> dict[str, Any]:
    """S18：服务端会话、闲置+绝对双超时、特权变更轮换、停用即撤销。"""
    reasons: list[str] = []
    policy = plain_identity_mapping(policy)
    if policy is None:
        return {"ready": False, "reasons": ["bad_policy"]}
    idle = policy.get("idle_timeout_seconds")
    if type(idle) not in (int, float) or not math.isfinite(float(idle)) \
            or not 60 <= idle <= 3600:
        reasons.append("idle_timeout_out_of_range")
    absolute = policy.get("absolute_timeout_seconds")
    if type(absolute) not in (int, float) \
            or not math.isfinite(float(absolute)) \
            or not 3600 <= absolute <= 86400:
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
        self._idle = identity_timeout_or_default(
            idle_timeout_seconds, 1800.0, 60.0, 3600.0)
        self._absolute = identity_timeout_or_default(
            absolute_timeout_seconds, 43200.0, 3600.0, 86400.0)
        self._sessions: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _hash(session_id: str) -> str:
        return hashlib.sha256(
            identity_text_or_empty(session_id).encode()).hexdigest()

    def create(self, space_id: str, subject: str,
               now: Optional[float] = None) -> str:
        space_id, subject = _text(space_id), _text(subject)
        if not space_id or not subject:
            raise ValueError("space_id and subject required")
        ts = identity_epoch_or_none(time.time() if now is None else now)
        if ts is None:
            raise ValueError("invalid session clock")
        if len(self._sessions) >= _MAX_SESSIONS:
            raise ValueError("session registry full")
        sid = secrets.token_urlsafe(32)
        self._sessions[self._hash(sid)] = {
            "space_id": space_id, "subject": subject,
            "created_at": ts, "last_seen_at": ts, "revoked": False}
        return sid

    def validate(self, space_id: str, session_id: str,
                 now: Optional[float] = None) -> bool:
        ts = identity_epoch_or_none(time.time() if now is None else now)
        if ts is None or not _text(session_id):
            return False
        rec = self._sessions.get(self._hash(session_id))
        if rec is None or rec.get("revoked") is True \
                or rec.get("space_id") != _text(space_id):
            return False
        created = identity_epoch_or_none(rec.get("created_at"))
        seen = identity_epoch_or_none(rec.get("last_seen_at"))
        if created is None or seen is None or ts < created or ts < seen:
            return False
        if ts - seen > self._idle or ts - created > self._absolute:
            return False
        rec["last_seen_at"] = ts
        return True

    def revoke_all(self, space_id: str, subject: str) -> int:
        space_id, subject = _text(space_id), _text(subject)
        if not space_id or not subject:
            return 0
        n = 0
        for rec in list(self._sessions.values()):
            if rec.get("space_id") == space_id \
                    and rec.get("subject") == subject \
                    and rec.get("revoked") is not True:
                rec["revoked"] = True
                n += 1
        return n

    def summary(self, space_id: str) -> list[dict[str, Any]]:
        """本 Space 会话元数据（绝不回会话 ID 或其哈希）。"""
        space_id = _text(space_id)
        return [{"subject": r.get("subject"),
                 "created_at": r.get("created_at"),
                 "last_seen_at": r.get("last_seen_at"),
                 "revoked": r.get("revoked") is True}
                for r in list(self._sessions.values())
                if space_id and r.get("space_id") == space_id]

    def snapshot(self) -> dict[str, Any]:
        """可落盘快照：键为会话 ID 的 sha256 哈希，无明文会话 ID。"""
        return {"idle_timeout_seconds": self._idle,
                "absolute_timeout_seconds": self._absolute,
                "sessions": {h: dict(r)
                             for h, r in self._sessions.items()}}

    @classmethod
    def restore(cls, snap: Any) -> "SessionRegistry":
        snap = plain_identity_mapping(snap)
        if snap is None:
            return cls()
        reg = cls(
            idle_timeout_seconds=snap.get("idle_timeout_seconds"),
            absolute_timeout_seconds=snap.get("absolute_timeout_seconds"))
        rows = plain_identity_mapping(snap.get("sessions"), _MAX_SESSIONS)
        if rows is None:
            return reg
        for h, raw in list(rows.items())[:_MAX_SESSIONS]:
            r = plain_identity_mapping(raw)
            if r is None or len(h) != 64 or any(
                    c not in "0123456789abcdef" for c in h):
                continue
            space_id, subject = _text(r.get("space_id")), _text(
                r.get("subject"))
            created = identity_epoch_or_none(r.get("created_at"))
            seen = identity_epoch_or_none(r.get("last_seen_at"))
            if not space_id or not subject or created is None \
                    or seen is None or seen < created:
                continue
            reg._sessions[h] = {
                "space_id": space_id, "subject": subject,
                "created_at": created, "last_seen_at": seen,
                "revoked": r.get("revoked") is True}
        return reg
