"""共享话题 HTTP 接口（``/v1/threads/shared*``，G5/A10）。

一个话题可有**多个 Bot 参与者**（participants 落盘在会话库
``shared_threads`` 表），话题在参与者之间**交接**（``POST
/v1/threads/{id}/handoff``）：交接写一行 kind='event' 的事件进话题
历史（服务端生成交接句，时间线里可见），同时更新 active_bot，并另
写一条能力层审计（``v10.shared_thread.handoff``）——交接绝不是静默改写。

单 Bot 会话不受影响：它仍走 ``conversation_turns``（见
``src/ai/conversation_store.py`` 的 G5 小节），本模块不碰它。

挂载由 main.py 做（本模块只提供 ``build_router``，同 inbox.py 范式）。
"""

from __future__ import annotations

import logging
from typing import Annotated, Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.ai.audit import emit as _audit_emit
from src.ai.conversation_store import (
    ConversationStoreError,
    get_conversation_store,
)
from src.common.chat_value import (
    shared_participant_names_or_none,
    shared_thread_id_or_none,
)
from src.common.principal_names import principals_or_empty

from .policy import require_human_principal

logger = logging.getLogger(__name__)

_MAX_PARTICIPANTS = 20
_MAX_TITLE_CHARS = 200
_MAX_MESSAGE_CHARS = 8000


def _visibility(principal: str):
    """E11：调用方的话题可见范围——本人 + 其子树；根另见
    ``__unassigned__`` 隔离区（老话题处置）。

    未登记主体 subtree 为空时只认本人（与修复 1 的 _bot_row_for_session
    同口径）；身份未就绪时同样只认本人，绝不放宽。
    """
    principals = []
    is_root = False
    try:
        from src.kernels.identity import get_identity_manager

        manager = get_identity_manager()
        principals = sorted(
            principals_or_empty(manager.subtree_principals(principal)))
        node = manager.get_account(principal)
        is_root = bool(node is not None and node.is_root is True)
    except Exception:  # noqa: BLE001 - 身份未就绪时只认本人
        principals, is_root = [], False
    if principal not in principals:
        principals = [principal, *principals]
    return principals, is_root


class SharedThreadCreateRequest(BaseModel):
    """新建共享话题：标题（空则默认「共享话题」）+ 参与 Bot 名单。"""

    title: str = Field(default="", max_length=_MAX_TITLE_CHARS)
    bot_names: List[Annotated[str, Field(max_length=120)]] = Field(
        default_factory=list, max_length=1000)


class SharedThreadHandoffRequest(BaseModel):
    """交接：话题当前负责 Bot 改为 to_bot（须为参与者）。"""

    to_bot: str = Field(default="", max_length=120)


class SharedThreadMessageRequest(BaseModel):
    """参与者 Bot 在话题里发言：bot_name 须为参与者。"""

    bot_name: str = Field(default="", max_length=120)
    text: str = Field(default="", max_length=_MAX_MESSAGE_CHARS)


def _store():
    return get_conversation_store()


def _not_found(thread_id: str) -> HTTPException:
    # Thread check 2026-12-27: never echo the raw path id --
    # unbounded/newline ids rode verbatim into the 404 detail.
    judged = shared_thread_id_or_none(thread_id) or ""
    return HTTPException(
        status_code=404, detail=f"找不到共享话题「{judged}」。"
    )


def _participants_space_ok(principal: str, participants,
                           is_root: bool,
                           max_participants: int = _MAX_PARTICIPANTS
                           ) -> bool:
    """参与者 Space 成员门（十八批）：参与者含 space-bound 员工
    时非 root 调用者须本人是该 Space 成员——祖先借下属 owner、
    被移出成员 owner 本人不绕门（space_guard 名字解析单权威）；
    未绑/自由文本参与者沿 E11 账号口径。"""
    from .space_guard import agent_name_space_member_ok, principal_is_root

    names = shared_participant_names_or_none(
        participants, max_participants)
    if names is None:
        return False
    root = bool(is_root is True or principal_is_root(principal))
    return all(agent_name_space_member_ok(principal, name, is_root=root)
               for name in names)


def _require_thread_space(principal: str, thread: Dict[str, Any],
                          is_root: bool) -> None:
    if not _participants_space_ok(
            principal, thread.get("participants"), is_root):
        raise _not_found(str(thread.get("thread_id") or ""))


