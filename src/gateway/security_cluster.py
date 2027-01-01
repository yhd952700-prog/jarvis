"""安全簇候选网关面（`/v1/security/*`，2026-12-23）。

后端薄切片（安全5 + 安全20）此前只有库函数、无网关/UI 入口；本模块
只补真缺口，存量权威不重造：保险库仍 src.security.secret_store +
gateway/vault、权限写面仍 permission_center、备份仍 src.backup、
脱敏仍 src.common.redaction。

口径：
* 全部端点 Owner 专属（require_root_principal，与 vault 同门）；
  只读报表 / 无状态判定，绝不写权限、绝不读 secret 值、绝不上传
  （dr offsite.uploaded 恒 False，异地须 Hughes 批准）。
* Space 上下文给了就必须真实存在，否则中性 404（假 Space 不得借
  legacy 全局可见绕过）；空间型判定缺 space_id 即 422 fail-closed，
  事件/条目按 space 过滤，跨 Space 不可见。
* 敏感输入（URL userinfo/凭据参数、PII 原文、密钥明文字段）绝不
  回显：钓鱼只回 host/verdict/reasons，PII 只回脱敏文+计数，
  轮换计划出现明文字段直接 422。
* 状态型台账 6 项（2026-12-24 接通）：会话注册表/HMAC 签验/防篡改
  审计链/硬件钥匙账本/隐私预算/分级限流。判定唯一权威仍是库层
  （identity20/data_protection20/platform20），本面只做 Space 门、
  输入形状与状态落盘适配，不复制判定、不双写。会话哈希/硬件台账/
  隐私已耗/审计链落数据目录 JSON（原子写）；分级限流为网关进程内
  令牌桶（重启清零，如实标注 scope/distributed/resets_on_restart）。
  HMAC 密钥只从保险库按名+Space 取、绝不回显、不接受请求传密钥；
  对称 HMAC 不冒充硬件/非对称真签名，硬件台账不冒充 WebAuthn 仪式，
  审计链不冒充运行时 audit_trail 权威，差分隐私不冒充形式化保证。
"""
from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..common.atomic_write import read_bounded_text
from .approvals import _no_viewer, require_root_principal

_MAX_TEXT = 20000
_MAX_EVENTS = 2000
_MAX_CHAIN = 10000

NOT_EXPOSED: List[str] = []

EXPOSED6 = [
    "session_registry", "hmac_sign_verify", "audit_chain_append",
    "hardware_key_registry", "privacy_budget_dp", "tiered_rate_limiter",
]

_RATE_TIERS = {
    "standard": {"limit": 60, "window": 60},
    "strict": {"limit": 10, "window": 60},
    "burst": {"limit": 300, "window": 60},
}

_PERSISTENCE = {"persistence": "data_dir_json", "durable": True}
_RATE_HONEST = {"scope": "gateway_process", "distributed": False,
                "resets_on_restart": True}


# --- 可注入接缝（测试 monkeypatch；生产走既有唯一权威） -------------------
def _get_vault_store():
    from src.security.secret_store import get_secret_store

    return get_secret_store()


def _get_permission_service():
    from .permission_center_api import get_service

    return get_service()


def _backup_status() -> Dict[str, Any]:
    from src.backup.auto_backup import auto_backup_status
    from src.common.data_paths import data_dir_or_default

    return auto_backup_status(data_dir_or_default())


def _state_path() -> Path:
    from src.common.data_paths import data_store_path

    return Path(data_store_path(
        "security-cluster-state.json",
        env_var="JARVIS_SECURITY_CLUSTER_STATE"))


