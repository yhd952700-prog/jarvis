"""示教模式网关面（S3-2 TEACH 线）。

端点（前缀 /v1/teach，鉴权沿例程口径：Owner 人类）：
- POST /recordings/start            开始录制（可选 name/note）
- POST /recordings/{id}/events      喂一个契约事件（EXEC record_hook 的 HTTP 形态/合成源注入）
- POST /recordings/{id}/stop        停止录制 → 生成例程草案
- GET  /recordings/{id}             会话详情（含事件序列与过滤留痕）
- GET  /drafts                      草案列表
- GET  /drafts/{id}                 草案详情
- PATCH /drafts/{id}                改草案（名字/步骤/纠错说明；纠错回路衔接点）
- POST /drafts/{id}/confirm         确认 → 正式例程（首跑必审标记随例程落库）
- POST /drafts/{id}/discard         丢弃草案

未确认的草案永不自动生效：本面没有任何把草案直接跑起来的端点。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.tasks.routines import RoutineError, get_routine_store
from src.tasks.teach import TeachService

logger = logging.getLogger(__name__)


def _http_error(exc: RoutineError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": exc.message},
    )


class RecordingStartRequest(BaseModel):
    name: str = Field(default="", max_length=200)
    note: str = Field(default="", max_length=500)


class EventRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=40)
    params: Dict[str, Any] = Field(default_factory=dict)
    ts: Optional[float] = None


class RecordingStopRequest(BaseModel):
    name: str = Field(default="", max_length=200)


class DraftUpdateRequest(BaseModel):
    name: Optional[str] = None
    steps: Optional[List[Dict[str, Any]]] = None
    correction_note: Optional[str] = None


class DraftConfirmRequest(BaseModel):
    trigger_type: str = Field(default="schedule", max_length=20)
    schedule: str = Field(default="0 9 * * *", max_length=100)
    timezone: str = Field(default="Asia/Shanghai", max_length=100)
    # fe13/teach-retry: optional Space ownership for the confirmed
    # routine, validated server-side exactly like POST /v1/routines
    # (member-only, neutral 404, never silently global).
    space_id: Optional[str] = Field(default=None, max_length=200)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 service: Optional[TeachService] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer, _owners_for, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/teach", tags=["teach"])
    _service = service

    def _svc() -> TeachService:
        nonlocal _service
        if _service is None:
            _service = TeachService(routine_store=get_routine_store())
        return _service

    def _require_root(viewer: Any) -> str:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能用示教模式"},
            )
        return _principal(viewer)

    def _require_draft(draft_id: str, viewer: Any) -> Dict[str, Any]:
        try:
            draft = _svc().get_draft(draft_id)
        except RoutineError as exc:
            raise _http_error(exc)
        owners = _owners_for(viewer)
        if owners is not None and draft.get("owner_account_id") not in owners:
            raise HTTPException(
                status_code=404,
                detail={"code": "draft_not_found", "message": f"例程草案不存在：{draft_id}"},
            )
        return draft

    @router.post("/recordings/start", status_code=201)
    def start_recording(payload: RecordingStartRequest,
                        viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        session = _svc().start_recording(
            owner_account_id=owner, name=payload.name, note=payload.note
        )
        return {"session": session}

    @router.post("/recordings/{session_id}/events")
    def ingest_event(session_id: str, payload: EventRequest,
                     viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        event: Dict[str, Any] = {"kind": payload.kind, "params": payload.params}
        if payload.ts is not None:
            event["ts"] = payload.ts
        try:
            result = _svc().record_hook(session_id, event)
        except RoutineError as exc:
            raise _http_error(exc)
        return result

    @router.post("/recordings/{session_id}/stop")
    def stop_recording(session_id: str, payload: RecordingStopRequest,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        try:
            result = _svc().stop_recording(session_id, name=payload.name)
        except RoutineError as exc:
            raise _http_error(exc)
        return result

    @router.get("/recordings/{session_id}")
    def get_recording(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        session = _svc().store.get_session(session_id)
        if session is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "session_not_found", "message": f"录制会话不存在：{session_id}"},
            )
        events = _svc().store.list_events(session_id)
        return {"session": session, "events": events}

    @router.get("/drafts")
    def list_drafts(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return {"drafts": _svc().list_drafts(owners=_owners_for(viewer))}

    @router.get("/drafts/{draft_id}")
    def get_draft(draft_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return {"draft": _require_draft(draft_id, viewer)}

    @router.patch("/drafts/{draft_id}")
    def update_draft(draft_id: str, payload: DraftUpdateRequest,
                     viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        _require_draft(draft_id, viewer)
        try:
            draft = _svc().update_draft(
                draft_id, name=payload.name, steps=payload.steps,
                correction_note=payload.correction_note,
            )
        except RoutineError as exc:
            raise _http_error(exc)
        return {"draft": draft}

    @router.post("/drafts/{draft_id}/confirm")
    def confirm_draft(draft_id: str, payload: DraftConfirmRequest,
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        _require_draft(draft_id, viewer)
        if payload.trigger_type not in ("schedule", "webhook"):
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_trigger", "message": f"没有这种触发器：{payload.trigger_type}"},
            )
        from .routines import _validated_space_id

        space_id = _validated_space_id(payload.space_id, owner)
        try:
            result = _svc().confirm_draft(
                draft_id, owner_account_id=owner,
                trigger_type=payload.trigger_type,
                schedule=payload.schedule, timezone_name=payload.timezone,
                space_id=space_id,
            )
        except RoutineError as exc:
            raise _http_error(exc)
        return result

    @router.post("/drafts/{draft_id}/discard")
    def discard_draft(draft_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        _require_draft(draft_id, viewer)
        try:
            draft = _svc().discard_draft(draft_id)
        except RoutineError as exc:
            raise _http_error(exc)
        return {"draft": draft}

    return router