def _bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=400, detail=detail)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/threads", tags=["shared-threads"])

    @router.post("/shared", status_code=201)
    def create_shared_thread(
        payload: SharedThreadCreateRequest,
        viewer: Any = Depends(dependency),
        principal: str = Depends(require_human_principal),
    ) -> Dict[str, Any]:
        """新建共享话题：参与者名单落盘，当前负责 Bot 为名单首位。

        E11：归属写死为令牌主体（owner=principal），不采信请求体里的
        任何归属字段（请求体本无 owner 字段）。
        """
        _principals, _is_root = _visibility(principal)
        if not _participants_space_ok(principal, payload.bot_names,
                                      _is_root,
                                      max_participants=1000):
            raise _not_found("shared")
        try:
            thread = _store().create_shared_thread(
                payload.title, payload.bot_names, owner=principal
            )
        except ConversationStoreError as exc:
            raise _bad_request(str(exc)) from exc
        return {"thread": thread}

    @router.get("/shared")
    def list_shared_threads(
        viewer: Any = Depends(dependency),
        principal: str = Depends(require_human_principal),
    ) -> Dict[str, Any]:
        """列出调用方可见的共享话题（按创建时间倒序；只含条数，不含消息
        正文）。E11：他人话题不在列表里；根另见 ``__unassigned__`` 隔
        离区老话题。"""
        principals, is_root = _visibility(principal)
        threads = _store().list_shared_threads(
            principals, include_unassigned=is_root
        )
        threads = [t for t in threads if _participants_space_ok(
            principal, t.get("participants"), is_root)]
        return {"total": len(threads), "threads": threads}

    @router.get("/shared/{thread_id}")
    def get_shared_thread(
        thread_id: str,
        viewer: Any = Depends(dependency),
        principal: str = Depends(require_human_principal),
    ) -> Dict[str, Any]:
        """读一个共享话题：参与者 + 当前负责 Bot + 全部消息与交接事件。
        E11：不存在与不可见同为 404（响应同形）。"""
        principals, is_root = _visibility(principal)
        try:
            thread = _store().get_shared_thread(
                thread_id, principals, include_unassigned=is_root
            )
        except ConversationStoreError:
            raise _not_found(thread_id) from None
        _require_thread_space(principal, thread, is_root)
        return {"thread": thread}

    @router.post("/{thread_id}/handoff")
    def handoff_thread(
        thread_id: str,
        payload: SharedThreadHandoffRequest,
        viewer: Any = Depends(dependency),
        principal: str = Depends(require_human_principal),
    ) -> Dict[str, Any]:
        """交接话题：事件进历史 + active_bot 更新 + 一条审计记录。

        E11：不存在与不可见同为 404（响应同形）。
        """
        principals, is_root = _visibility(principal)
        try:
            _existing = _store().get_shared_thread(
                thread_id, principals, include_unassigned=is_root)
        except ConversationStoreError:
            raise _not_found(thread_id) from None
        _require_thread_space(principal, _existing, is_root)
        if not _participants_space_ok(principal, [payload.to_bot],
                                      is_root):
            raise _not_found(thread_id)
        try:
            thread = _store().handoff_shared_thread(
                thread_id, payload.to_bot, principals,
                include_unassigned=is_root,
            )
        except ConversationStoreError as exc:
            message = str(exc)
            if message.startswith("找不到共享话题"):
                raise _not_found(thread_id) from exc
            raise _bad_request(message) from exc
        handoff = thread.get("handoff") or {}
        _audit_emit(
            "v10.shared_thread.handoff",
            module="src.gateway.shared_threads",
            actor=principal,
            thread_id=thread.get("thread_id") or "",
            from_bot=handoff.get("from_bot") or "",
            to_bot=handoff.get("to_bot") or "",
            reason=handoff.get("event") or "",
        )
        logger.info(
            "shared-thread handoff %s: %s -> %s",
            thread.get("thread_id") or "",
            handoff.get("from_bot"),
            handoff.get("to_bot"),
        )
        return {"thread": thread}

    @router.post("/{thread_id}/message", status_code=201)
    def post_shared_message(
        thread_id: str,
        payload: SharedThreadMessageRequest,
        viewer: Any = Depends(dependency),
        principal: str = Depends(require_human_principal),
    ) -> Dict[str, Any]:
        """参与者 Bot 在话题里发言（署名即 bot_name；非参与者 400）。

        E11：不存在与不可见同为 404（响应同形）。
        """
        principals, is_root = _visibility(principal)
        try:
            _existing = _store().get_shared_thread(
                thread_id, principals, include_unassigned=is_root)
        except ConversationStoreError:
            raise _not_found(thread_id) from None
        _require_thread_space(principal, _existing, is_root)
        if not _participants_space_ok(principal, [payload.bot_name],
                                      is_root):
            raise _not_found(thread_id)
        try:
            message = _store().append_shared_message(
                thread_id, payload.bot_name, payload.text, principals,
                include_unassigned=is_root,
            )
        except ConversationStoreError as exc:
            message_text = str(exc)
            if message_text.startswith("找不到共享话题"):
                raise _not_found(thread_id) from exc
            raise _bad_request(message_text) from exc
        return {"thread_id": _existing.get("thread_id") or "",
                "message": message}

    return router
