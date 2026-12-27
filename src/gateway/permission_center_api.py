"""权限中心真实后端 API（D 线第 3 步，SPEC §3.2）。

端点：
- GET/PUT  /api/v2/permissions/global-default
- GET/PUT  /api/v2/agents/{agent_id}/permission-profile
- POST     /api/v2/agents/{agent_id}/permission-profile/grant-all（须 confirm）
- POST     /api/v2/agents/{agent_id}/permission-profile/revoke-all
- POST     /api/v2/agents/{agent_id}/pause | /resume
- GET/PUT  /api/v2/agents/{agent_id}/approval-policy
- POST     /api/v2/permissions/evaluate（Runtime 执行前双轴评估）
- GET/POST /api/v2/permissions/profiles | /policies（模板与策略实体）
- GET/POST /api/v2/approval-requests（聊天审批卡）
- POST     /api/v2/approval-requests/{request_id}/approve | /reject
- GET      /api/v2/permissions/audit

挂载时在 main.py 套 _require_human；fullaudit-F3 起端点内再加账号门控：
管理写/approve 仅根账号（含零账号本地会话），成员仅读自己员工；
带 ?space_id= 时员工不在该 Space 一律 404。
保留边界付款/购买/合同/支出/API Key 始终须 Hughes 审批。
"""

from __future__ import annotations

import threading
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool

from ..common.filter_value import enum_filter, normalize_filter_text
from ..permission_center.service import (
    PermissionCenterError,
    PermissionCenterService,
)
from .account_context import AccountContext, require_account_principal
from .space_guard import (assert_agent_in_space, own_bot_ids,
                          require_agent_admin, require_agent_read,
                          require_owner_admin, space_bot_ids_owned)

router = APIRouter(tags=["permission-center"])

_lock = threading.Lock()
_service: Optional[PermissionCenterService] = None


def get_service() -> PermissionCenterService:
    global _service
    with _lock:
        if _service is None:
            _service = PermissionCenterService()
            # claim 后台对账 sweeper：崩溃残留过期 claimed 无流量
            # 也定期回收（finalized 绝不回收）；装配失败不阻断服务。
            try:
                from ..permission_center.claim_sweeper import (
                    start_claim_sweeper,
                )
                start_claim_sweeper(_service)
            except Exception:  # noqa: BLE001 - 懒对账仍兜底
                pass
        return _service


def _actor(context: AccountContext) -> str:
    """审计真实操作者：令牌账号 principal（ViewAs 时为查看者本人，
    写操作已被中间件拦，读评估也记真人而非被查看者）。"""
    return context.viewed_as_by or context.principal


def _err(exc: PermissionCenterError) -> HTTPException:
    status = 400
    if exc.__class__.__name__ == "PermissionNotFoundError":
        status = 404
    elif exc.__class__.__name__ == "PermissionConflictError":
        status = 409
    return HTTPException(status_code=status, detail=exc.to_envelope())


class PermissionGlobalDefaultPut(BaseModel):
    permission_grants: Optional[Dict[str, Any]] = None
    approval_mode: Optional[str] = None
    approval_tier: Optional[str] = None
    approval_rules: Optional[Dict[str, Any]] = None


class ProfileCreate(BaseModel):
    name: str
    description: str = ""
    grants: Optional[Dict[str, Any]] = None
    is_template: StrictBool = True