class _Security6State:
    """6 项状态适配：库对象为判定权威，本类只管落盘/恢复与串行化。

    落盘内容：会话 ID 哈希台账、硬件公钥指纹台账、隐私 epsilon
    已耗、按 Space 分开的审计链。绝无明文会话 ID/私钥/密钥值。
    分级限流令牌桶为进程态，不落盘（诚实字段在响应中标注）。
    """

    def __init__(self, path: Optional[Path] = None) -> None:
        from src.security.data_protection20 import PrivacyBudget
        from src.security.identity20 import (HardwareKeyRegistry,
                                             SessionRegistry)
        from src.security.platform20 import TieredRateLimiter

        self._path = path
        self.lock = threading.Lock()
        self.sessions = SessionRegistry()
        self.hardware_keys = HardwareKeyRegistry()
        self.privacy = PrivacyBudget(total_epsilon=1.0)
        self.audit_chains: Dict[str, List[Dict[str, Any]]] = {}
        self.rate_limiter = TieredRateLimiter(
            {k: dict(v) for k, v in _RATE_TIERS.items()})
        self._load(PrivacyBudget, HardwareKeyRegistry, SessionRegistry)

    def _load(self, privacy_cls=None, hardware_cls=None,
              session_cls=None) -> None:
        """重读落盘状态。文件不存在=空状态；损坏/不可读/形状非法
        fail-closed 抛 RuntimeError 且原文件保留——旧实现吞一切异常
        回空状态，下一次 save 即整份覆盖，会话/硬件/隐私/审计链
        静默清零（补丁重叠复核 B 片）。"""
        if privacy_cls is None:
            from src.security.data_protection20 import PrivacyBudget
            from src.security.identity20 import (HardwareKeyRegistry,
                                                 SessionRegistry)
            privacy_cls, hardware_cls, session_cls = (
                PrivacyBudget, HardwareKeyRegistry, SessionRegistry)
        path = self._resolved_path()
        try:
            text = read_bounded_text(path)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise RuntimeError(
                f"安全簇状态不可读，已停止操作，原文件保留：{path}"
                f"（{type(exc).__name__}）") from exc
        try:
            raw = json.loads(text)
        except ValueError as exc:
            raise RuntimeError(
                f"安全簇状态已损坏（JSON 无法解析），已停止操作，"
                f"原文件保留待恢复：{path}") from exc
        if not isinstance(raw, dict):
            raise RuntimeError(
                f"安全簇状态已损坏（根节点不是对象），原文件保留：{path}")
        self.sessions = session_cls.restore(raw.get("sessions"))
        self.hardware_keys = hardware_cls.restore(
            raw.get("hardware_keys"))
        self.privacy = privacy_cls.restore(raw.get("privacy"))
        chains = raw.get("audit_chains")
        self.audit_chains = {}
        if isinstance(chains, dict):
            for sp, chain in chains.items():
                if isinstance(chain, list) and all(
                        isinstance(e, dict) for e in chain):
                    self.audit_chains[str(sp)] = chain[-_MAX_CHAIN:]

    @contextmanager
    def txn(self, *, save: bool = True):
        """状态事务唯一口径：进程内锁 + 跨进程文件锁 + 锁内重读。

        只有 threading.Lock 时，另一网关进程的更新会被本进程陈旧
        内存整份覆盖（审计链分叉/隐私已耗回退）。锁内重读后才
        改，save 在同一文件锁内落盘；只读面 save=False 只重读。
        分级限流为进程态，不落盘、不被重读重置。"""
        from src.common.atomic_write import exclusive_file_lock

        with self.lock:
            with exclusive_file_lock(
                    str(self._resolved_path()) + ".lock",
                    description="安全簇状态"):
                self._load()
                yield
                if save:
                    self.save()

    def _resolved_path(self) -> Path:
        return self._path if self._path is not None else _state_path()

    def save(self) -> None:
        from src.common.atomic_write import atomic_write_json

        atomic_write_json(self._resolved_path(), {
            "sessions": self.sessions.snapshot(),
            "hardware_keys": self.hardware_keys.snapshot(),
            "privacy": self.privacy.snapshot(),
            "audit_chains": self.audit_chains,
        })


_STATE: Optional[_Security6State] = None
_STATE_LOCK = threading.Lock()


def _get_state() -> _Security6State:
    global _STATE
    with _STATE_LOCK:
        if _STATE is None:
            _STATE = _Security6State()
        return _STATE


