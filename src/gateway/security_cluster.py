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
* 状态型台账不经 HTTP 暴露（硬件密钥/会话注册表/隐私预算/分级
  限流/HMAC 密钥验签/审计链追加）：需持久权威与密钥来源，overview
  如实登记 not_exposed，不假接、不冒充已接通。
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from .approvals import _no_viewer, require_root_principal

_MAX_TEXT = 20000
_MAX_EVENTS = 2000

NOT_EXPOSED = [
    "hardware_key_registry", "session_registry", "privacy_budget_dp",
    "tiered_rate_limiter", "hmac_verify_needs_vault_key",
    "audit_chain_append",
]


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
                "reason": f"{type(exc).__name__}: {exc}"[:200]}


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
            return sup.parse_vuln_report(
                payload.get("report"),
                source=str(payload.get("source") or "osv")[:32])
        if kind == "lockfile":
            return sup.audit_lockfile(
                str(payload.get("text") or "")[:_MAX_TEXT])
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
        return {"redacted": redacted, "counts": counts,
                "original_echoed": False}

    @router.post("/assess")
    def assess(body: AssessRequest,
               viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _owner(viewer)
        return {"kind": body.kind,
                "result": _assess(body.kind, body.payload, body.space_id)}

    return router
