"""Desktop-control product face (S3-4 EXEC wiring): /v1/desktop-control/*.

Owner-callable HTTP surface over DesktopSessionService
(src/ai/desktop_control/service.py) -- the SAME service instance the
chat tools use, so gateway and chat never diverge.

Endpoints:
- GET    /v1/desktop-control/status            service + lock status
- POST   /v1/desktop-control/sessions          start a session (201)
- GET    /v1/desktop-control/sessions          list sessions
- GET    /v1/desktop-control/sessions/{id}     session status
- POST   /v1/desktop-control/sessions/{id}/actions   run one action
         (approval-required kinds return pending_approval + approval_id;
          the decision is made in the EXISTING /v1/approvals face via
          WorkflowRuntime.apply_approval_decision, then the caller
          re-posts the action with that approval_id to execute it once)
- POST   /v1/desktop-control/sessions/{id}/pause     pause (never auto-resumes)
- POST   /v1/desktop-control/sessions/{id}/resume    explicit resume only
- POST   /v1/desktop-control/sessions/{id}/close     close + release locks
- GET    /v1/desktop-control/sessions/{id}/audit     audit trail

No new approval UI and no second approval state: pending desktop
approvals are ordinary workflow_approvals rows (kind="desktop_control")
and appear in the existing pending-approval face untouched.
Account rule mirrors teach/gate-approvals: internal calls (no viewer)
pass; a real viewer must be root/Owner.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field


class SessionStartRequest(BaseModel):
    bot_key: str = Field(default="", max_length=200)
    actor: str = Field(default="", max_length=200)


class ActionRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=40)
    params: Dict[str, Any] = Field(default_factory=dict)
    approval_id: str = Field(default="", max_length=100)


class PauseRequest(BaseModel):
    reason: str = Field(default="manual", max_length=500)


class BrowserNavigateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


def _http(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 service: Optional[Any] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/desktop-control", tags=["desktop-control"])
    _service = service

    def _svc():
        nonlocal _service
        if _service is None:
            from src.ai.desktop_control.service import get_default_service

            _service = get_default_service()
        return _service

    def _require_owner(viewer: Any) -> str:
        from .ai_management import _as_viewer

        if _as_viewer(viewer) is None:
            return _principal(viewer) or "owner"  # internal/test call
        if not _is_root(viewer):
            raise _http(403, "not_owner", "只有 Owner 能用电脑操控")
        return _principal(viewer)

    def _map_error(exc: Exception) -> HTTPException:
        from src.ai.desktop_control.models import (
            BlockedError, DesktopPausedError, LockBusyError)
        from src.ai.desktop_control.service import (
            SessionClosedError, SessionNotFoundError, WhitelistDeniedError)

        if isinstance(exc, SessionNotFoundError):
            return _http(404, "session_not_found", str(exc))
        if isinstance(exc, WhitelistDeniedError):
            return _http(403, "whitelist_denied", str(exc))
        if isinstance(exc, LockBusyError):
            return _http(409, "desktop_lock_busy", str(exc))
        if isinstance(exc, (DesktopPausedError, SessionClosedError)):
            return _http(409, "session_not_active", str(exc))
        if isinstance(exc, BlockedError):
            return _http(403, "blocked", str(exc))
        if isinstance(exc, ValueError):
            return _http(422, "bad_action", str(exc))
        return _http(500, "desktop_control_failed", str(exc))

    @router.get("/status")
    def status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        from src.ai.desktop_control.cross_process_lock import DesktopCrossProcessLock

        holder = DesktopCrossProcessLock().probe_holder()
        return {"tool_category": "电脑操控", "tool_name": "control_desktop",
                "desktop_held_by_other": holder, "sessions": _svc().list_sessions()}

    @router.post("/sessions", status_code=201)
    def start_session(payload: SessionStartRequest,
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        try:
            sess = _svc().start_session(bot_key=payload.bot_key,
                                        actor=payload.actor or owner,
                                        owner_account_id=owner)
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)
        return {"session": sess}

    @router.get("/sessions")
    def list_sessions(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        return {"sessions": _svc().list_sessions()}

    @router.get("/sessions/{session_id}")
    def get_session(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"session": _svc().session_status(session_id)}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/actions")
    def run_action(session_id: str, payload: ActionRequest,
                   viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return _svc().execute(session_id, payload.kind, payload.params,
                                  approval_id=payload.approval_id)
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/pause")
    def pause_session(session_id: str, payload: Optional[PauseRequest] = Body(default=None),
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"session": _svc().pause_session(session_id, (payload.reason if payload else "manual"))}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/resume")
    def resume_session(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"session": _svc().resume_session(session_id)}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/close")
    def close_session(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"session": _svc().close_session(session_id)}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.get("/sessions/{session_id}/audit")
    def session_audit(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"audit": _svc().audit(session_id)}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    # -- H1 电脑区：真画面帧 / per-bot 电脑汇总 / per-bot 浏览器 --------
    @router.get("/sessions/{session_id}/screen")
    def session_screen(session_id: str, viewer: Any = Depends(dependency)) -> Response:
        """一帧真桌面画面（图片字节）；无真画面 409 明示，绝不回假图。"""
        _require_owner(viewer)
        try:
            frame = _svc().screen_frame(session_id)
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)
        if not frame.get("available"):
            raise _http(409, "screen_unavailable",
                        str(frame.get("reason") or "无真画面"))
        return Response(content=frame["data"], media_type=frame["media_type"],
                        headers={"Cache-Control": "no-store",
                                 "X-Jarvis-Frame-Sha256": str(frame.get("sha256") or "")})

    def _browser_state(bot_key: str) -> Dict[str, Any]:
        from src.ai.tools.browser_tools import BrowserError, bot_session_state

        try:
            state = bot_session_state(bot_key)
        except BrowserError as exc:
            return {"bot_id": bot_key, "started": False, "url": "", "title": "",
                    "error": str(exc)}
        state["real"] = True  # Playwright 真浏览器（headless）
        state["kind"] = "playwright_headless"
        return state

    @router.get("/bots/{bot_key}/computer")
    def bot_computer(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """per-bot 电脑汇总：桌面会话 + 真浏览器状态 + 终端诚实态。"""
        _require_owner(viewer)
        sessions = [s for s in _svc().list_sessions()
                    if s.get("bot_key") == bot_key or s.get("actor") == bot_key]
        return {
            "bot_key": bot_key,
            "desktop_sessions": sessions,
            "browser": _browser_state(bot_key),
            # 无 per-bot 终端会话服务：host-command 只有 allowlist 能力
            # 命令 broker（无交互会话/输出流面），明示未接通不造假终端。
            "terminal": {"connected": False,
                         "reason": "无 per-bot 终端会话接口（host-command 仅 allowlist 能力命令，无交互终端/输出流），未接通"},
        }

    @router.get("/bots/{bot_key}/browser")
    def bot_browser(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        return {"browser": _browser_state(bot_key)}

    @router.post("/bots/{bot_key}/browser/navigate")
    def bot_browser_navigate(bot_key: str, payload: BrowserNavigateRequest,
                             viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """Owner 在该 Bot 的专属浏览器里打开网页（只读浏览，复用 SSRF guard）。"""
        _require_owner(viewer)
        from src.ai.tools.browser_tools import BrowserError, get_bot_session

        try:
            result = get_bot_session(bot_key).navigate(payload.url)
        except BrowserError as exc:
            raise _http(422, "browser_navigate_failed", str(exc))
        return {"browser": _browser_state(bot_key), "result": result}

    @router.post("/bots/{bot_key}/browser/close")
    def bot_browser_close(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        from src.ai.tools.browser_tools import close_bot_session

        closed = close_bot_session(bot_key)
        return {"closed": closed, "browser": _browser_state(bot_key)}

    @router.get("/bots/{bot_key}/browser/screen")
    def bot_browser_screen(bot_key: str, viewer: Any = Depends(dependency)) -> Response:
        """该 Bot 浏览器当前页真截图 PNG；未启动 409 明示。"""
        _require_owner(viewer)
        from src.ai.tools.browser_tools import BrowserError, get_bot_session

        try:
            data = get_bot_session(bot_key).screenshot_png()
        except BrowserError as exc:
            raise _http(409, "browser_screen_unavailable", str(exc))
        return Response(content=data, media_type="image/png",
                        headers={"Cache-Control": "no-store"})

    return router


__all__ = ["build_router"]