def _space_agent_ids(space_id: str) -> Optional[List[str]]:
    """Space -> 员工 id 列表；Space 不存在返回 None（调用方 404）。"""
    from ..company_space import get_company_space_store

    store = get_company_space_store()
    if not store.get_space(space_id):
        return None
    return [b["bot_id"] for b in store.bots_in_space(space_id)]


def _require_space(space_id: Optional[str]) -> None:
    """Space 上下文必须真实存在，否则中性 404（存在性权威 =
    company_space store，经 _space_agent_ids 单接缝）。"""
    if space_id and _space_agent_ids(space_id) is None:
        raise HTTPException(status_code=404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该员工/Space"})


def _bad(message: str) -> HTTPException:
    return HTTPException(status_code=422, detail={
        "code": "security_bad_request", "message": message})


class PhishingRequest(BaseModel):
    url: Optional[str] = Field(default=None, max_length=4096)
    text: Optional[str] = Field(default=None, max_length=_MAX_TEXT)
    known_domains: List[str] = Field(default_factory=list, max_length=100)
    sender_domain: Optional[str] = Field(default=None, max_length=255)


class PiiRequest(BaseModel):
    text: str = Field(min_length=1, max_length=_MAX_TEXT)


class AssessRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=64)
    payload: Dict[str, Any] = Field(default_factory=dict)
    space_id: Optional[str] = Field(default=None, max_length=200)


class _SpaceBody(BaseModel):
    space_id: str = Field(min_length=1, max_length=200)


class SessionCreateRequest(_SpaceBody):
    subject: str = Field(min_length=1, max_length=200)


class SessionValidateRequest(_SpaceBody):
    session_id: str = Field(min_length=1, max_length=512)


class SessionRevokeRequest(_SpaceBody):
    subject: str = Field(min_length=1, max_length=200)


class HmacSignRequest(_SpaceBody):
    key_name: str = Field(min_length=1, max_length=200)
    data: str = Field(max_length=_MAX_TEXT)


class HmacVerifyRequest(HmacSignRequest):
    signature_hex: str = Field(min_length=1, max_length=512)


class AuditAppendRequest(_SpaceBody):
    event_type: str = Field(min_length=1, max_length=100)
    actor: str = Field(default="", max_length=200)
    detail: Dict[str, Any] = Field(default_factory=dict)


class HardwareKeyRequest(_SpaceBody):
    credential_id: str = Field(min_length=1, max_length=200)
    public_key_fingerprint: str = Field(min_length=1, max_length=4096)
    label: str = Field(default="", max_length=200)


class HardwareKeyRevokeRequest(_SpaceBody):
    credential_id: str = Field(min_length=1, max_length=200)


class PrivacyCountRequest(_SpaceBody):
    count: int = Field(ge=0, le=10**12)
    epsilon: float = Field(gt=0, le=1.0)


class RateLimitCheckRequest(_SpaceBody):
    bot_id: str = Field(min_length=1, max_length=200)
    tier: str = Field(min_length=1, max_length=64)
    tool: str = Field(min_length=1, max_length=200)


def _require_real_space(space_id: str) -> None:
    """6 项端点 space_id 必填（pydantic）且必须真实存在，否则 404。"""
    if _space_agent_ids(space_id) is None:
        raise HTTPException(status_code=404, detail={
            "code": "company_or_space_not_found",
            "message": "找不到该员工/Space"})


