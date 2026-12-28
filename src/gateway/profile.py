"""贾维斯个人画像 HTTP 端点（KAREN Personal Intelligence）。

- ``GET    /v1/profile``          读取画像（默认主体 ``default``）
- ``PUT    /v1/profile``          写入画像项（称呼/偏好/事实/兴趣/专长/关系）
- ``GET    /v1/profile/summary``  画像摘要（即注入 system prompt 的那段文本）
- ``DELETE /v1/profile``          清空画像

主体命名约定（与对话链路一致，**只来自身份令牌**）：
- 令牌主体 ``sub`` → 画像主体 ``user-{sub}``（跨会话共享）
- 客户端提交的 ``principal`` / ``user_id`` / 查询参数一律不采信 ——
  否则任何已登录用户都能读写、甚至清空别人的画像。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from ..ai.personal_context import get_personal_context
from ..common.context_value import (
    MAX_ITEM_CHARS, MAX_KEY_CHARS, judged_text_or_none,
)
from ..common.ratio_value import unit_ratio
from .policy import require_human_principal

router = APIRouter(prefix="/v1", tags=["profile"])


def _resolve(principal: str) -> str:
    """把令牌主体解析为画像主体（``user-{sub}``，与 chat 链路的绑定保持一致）。"""
    return f"user-{principal}"


def _invalid() -> HTTPException:
    # profile-check 2026-12-27: neutral 422, never echo garbage input
    # (container keys used to str()-ify into stored reprs with secrets).
    return HTTPException(status_code=422, detail="invalid profile field")


def _judged(value: Any, limit: int) -> str:
    judged = judged_text_or_none(value, limit)
    if judged is None:
        raise _invalid()
    return judged


def _judged_item(value: Any) -> str:
    """List item at the store cap (store truncates, label matches)."""
    if not isinstance(value, str):
        raise _invalid()
    # Exact copy first: evil strip hooks threw (context-check-c).
    return _judged(str.__str__(value).strip()[:MAX_ITEM_CHARS],
                   MAX_ITEM_CHARS)


class ProfileUpdate(BaseModel):
    """画像写入请求：所有字段可选，只写传了的项。

    **没有** ``principal`` / ``user_id`` 字段：主体只能来自令牌。
    """

    display_name: Optional[str] = Field(None, description="称呼")
    preference: Optional[Dict[str, Any]] = Field(
        None, description="单条偏好 {key, value, confidence?}"
    )
    fact: Optional[Dict[str, Any]] = Field(None, description="单条事实 {key, value}")
    interest: Optional[str] = None
    expertise: Optional[str] = None
    relationship: Optional[Dict[str, str]] = Field(
        None, description="关系 {who, relation}"
    )
    behavior_pattern: Optional[str] = None


@router.get("/profile")
def get_profile(principal: str = Depends(require_human_principal)) -> Dict[str, Any]:
    """返回**当前主体**的完整画像快照 + 摘要。"""
    pid = _resolve(principal)
    pcm = get_personal_context()
    profile = pcm.get_profile(pid)
    data = profile.to_dict()
    data["has_profile"] = pcm.has_profile(pid)
    data["pending_facts"] = pcm.list_pending_facts(pid)
    # 摘要：空画像时不给兜底串（与对话链路注入行为一致）。
    data["summary"] = pcm.summarize(pid) if pcm.has_profile(pid) else ""
    return data


@router.get("/profile/summary")
def get_profile_summary(
    principal: str = Depends(require_human_principal),
    max_items: int = Query(8, ge=1, le=50, description="摘要最大条目数"),
) -> Dict[str, Any]:
    """返回**当前主体**的画像摘要文本（即注入 system prompt 的那一段）。"""
    pid = _resolve(principal)
    pcm = get_personal_context()
    has = pcm.has_profile(pid)
    return {
        "principal": pid,
        "has_profile": has,
        "summary": pcm.summarize(pid, max_items=max_items) if has else "",
    }


@router.put("/profile")
def update_profile(
    req: ProfileUpdate, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """写入**当前主体**的画像项（真实落盘 + 写穿 Memory Kernel）。

    profile-check 2026-12-27: every present field is judged before any
    write (container keys used to str()-ify into stored reprs, secret
    included; empty/keyless entries silently "succeeded"; store
    ValueErrors escaped as 500s; written labels echoed unbounded
    input).  Invalid present field -> neutral 422, zero writes.
    """
    pid = _resolve(principal)
    pcm = get_personal_context()

    # profile-check-b: present-but-empty is invalid, and an update
    # with no fields at all must not fake-succeed with written=[].
    if all(v is None for v in (
            req.display_name, req.preference, req.fact, req.interest,
            req.expertise, req.relationship, req.behavior_pattern)):
        raise _invalid()
    display_name = (_judged(req.display_name, MAX_ITEM_CHARS)
                    if req.display_name is not None else None)
    preference = None
    if req.preference is not None:
        if not isinstance(req.preference, dict) or not req.preference:
            raise _invalid()
        confidence = req.preference.get("confidence", 0.8)
        if unit_ratio(confidence) is None:
            raise _invalid()
        preference = (_judged(req.preference.get("key"), MAX_KEY_CHARS),
                      req.preference.get("value"), confidence)
    fact = None
    if req.fact is not None:
        if not isinstance(req.fact, dict) or not req.fact:
            raise _invalid()
        fact = (_judged(req.fact.get("key"), MAX_KEY_CHARS),
                req.fact.get("value"))
    interest = (_judged_item(req.interest)
                if req.interest is not None else None)
    expertise = (_judged_item(req.expertise)
                 if req.expertise is not None else None)
    relationship = None
    if req.relationship is not None:
        if not isinstance(req.relationship, dict) or not req.relationship:
            raise _invalid()
        relationship = (_judged(req.relationship.get("who"), MAX_ITEM_CHARS),
                        _judged(req.relationship.get("relation"),
                                MAX_ITEM_CHARS))
    behavior = (_judged_item(req.behavior_pattern)
                if req.behavior_pattern is not None else None)

    written: List[str] = []
    kernel_synced = True
    try:
        if display_name:
            pcm.set_display_name(pid, display_name)
            written.append("display_name")
        if preference:
            key, value, confidence = preference
            pref = pcm.set_preference(pid, key, value, confidence=confidence)
            kernel_synced = kernel_synced and bool(pref.kernel_synced)
            written.append(f"preference:{key}")
        if fact:
            key, value = fact
            synced = pcm.record_fact(pid, key, value)
            kernel_synced = kernel_synced and bool(synced)
            written.append(f"fact:{key}")
        if interest:
            pcm.add_interest(pid, interest)
            written.append(f"interest:{interest}")
        if expertise:
            pcm.add_expertise(pid, expertise)
            written.append(f"expertise:{expertise}")
        if relationship:
            who, relation = relationship
            pcm.add_relationship(pid, who, relation)
            written.append(f"relationship:{who}")
        if behavior:
            pcm.add_behavior_pattern(pid, behavior)
            written.append(f"behavior_pattern:{behavior}")
    except ValueError as exc:
        raise _invalid() from exc

    profile = pcm.get_profile(pid)
    return {
        "principal": pid,
        "written": written,
        "kernel_synced": kernel_synced,
        "profile": profile.to_dict(),
        "summary": pcm.summarize(pid) if pcm.has_profile(pid) else "",
    }


@router.delete("/profile")
def clear_profile(principal: str = Depends(require_human_principal)) -> Dict[str, Any]:
    """清空**当前主体**的画像（不可恢复），并同步删穿内核 PERSISTENT 副本。

    主体只来自令牌：``DELETE /v1/profile?principal=someone`` 不会删掉别人，
    查询参数被忽略。
    """
    pid = _resolve(principal)
    pcm = get_personal_context()
    # The token principal is the verified human who initiated this deletion.
    # It is threaded into the kernel audit subject; it grants no new authority.
    kernel_deleted = pcm.clear(pid, requested_by=principal)
    return {
        "principal": pid,
        "cleared": True,
        "kernel_deleted": kernel_deleted,
        "has_profile": pcm.has_profile(pid),
    }


@router.delete("/profile/facts/{key}")
def delete_profile_fact(
    key: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """删除单条事实（纠正错误记忆），同时删穿内核副本。"""
    pid = _resolve(principal)
    key = _judged(key, MAX_KEY_CHARS)
    pcm = get_personal_context()
    deleted = pcm.delete_fact(pid, key, requested_by=principal)
    return {"principal": pid, "key": key, "deleted": deleted}


@router.delete("/profile/preferences/{key}")
def delete_profile_preference(
    key: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """删除单条偏好（纠正错误记忆），同时删穿内核副本。"""
    pid = _resolve(principal)
    key = _judged(key, MAX_KEY_CHARS)
    pcm = get_personal_context()
    deleted = pcm.delete_preference(pid, key, requested_by=principal)
    return {"principal": pid, "key": key, "deleted": deleted}


@router.get("/profile/pending")
def list_pending_facts(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """模型提议、等待用户确认的长期事实（记忆投毒防线）。"""
    pid = _resolve(principal)
    return {
        "principal": pid,
        "pending": get_personal_context().list_pending_facts(pid),
    }


@router.post("/profile/pending/{pending_id}/approve")
def approve_pending_fact(
    pending_id: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    """用户确认后才真正写入长期事实。"""
    pid = _resolve(principal)
    pending_id = judged_text_or_none(pending_id, 128) or ""
    item = (get_personal_context().approve_pending_fact(pid, pending_id)
            if pending_id else None)
    if item is None:
        return {"principal": pid, "approved": False, "reason": "不存在或已处理"}
    return {"principal": pid, "approved": True, "item": item}


@router.post("/profile/pending/{pending_id}/reject")
def reject_pending_fact(
    pending_id: str, principal: str = Depends(require_human_principal)
) -> Dict[str, Any]:
    pid = _resolve(principal)
    pending_id = judged_text_or_none(pending_id, 128) or ""
    item = (get_personal_context().reject_pending_fact(pid, pending_id)
            if pending_id else None)
    if item is None:
        return {"principal": pid, "rejected": False, "reason": "不存在或已处理"}
    return {"principal": pid, "rejected": True, "item": item}