class ProfilePatch(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    grants: Optional[Dict[str, Any]] = None


class PolicyCreate(BaseModel):
    name: str
    description: str = ""
    mode: str = "ask_risky"
    rules: Optional[Dict[str, Any]] = None


class PolicyPatch(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    mode: Optional[str] = None
    rules: Optional[Dict[str, Any]] = None


class AgentPermissionPut(BaseModel):
    mode: str
    profile_id: Optional[str] = None
    grants: Optional[Dict[str, Any]] = None
    expires_at: Optional[str] = None


class GrantAllPost(BaseModel):
    confirm: StrictBool = False
    expires_at: Optional[str] = None


class AgentApprovalPut(BaseModel):
    mode: Optional[str] = None
    policy_id: Optional[str] = None
    rules: Optional[Dict[str, Any]] = None


class EvaluatePost(BaseModel):
    agent_id: str
    category: str
    action: str
    operation_type: Optional[str] = None
    resource: Optional[str] = None
    create_request: StrictBool = False
    session_id: Optional[str] = None
    title: Optional[str] = None


class ApprovalRequestCreate(BaseModel):
    agent_id: str
    title: str
    category: Optional[str] = None
    action: Optional[str] = None
    operation_type: Optional[str] = None
    session_id: Optional[str] = None
    detail: str = ""
    timeout_seconds: int = 86400


class DecidePost(BaseModel):
    note: str = Field(default="", max_length=1000)


@router.get("/api/v2/permissions/global-default")
def get_global_default(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    return get_service().get_global_default()


@router.put("/api/v2/permissions/global-default")
def put_global_default(body: PermissionGlobalDefaultPut, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().set_global_default(
            grants=body.permission_grants, approval_mode=body.approval_mode,
            approval_tier=body.approval_tier,
            approval_rules=body.approval_rules, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.get("/api/v2/permissions/profiles")
def list_profiles(context: AccountContext = Depends(require_account_principal)) -> List[Dict[str, Any]]:
    require_owner_admin(context)
    return get_service().list_profiles()


@router.post("/api/v2/permissions/profiles", status_code=201)
def create_profile(body: ProfileCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().create_profile(
            body.name, grants=body.grants, description=body.description,
            is_template=body.is_template, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.patch("/api/v2/permissions/profiles/{profile_id}")
def patch_profile(profile_id: str, body: ProfilePatch, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().update_profile(
            profile_id, name=body.name, grants=body.grants,
            description=body.description, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.delete("/api/v2/permissions/profiles/{profile_id}")
def delete_profile(profile_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        get_service().delete_profile(profile_id, actor=_actor(context))
        return {"deleted": True, "profile_id": profile_id}
    except PermissionCenterError as exc:
        raise _err(exc)


@router.get("/api/v2/permissions/policies")
def list_policies(context: AccountContext = Depends(require_account_principal)) -> List[Dict[str, Any]]:
    require_owner_admin(context)
    return get_service().list_policies()


@router.post("/api/v2/permissions/policies", status_code=201)
def create_policy(body: PolicyCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().create_policy(
            body.name, mode=body.mode, rules=body.rules,
            description=body.description, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.patch("/api/v2/permissions/policies/{policy_id}")
def patch_policy(policy_id: str, body: PolicyPatch, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        return get_service().update_policy(
            policy_id, name=body.name, mode=body.mode, rules=body.rules,
            description=body.description, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.delete("/api/v2/permissions/policies/{policy_id}")
def delete_policy(policy_id: str, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_owner_admin(context)
    try:
        get_service().delete_policy(policy_id, actor=_actor(context))
        return {"deleted": True, "policy_id": policy_id}
    except PermissionCenterError as exc:
        raise _err(exc)


@router.get("/api/v2/agents/{agent_id}/permission-profile")
def get_agent_permission(agent_id: str,
                         space_id: Optional[str] = Query(default=None, max_length=128),
                         context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_read(context, agent_id, space_id)
    return get_service().get_agent_permission(agent_id)


@router.put("/api/v2/agents/{agent_id}/permission-profile")
def put_agent_permission(agent_id: str, body: AgentPermissionPut,
                         space_id: Optional[str] = Query(default=None, max_length=128),
                         context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().set_agent_permission(
            agent_id, body.mode, profile_id=body.profile_id,
            grants=body.grants, expires_at=body.expires_at, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/agents/{agent_id}/permission-profile/grant-all")
def grant_all(agent_id: str, body: GrantAllPost,
              space_id: Optional[str] = Query(default=None, max_length=128),
              context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().grant_all(
            agent_id, confirm=body.confirm, expires_at=body.expires_at, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/agents/{agent_id}/permission-profile/revoke-all")
def revoke_all(agent_id: str,
               space_id: Optional[str] = Query(default=None, max_length=128),
               context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().revoke_all(agent_id, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/agents/{agent_id}/pause")
def pause_agent(agent_id: str,
                space_id: Optional[str] = Query(default=None, max_length=128),
                context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().set_paused(agent_id, True, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/agents/{agent_id}/resume")
def resume_agent(agent_id: str,
                 space_id: Optional[str] = Query(default=None, max_length=128),
                 context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().set_paused(agent_id, False, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.get("/api/v2/agents/{agent_id}/approval-policy")
def get_agent_approval(agent_id: str,
                       space_id: Optional[str] = Query(default=None, max_length=128),
                       context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_read(context, agent_id, space_id)
    return get_service().get_agent_approval(agent_id)


@router.put("/api/v2/agents/{agent_id}/approval-policy")
def put_agent_approval(agent_id: str, body: AgentApprovalPut,
                       space_id: Optional[str] = Query(default=None, max_length=128),
                       context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_admin(context, agent_id, space_id)
    try:
        return get_service().set_agent_approval(
            agent_id, mode=body.mode, policy_id=body.policy_id, rules=body.rules, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/permissions/evaluate")
def evaluate(body: EvaluatePost, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    # 评估只读判定；成员仅可评估自己员工（create_request 同口径）。
    require_agent_read(context, body.agent_id)
    try:
        return get_service().evaluate(
            body.agent_id, body.category, body.action,
            operation_type=body.operation_type, resource=body.resource,
            create_request=body.create_request, session_id=body.session_id,
            title=body.title, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


def _space_bot_ids(context, space_id):
    """realfix2-B Space 员工集合 + fullaudit-F3 归属校验（他人 Space 404）。"""
    return space_bot_ids_owned(context, space_id)


def _decide_guard(context, request_id, space_id):
    """批准/拒绝仅根账号；带 Space 上下文时审批单员工须在该 Space。"""
    require_owner_admin(context)
    if space_id:
        from .space_guard import require_space_context
        require_space_context(context, space_id)
        rows = [r for r in get_service().list_approval_requests()
                if str(r.get("request_id")) == str(request_id)]
        if not rows:
            raise HTTPException(404, detail={"code": "approval_not_found",
                                             "message": "找不到该审批单"})
        assert_agent_in_space(str(rows[0].get("agent_id") or ""), space_id)


@router.get("/api/v2/permissions/agent-permissions")
def list_agent_permissions(
        space_id: Optional[str] = Query(default=None, max_length=128),
        context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """已配置员工权限列表；?space_id= 只留该 Space 员工。成员仅自己员工。
    权限模板/策略/global-default 是全局实体，不按 Space 过滤。"""
    bot_ids = _space_bot_ids(context, space_id)
    own = own_bot_ids(context)
    if own is not None:
        bot_ids = own if bot_ids is None else (bot_ids & own)
    items = get_service().list_agent_permissions(bot_ids)
    return {"agent_permissions": items, "count": len(items),
            "space_id": space_id}


@router.get("/api/v2/approval-requests")
def list_approval_requests(
        agent_id: Optional[str] = Query(default=None),
        status: Optional[str] = Query(default=None),
        session_id: Optional[str] = Query(default=None),
        space_id: Optional[str] = Query(default=None, max_length=128),
        context: AccountContext = Depends(require_account_principal)) -> List[Dict[str, Any]]:
    try:
        agent_id = normalize_filter_text(agent_id)
        status = enum_filter(
            status,
            ("pending", "approved", "rejected", "expired", "cancelled"))
        session_id = normalize_filter_text(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "invalid_filter", "message": str(exc)}) from exc
    rows = get_service().list_approval_requests(agent_id, status, session_id)
    bot_ids = _space_bot_ids(context, space_id)
    own = own_bot_ids(context)
    if own is not None:
        bot_ids = own if bot_ids is None else (bot_ids & own)
    if bot_ids is not None:
        rows = [r for r in rows if str(r.get("agent_id")) in bot_ids]
    return rows


@router.post("/api/v2/approval-requests", status_code=201)
def create_approval_request(body: ApprovalRequestCreate, context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    require_agent_read(context, body.agent_id)
    try:
        return get_service().create_approval_request(
            agent_id=body.agent_id, title=body.title, category=body.category,
            action=body.action, operation_type=body.operation_type,
            session_id=body.session_id, detail=body.detail,
            timeout_seconds=body.timeout_seconds, actor=_actor(context))
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/approval-requests/{request_id}/approve")
def approve_request(request_id: str, body: DecidePost,
                    space_id: Optional[str] = Query(default=None, max_length=128),
                    context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    _decide_guard(context, request_id, space_id)
    try:
        return get_service().decide_approval_request(
            request_id, True, note=body.note, decided_by=_actor(context), approver_authorized=True)
    except PermissionCenterError as exc:
        raise _err(exc)


@router.post("/api/v2/approval-requests/{request_id}/reject")
def reject_request(request_id: str, body: DecidePost,
                   space_id: Optional[str] = Query(default=None, max_length=128),
                   context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    _decide_guard(context, request_id, space_id)
    try:
        return get_service().decide_approval_request(
            request_id, False, note=body.note, decided_by=_actor(context), approver_authorized=True)
    except PermissionCenterError as exc:
        raise _err(exc)


@router.get("/api/v2/permissions/audit")
def list_audit(agent_id: Optional[str] = Query(default=None),
               limit: int = Query(default=100),
               context: AccountContext = Depends(require_account_principal)) -> List[Dict[str, Any]]:
    require_owner_admin(context)
    return get_service().list_audit(agent_id, limit)