def _vault_key_bytes(space_id: str, key_name: str):
    """从保险库 env 条目取 HMAC 密钥字节，返回 (bytes|None, reason)。

    key_name = env 型条目 fields.name（与 vault 引用面同口径）；
    只许条目 space_id 与请求 Space 严格相等（legacy 无归属条目不
    借给任一 Space），同名多条 fail-closed，保险库锁定拒绝。
    密钥值只在本进程内用于签验，绝不回显、绝不落盘到状态文件。
    """
    try:
        store = _get_vault_store()
        from src.common.vault_value import vault_lock_locked
        if vault_lock_locked(store.get("vault/lock")):
            return None, "vault_locked"
        matches = []
        for name in store.list():
            if not str(name).startswith("vault/entry/"):
                continue
            raw = store.get(name)
            if not isinstance(raw, str):
                continue
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(entry, dict) \
                    or entry.get("type") != "env" \
                    or str(entry.get("space_id") or "") != space_id:
                continue
            fields = entry.get("fields")
            if isinstance(fields, dict) \
                    and str(fields.get("name") or "") == key_name:
                matches.append(fields.get("value"))
        if len(matches) != 1:
            return None, "key_not_found_or_not_visible"
        value = matches[0]
    except Exception:
        return None, "key_not_found_or_not_visible"
    if not isinstance(value, str) or not value:
        return None, "key_not_found_or_not_visible"
    return value.encode(), "ok"


def _vault_section(space_id: Optional[str]) -> Dict[str, Any]:
    from src.security.secret_store import UNSCOPED
    from src.security.vault_posture import vault_posture

    _require_space(space_id)
    return vault_posture(_get_vault_store(),
                         space_id=space_id or UNSCOPED)


def _permission_section(space_id: Optional[str],
                        stale_days: int = 90) -> Dict[str, Any]:
    from src.security.permission_audit import build_permission_audit

    agent_ids = None
    if space_id:
        _require_space(space_id)
        agent_ids = _space_agent_ids(space_id)
        if agent_ids is None:
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
    return build_permission_audit(_get_permission_service(),
                                  agent_ids=agent_ids,
                                  stale_days=max(1, min(stale_days, 3650)))


def _dr_section() -> Dict[str, Any]:
    from src.backup.dr_readiness import assess_dr_readiness

    return assess_dr_readiness(_backup_status())


def _section(fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    """overview 单源失败只污染本节（unknown+原因），不编假数。"""
    try:
        return fn()
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - 诚实 unknown，不冒充就绪
        return {"status": "unknown",
                "reason": f"{type(exc).__name__}: 安全判定暂时不可用"}


def _assess(kind: str, payload: Dict[str, Any],
            space_id: Optional[str]) -> Any:
    """安全20 无状态判定白名单分发；未知 kind / 缺 Space fail-closed。"""
    from src.security import (data_protection20 as dp,
                              identity20 as id20,
                              platform20 as plat,
                              supply_chain20 as sup)

    space_kinds = {"anomaly_login", "behavior_risk", "intrusion",
                   "key_rotation"}
    if kind in space_kinds:
        if not space_id:
            raise _bad(f"{kind} 判定必须带 space_id（Space 隔离）")
        _require_space(space_id)
    events = payload.get("events")
    if isinstance(events, list) and len(events) > _MAX_EVENTS:
        raise _bad("events 过多")
    try:
        if kind == "biometric":
            return id20.biometric_unlock_policy(payload)
        if kind == "zero_trust":
            return id20.zero_trust_check(payload)
        if kind == "sso":
            return id20.sso_gate(payload)
        if kind == "mfa":
            return id20.assess_mfa_posture(payload)
        if kind == "session_policy":
            return id20.assess_session_policy(payload)
        if kind == "anomaly_login":
            return id20.anomaly_login_alerts(events, space_id=space_id)
        if kind == "behavior_risk":
            return id20.behavior_risk(events, space_id=space_id)
        if kind == "key_rotation":
            now = payload.get("now")
            return dp.key_rotation_plan(
                payload.get("keys"), space_id=space_id,
                now=float(now) if isinstance(now, (int, float))
                else time.time())
        if kind == "audit_chain_verify":
            return dp.audit_chain_verify(payload.get("chain"))
        if kind == "verify_digest":
            data = payload.get("data")
            raw = data.encode() if isinstance(data, str) else b""
            if len(raw) > _MAX_TEXT:
                raise _bad("data 过长")
            return {"ok": dp.verify_digest(
                raw, payload.get("expected_sha256"))}
        if kind == "sandbox":
            return plat.sandbox_policy_check(payload.get("manifest"),
                                             payload.get("request"))
        if kind == "robots":
            return plat.parse_robots(
                str(payload.get("text") or "")[:_MAX_TEXT],
                str(payload.get("user_agent") or "JarvisBot")[:100])
        if kind == "fetch_decision":
            return plat.fetch_decision(
                payload.get("url"),
                str(payload.get("robots_text") or "")[:_MAX_TEXT],
                str(payload.get("user_agent") or "JarvisBot")[:100])
        if kind == "public_headers":
            return plat.public_surface_headers()
        if kind == "intrusion":
            return plat.intrusion_detection(events, space_id=space_id)
        if kind == "vuln_report":
            source = payload.get("source")
            return sup.parse_vuln_report(
                payload.get("report"),
                source="osv" if source is None else source)
        if kind == "lockfile":
            text = payload.get("text")
            if type(text) is str and len(text) > _MAX_TEXT:
                # Truncating would hide unpinned tail lines and
                # fake a passing gate; refuse instead.
                raise _bad("lockfile text 过长")
            return sup.audit_lockfile(text)
        if kind == "sbom":
            return sup.sbom_check(payload.get("sbom"))
    except HTTPException:
        raise
    except ValueError as exc:
        # 明文字段等拒绝原因只回类别文案，不回显输入值。
        raise _bad(str(exc)[:200]) from None
    raise _bad(f"未知判定 kind：{kind}（未接通不假接）")


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None
                 ) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/security", tags=["security-cluster"])

    def _owner(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能看安全簇报表")

    @router.get("/overview")
    def overview(space_id: Optional[str] = Query(default=None,
                                                 max_length=200),
                 viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        _require_space(space_id)
        return {
            "space_id": space_id,
            "vault": _section(lambda: _vault_section(space_id)),
            "permission_audit": _section(
                lambda: _permission_section(space_id)),
            "dr_readiness": _section(_dr_section),
            "security6": {
                "exposed": list(EXPOSED6),
                "persistence": "data_dir_json",
                "rate_limit_scope": "gateway_process",
            },
            "not_exposed": list(NOT_EXPOSED),
        }

    @router.get("/vault-posture")
    def vault_posture_route(
            space_id: Optional[str] = Query(default=None, max_length=200),
            viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        return _vault_section(space_id)

    @router.get("/permission-audit")
    def permission_audit_route(
            space_id: Optional[str] = Query(default=None, max_length=200),
            stale_days: int = Query(default=90, ge=1, le=3650),
            viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        return _permission_section(space_id, stale_days)

    @router.get("/dr-readiness")
    def dr_readiness_route(viewer: Any = Depends(dependency)
                           ) -> Dict[str, Any]:
        _owner(viewer)
        return _dr_section()

    @router.post("/phishing/check")
    def phishing_check(body: PhishingRequest,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        if not (body.url or body.text):
            raise _bad("先填要检查的链接或文本")
        from src.security.phishing import assess_text, assess_url

        known = [str(d)[:255] for d in body.known_domains]
        out: Dict[str, Any] = {"note": "allow=未命中规则，非安全保证"}
        if body.url:
            out["url"] = assess_url(body.url, known)
        if body.text:
            out["text"] = assess_text(body.text, known_domains=known,
                                      sender_domain=body.sender_domain)
        return out

    @router.post("/redaction/pii")
    def redact_pii(body: PiiRequest,
                   viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        from src.common.redaction import redact_pii_with_report

        redacted, counts = redact_pii_with_report(body.text)
        from src.common.presidio_pii import presidio_status

        return {"redacted": redacted, "counts": counts,
                "original_echoed": False,
                "presidio": presidio_status()}

    @router.post("/assess")
    def assess(body: AssessRequest,
               viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        return {"kind": body.kind,
                "result": _assess(body.kind, body.payload, body.space_id)}

    # --- 安全簇 6 项状态型台账（2026-12-24 接通） ---------------------
    @router.post("/sessions", status_code=201)
    def session_create(body: SessionCreateRequest,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        state = _get_state()
        with state.txn():
            sid = state.sessions.create(body.space_id, body.subject)
        return {"session_id": sid, "space_id": body.space_id,
                "subject": body.subject,
                "stored": "sha256_hash_only",
                "idle_timeout_seconds": 1800,
                "absolute_timeout_seconds": 43200, **_PERSISTENCE}

    @router.get("/sessions")
    def session_list(space_id: str = Query(min_length=1, max_length=200),
                     viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(space_id)
        state = _get_state()
        with state.txn(save=False):
            rows = state.sessions.summary(space_id)
        return {"space_id": space_id, "sessions": rows,
                "count": len(rows),
                "active_count": sum(1 for r in rows if not r["revoked"]),
                "session_ids_echoed": False, **_PERSISTENCE}

    @router.post("/sessions/validate")
    def session_validate(body: SessionValidateRequest,
                         viewer: Any = Depends(dependency)
                         ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        state = _get_state()
        with state.txn():
            valid = state.sessions.validate(body.space_id,
                                            body.session_id)
        return {"valid": valid, "space_id": body.space_id,
                "session_id_echoed": False}

    @router.post("/sessions/revoke-all")
    def session_revoke_all(body: SessionRevokeRequest,
                           viewer: Any = Depends(dependency)
                           ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        state = _get_state()
        with state.txn():
            n = state.sessions.revoke_all(body.space_id, body.subject)
        return {"revoked_count": n, "space_id": body.space_id,
                "subject": body.subject, **_PERSISTENCE}

    @router.post("/hmac/sign")
    def hmac_sign(body: HmacSignRequest,
                  viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        from src.security.data_protection20 import sign_hmac

        honest = {"algorithm": "HMAC-SHA256", "key_source": "vault",
                  "key_echoed": False, "space_id": body.space_id,
                  "key_name": body.key_name}
        key, reason = _vault_key_bytes(body.space_id, body.key_name)
        sig = sign_hmac(body.data.encode(), key) if key else None
        if sig is None:
            return {"ok": False, "reason": reason, **honest}
        return {"ok": True, "signature_hex": sig, **honest}

    @router.post("/hmac/verify")
    def hmac_verify(body: HmacVerifyRequest,
                    viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        from src.security.data_protection20 import verify_hmac_signature

        honest = {"algorithm": "HMAC-SHA256", "key_source": "vault",
                  "key_echoed": False, "space_id": body.space_id,
                  "key_name": body.key_name}
        key, reason = _vault_key_bytes(body.space_id, body.key_name)
        if key is None:
            return {"ok": False, "reason": reason, **honest}
        return {"ok": verify_hmac_signature(
            body.data.encode(), body.signature_hex, key), **honest}

    @router.post("/audit-chain/append", status_code=201)
    def audit_chain_append_route(body: AuditAppendRequest,
                                 viewer: Any = Depends(dependency)
                                 ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        if any(f in body.detail for f in (
                "value", "secret", "plaintext", "api_key", "password",
                "token")):
            raise _bad("detail 不许带明文密钥字段")
        if len(json.dumps(body.detail, ensure_ascii=False)) > _MAX_TEXT:
            raise _bad("detail 过长")
        from src.security.data_protection20 import (audit_chain_append,
                                                    audit_chain_verify)

        state = _get_state()
        with state.txn():
            chain = state.audit_chains.get(body.space_id, [])
            if len(chain) >= _MAX_CHAIN:
                raise _bad("审计链已达上限")
            new_chain = audit_chain_append(chain, {
                "space_id": body.space_id,
                "event_type": body.event_type,
                "actor": body.actor,
                "detail": body.detail,
                "ts": time.time(),
            })
            state.audit_chains[body.space_id] = new_chain
            verify = audit_chain_verify(new_chain)
        return {"record": new_chain[-1], "verify": verify,
                "runtime_audit_trail": False, "offsite_copy": False,
                **_PERSISTENCE}

    @router.get("/audit-chain")
    def audit_chain_list(space_id: str = Query(min_length=1,
                                               max_length=200),
                         viewer: Any = Depends(dependency)
                         ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(space_id)
        from src.security.data_protection20 import audit_chain_verify

        state = _get_state()
        with state.txn():
            chain = list(state.audit_chains.get(space_id, []))
        return {"space_id": space_id, "records": chain,
                "count": len(chain),
                "verify": audit_chain_verify(chain),
                "runtime_audit_trail": False, "offsite_copy": False,
                **_PERSISTENCE}

    @router.post("/hardware-keys", status_code=201)
    def hardware_key_register(body: HardwareKeyRequest,
                              viewer: Any = Depends(dependency)
                              ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        state = _get_state()
        with state.txn():
            try:
                rec = state.hardware_keys.register(
                    body.space_id, body.credential_id,
                    body.public_key_fingerprint, body.label)
            except ValueError:
                raise _bad(
                    "只接受公钥指纹（>=32 字符），私钥材料拒绝") from None
        return {"key": rec, "webauthn_ceremony": False,
                "private_key_stored": False, **_PERSISTENCE}

    @router.get("/hardware-keys")
    def hardware_key_list(space_id: str = Query(min_length=1,
                                                max_length=200),
                          viewer: Any = Depends(dependency)
                          ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(space_id)
        state = _get_state()
        with state.txn(save=False):
            keys = state.hardware_keys.list(space_id)
        return {"space_id": space_id, "keys": keys,
                "count": len(keys), "webauthn_ceremony": False,
                "private_key_stored": False, **_PERSISTENCE}

    @router.post("/hardware-keys/revoke")
    def hardware_key_revoke(body: HardwareKeyRevokeRequest,
                            viewer: Any = Depends(dependency)
                            ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        state = _get_state()
        with state.txn():
            revoked = state.hardware_keys.revoke(body.space_id,
                                                 body.credential_id)
        return {"revoked": revoked, "space_id": body.space_id,
                "credential_id": body.credential_id, **_PERSISTENCE}

    @router.get("/privacy-budget")
    def privacy_budget_status(space_id: str = Query(min_length=1,
                                                    max_length=200),
                              viewer: Any = Depends(dependency)
                              ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(space_id)
        state = _get_state()
        with state.txn(save=False):
            status = state.privacy.status(space_id)
        return {**status, "mechanism": "laplace_count",
                "formal_guarantee": False, **_PERSISTENCE}

    @router.post("/privacy-budget/count")
    def privacy_budget_count(body: PrivacyCountRequest,
                             viewer: Any = Depends(dependency)
                             ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        from src.security.data_protection20 import dp_count

        state = _get_state()
        with state.txn():
            result = dp_count(body.count, epsilon=body.epsilon,
                              budget=state.privacy,
                              space_id=body.space_id)
            remaining = state.privacy.remaining(body.space_id)
        return {**result, "space_id": body.space_id,
                "remaining_epsilon": remaining,
                "mechanism": "laplace_count",
                "formal_guarantee": False, **_PERSISTENCE}

    @router.get("/rate-limit/tiers")
    def rate_limit_tiers(space_id: str = Query(min_length=1,
                                               max_length=200),
                         viewer: Any = Depends(dependency)
                         ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(space_id)
        return {"space_id": space_id,
                "tiers": {k: dict(v) for k, v in _RATE_TIERS.items()},
                **_RATE_HONEST}

    @router.post("/rate-limit/check")
    def rate_limit_check(body: RateLimitCheckRequest,
                         viewer: Any = Depends(dependency)
                         ) -> Dict[str, Any]:
        _owner(viewer)
        _require_real_space(body.space_id)
        if body.tier not in _RATE_TIERS:
            raise _bad(f"未知限流 tier：{body.tier}")
        state = _get_state()
        with state.txn(save=False):
            result = state.rate_limiter.check(
                body.space_id, body.bot_id, body.tier, body.tool)
        return {**result, "space_id": body.space_id,
                "bot_id": body.bot_id, "tool": body.tool,
                **_RATE_HONEST}

    return router
