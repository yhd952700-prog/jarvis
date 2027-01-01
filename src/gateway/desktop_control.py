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

import asyncio
import concurrent.futures
import os
import threading
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator
from sse_starlette.sse import EventSourceResponse

from src.common.interval_value import interval_ms_or_default
from src.common.sse_value import (
    frame_parts_or_none,
    frame_reason_or_default,
    screenshot_bytes_or_none,
)
from src.common.stream_admission import (
    ManagedStream,
    StreamAdmissionBusy,
    acquire_stream_lease,
)

# Bounded admission for sync screenshot fetch in the SSE frame
# streams: bare to_thread admitted unbounded streams, each frame
# queued in the default executor pinning a full PNG; a hung
# capture queued every later frame/stream behind it forever.
# Full fails fast (stream ends honestly with desktop_frame_busy,
# client may reconnect) before touching the capture, slot
# released only when the worker thread truly ends so
# disconnect/cancel cannot free it early or double-capture.
_DESKTOP_BLOCKING_LOCK = threading.Lock()
_DESKTOP_BLOCKING_INFLIGHT = 0
_DESKTOP_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_desktop_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_DESKTOP_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def _run_desktop_blocking(fn):
    global _DESKTOP_BLOCKING_INFLIGHT, _DESKTOP_BLOCKING_POOL
    with _DESKTOP_BLOCKING_LOCK:
        if _max_desktop_blocking_in_flight() <= \
                _DESKTOP_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": "desktop_frame_busy", "retryable": True,
                "message": "桌面画面繁忙，稍后再试。"})
        if _DESKTOP_BLOCKING_POOL is None:
            _DESKTOP_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-desktop-blocking")
        _DESKTOP_BLOCKING_INFLIGHT += 1
        pool = _DESKTOP_BLOCKING_POOL

    def _release(_future):
        global _DESKTOP_BLOCKING_INFLIGHT
        with _DESKTOP_BLOCKING_LOCK:
            _DESKTOP_BLOCKING_INFLIGHT = max(
                0, _DESKTOP_BLOCKING_INFLIGHT - 1)

    try:
        future = pool.submit(fn)
    except BaseException:
        _release(None)
        raise
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)


class SessionStartRequest(BaseModel):
    bot_key: str = Field(default="", max_length=200)
    actor: str = Field(default="", max_length=200)
    # Local desktop control is default-off per Space: the caller must
    # name the Space (and company) whose switch was explicitly opened.
    space_id: str = Field(default="", max_length=200)
    company_id: str = Field(default="", max_length=200)


class DesktopActionRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=40)
    params: Dict[str, Any] = Field(default_factory=dict)
    approval_id: str = Field(default="", max_length=100)
    # Dry-run preview (open-skydive audit): exact bool only, a
    # fake-value "false" string never coerces into either mode.
    dry_run: bool = False

    @field_validator("dry_run", mode="before")
    @classmethod
    def _judge_dry_run(cls, value):
        if type(value) is not bool:
            raise ValueError("dry_run 无效")
        return value


class DesktopPauseRequest(BaseModel):
    reason: str = Field(default="manual", max_length=500)


class BrowserNavigateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2000)


class TerminalCommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=2000)
    approval_id: str = Field(default="", max_length=100)
    # 服务层钳制到 [1,30]s；这里只挡荒谬值，钳制结果回显给调用方
    timeout_seconds: Optional[float] = Field(default=None, ge=0.1, le=86400)
    # 只记变量名（vault env 条目引用）；值执行瞬间注入，绝不经 HTTP 回显
    secret_names: list = Field(default_factory=list, max_length=8)

    @field_validator("timeout_seconds", mode="before")
    @classmethod
    def _judge_timeout(cls, value):
        # terminal-check-c: bool/str timeouts never coerce.
        if value is not None and type(value) not in (int, float):
            raise ValueError("timeout_seconds 无效")
        return value

    @field_validator("secret_names", mode="before")
    @classmethod
    def _judge_secret_names(cls, value):
        # terminal-check-c: names are judged, never str()-ified
        # or truncated into a different variable.
        from src.common.session_value import secret_names_or_none

        judged = secret_names_or_none(value)
        if judged is None or len(judged) > 8:
            raise ValueError("secret_names 无效")
        return judged


def _http(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 service: Optional[Any] = None,
                 terminal_service: Optional[Any] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/desktop-control", tags=["desktop-control"])
    _service = service
    _terminal = terminal_service

    def _svc():
        nonlocal _service
        if _service is None:
            from src.ai.desktop_control.service import get_default_service

            _service = get_default_service()
        return _service

    def _term():
        nonlocal _terminal
        if _terminal is None:
            from src.computer.terminal import get_default_terminal_service

            _terminal = get_default_terminal_service()
        return _terminal

    def _map_terminal_error(exc: Exception) -> HTTPException:
        from src.computer.terminal import (
            TerminalBlockedError, TerminalDisabledError,
            TerminalSessionNotFoundError)

        # terminal-check-c: fixed messages, exception text (which
        # may carry provider/store internals) never echoes.
        if isinstance(exc, TerminalSessionNotFoundError):
            return _http(404, "terminal_session_not_found",
                         "terminal session not found for bot")
        if isinstance(exc, TerminalDisabledError):
            return _http(409, "terminal_disabled",
                         "终端未接通（默认关），不执行任何命令")
        if isinstance(exc, TerminalBlockedError):
            return _http(403, "terminal_blocked",
                         "终端命令被安全门拒绝，未执行")
        if isinstance(exc, ValueError):
            return _http(422, "bad_terminal_command", "命令无效")
        return _http(500, "terminal_failed", "终端操作失败")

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
            SessionClosedError, SessionNotFoundError,
            SpaceDesktopDisabledError, WhitelistDeniedError)

        if isinstance(exc, SessionNotFoundError):
            return _http(404, "session_not_found", str(exc))
        if isinstance(exc, WhitelistDeniedError):
            return _http(403, "whitelist_denied", str(exc))
        if isinstance(exc, SpaceDesktopDisabledError):
            return _http(403, exc.reason, str(exc))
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
                                        owner_account_id=owner,
                                        space_id=payload.space_id,
                                        company_id=payload.company_id)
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
    def run_action(session_id: str, payload: DesktopActionRequest,
                   viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return _svc().execute(session_id, payload.kind, payload.params,
                                  approval_id=payload.approval_id,
                                  dry_run=payload.dry_run)
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/pause")
    def pause_session(session_id: str, payload: Optional[DesktopPauseRequest] = Body(default=None),
                      viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            # Owner pause = takeover: a bot/remote resume must not
            # clear it; only this owner face resumes it.
            return {"session": _svc().pause_session(
                session_id, (payload.reason if payload else "manual"),
                origin="takeover")}
        except Exception as exc:  # noqa: BLE001
            raise _map_error(exc)

    @router.post("/sessions/{session_id}/resume")
    def resume_session(session_id: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            return {"session": _svc().resume_session(session_id,
                                                     by_owner=True)}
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
        parts = frame_parts_or_none(frame)
        if parts is None:
            raise _http(409, "screen_unavailable",
                        frame_reason_or_default(frame, "无真画面"))
        media_type, data, sha = parts
        return Response(content=data, media_type=media_type,
                        headers={"Cache-Control": "no-store",
                                 "X-Jarvis-Frame-Sha256": sha})

    def _browser_state(bot_key: str, space_id: str = "") -> Dict[str, Any]:
        from src.ai.tools.browser_tools import BrowserError, bot_session_state

        try:
            state = bot_session_state(bot_key, space_id=space_id)
        except BrowserError as exc:
            return {"bot_id": bot_key, "started": False, "url": "", "title": "",
                    "error": str(exc)}
        state["real"] = True  # Playwright 真浏览器（headless）
        state["kind"] = "playwright_headless"
        return state

    @router.get("/bots/{bot_key}/computer")
    def bot_computer(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """per-bot 电脑汇总：Rakazo ComputerStatus + 会话/浏览器/终端真态。

        status 是上游格式（integrations.rakazo.computer_status）：
        无活跃桌面会话且浏览器未启动时 state=stopped、
        screenAvailable=False，不编造画面；busyBotName 只在真有
        活跃会话持有电脑时给出；takeoverRequested 只呈现真等待
        审批态（pending_approval_id），不代答审批。
        """
        owner = _require_owner(viewer)
        raw_sessions = _svc().list_sessions()
        sessions = [s for s in raw_sessions
                    if type(s) is dict
                    and (s.get("bot_key") == bot_key
                         or s.get("actor") == bot_key)] \
            if type(raw_sessions) in (list, tuple) else []
        browser = _browser_state(bot_key)
        from src.common.terminal_value import terminal_state_presentation

        try:
            terminal = terminal_state_presentation(_term().state(bot_key))
        except Exception:
            terminal = terminal_state_presentation(None)
        active = [s for s in sessions if s.get("status") != "closed"]
        waiting = [s for s in active if s.get("pending_approval_id")]
        from src.integrations.rakazo.computer_status import (
            to_computer_status)
        if active:
            sess = active[0]
            computer = {
                "id": sess.get("session_id"), "kind": "local",
                "state": "suspended" if sess.get("paused") else "running",
                "scope": "bot",
                "controlHolder": "user" if sess.get("holder") else "bot",
                "controlBotId": bot_key, "homeRevision": None,
                "terminalAvailable": terminal["connected"] is True,
            }
            work = {"busyBotName": bot_key if not sess.get("paused")
                    else None,
                    "takeoverRequested": bool(waiting),
                    "takeoverUserId": owner if waiting else None}
        elif browser.get("started"):
            computer = {"kind": "browser", "state": "running",
                        "scope": "bot", "controlHolder": "bot",
                        "controlBotId": bot_key, "homeRevision": None,
                        "terminalAvailable": bool(terminal.get("connected"))}
            work = {"busyBotName": bot_key, "takeoverRequested": False}
        else:
            computer = None
            work = {"busyBotName": None, "takeoverRequested": False}
        return {
            "bot_key": bot_key,
            "status": to_computer_status(bot_key, computer, work=work,
                                         viewer_id=owner),
            "desktop_sessions": sessions,
            "browser": browser,
            # per-bot 终端真面：flag 默认关时 connected=False 明示未接通；
            # 启用后 connected=True 且每命令仍须逐条审批（见 computer/terminal）。
            "terminal": terminal,
        }

    @router.get("/bots/{bot_key}/browser")
    def bot_browser(bot_key: str, space_id: str = "", viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        return {"browser": _browser_state(bot_key, space_id)}

    @router.post("/bots/{bot_key}/browser/navigate")
    def bot_browser_navigate(bot_key: str, payload: BrowserNavigateRequest, space_id: str = "",
                             viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """Owner 在该 Bot 的专属浏览器里打开网页（只读浏览，复用 SSRF guard）。"""
        _require_owner(viewer)
        from src.ai.tools.browser_tools import BrowserError, get_bot_session

        try:
            result = get_bot_session(bot_key, space_id=space_id).navigate(payload.url)
        except BrowserError as exc:
            raise _http(422, "browser_navigate_failed", str(exc))
        return {"browser": _browser_state(bot_key, space_id), "result": result}

    @router.post("/bots/{bot_key}/browser/close")
    def bot_browser_close(bot_key: str, space_id: str = "", viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        from src.ai.tools.browser_tools import close_bot_session

        closed = close_bot_session(bot_key, space_id=space_id)
        return {"closed": closed, "browser": _browser_state(bot_key, space_id)}

    @router.get("/bots/{bot_key}/browser/screen")
    def bot_browser_screen(bot_key: str, space_id: str = "", viewer: Any = Depends(dependency)) -> Response:
        """该 Bot 浏览器当前页真截图 PNG；未启动 409 明示。"""
        _require_owner(viewer)
        from src.ai.tools.browser_tools import BrowserError, get_bot_session

        try:
            raw = get_bot_session(bot_key, space_id=space_id).screenshot_png()
        except BrowserError as exc:
            raise _http(409, "browser_screen_unavailable",
                        type(exc).__name__)
        data = screenshot_bytes_or_none(raw)
        if data is None:
            raise _http(409, "browser_screen_unavailable", "无真截图")
        return Response(content=data, media_type="image/png",
                        headers={"Cache-Control": "no-store"})

    def _judge_fetch_result(media_type, data):
        return frame_parts_or_none(
            {"available": True, "media_type": media_type, "data": data})

    # -- 画面流（SSE）：真帧逐帧推；首帧不可用即 409 JSON，绝不推假画面 --
    async def _sse_frames(fetch, interval_ms: int, max_frames: int):
        # 帧层 sse-starlette（BSD-3）：sep="\n" 保旧帧字节形状；
        # fetch 是同步截图，走线程；断连取消等待，不再推帧。
        import base64
        import json as _json

        interval = interval_ms_or_default(
            interval_ms, 1000, low=200, high=10000) / 1000.0
        frames = min(max(int(max_frames), 1), 600)
        for seq in range(frames):
            try:
                media_type, data, sha = await _run_desktop_blocking(fetch)
            except HTTPException as exc:  # busy: end honestly, retryable
                code = (exc.detail.get("code")
                        if isinstance(exc.detail, dict) else None)
                yield {"event": "unavailable", "data": _json.dumps(
                    {"reason": code or "desktop_frame_busy",
                     "retryable": True}, ensure_ascii=False)}
                return
            except Exception as exc:  # noqa: BLE001 - stream ends honestly
                yield {"event": "unavailable", "data": _json.dumps(
                    {"reason": type(exc).__name__}, ensure_ascii=False)}
                return
            judged = _judge_fetch_result(media_type, data)
            if judged is None:
                yield {"event": "unavailable", "data": _json.dumps(
                    {"reason": "invalid_frame"}, ensure_ascii=False)}
                return
            media_type, data, sha = judged
            yield {"event": "frame", "data": _json.dumps({
                "seq": seq, "media_type": media_type, "sha256": sha,
                "data_b64": base64.b64encode(data).decode("ascii"),
            })}
            if seq + 1 < frames:
                await asyncio.sleep(interval)

    def _acquire_screen_lease_or_503():
        # Bounded stream admission (I/J v48): the capture pool bounds
        # per-frame fetch concurrency, but stream count itself was
        # unbounded -- each stream pins a generator for up to 600
        # frames and keeps contending the capture pool.  Full fails
        # fast before any capture is touched.
        try:
            return acquire_stream_lease()
        except StreamAdmissionBusy:
            raise HTTPException(
                status_code=503,
                detail={"code": "desktop_stream_busy", "retryable": True,
                        "message": "画面流连接已满，请稍后再试。"},
                headers={"Retry-After": "5"}) from None

    @router.get("/sessions/{session_id}/screen/stream")
    def session_screen_stream(session_id: str,
                              interval_ms: int = Query(default=1000),
                              max_frames: int = Query(default=60),
                              viewer: Any = Depends(dependency)) -> EventSourceResponse:
        """桌面真帧 SSE 流；无真画面首帧即 409（Linux/fake 明示）。"""
        _require_owner(viewer)
        lease = _acquire_screen_lease_or_503()
        try:
            try:
                first = _svc().screen_frame(session_id)
            except Exception as exc:  # noqa: BLE001
                raise _map_error(exc)
            if frame_parts_or_none(first) is None:
                raise _http(409, "screen_unavailable",
                            frame_reason_or_default(first, "无真画面"))
        except BaseException:
            lease.release()
            raise

        def fetch():
            parts = frame_parts_or_none(_svc().screen_frame(session_id))
            if parts is None:
                raise RuntimeError("screen_unavailable")
            return parts

        # ManagedStream releases the lease even if the client
        # disconnects before the first frame (unstarted generator).
        # A fetch already in flight keeps its own bounded capture
        # slot until the worker thread truly ends.
        return EventSourceResponse(
            ManagedStream(
                _sse_frames(fetch, interval_ms, max_frames),
                lease.release),
            sep="\n",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    @router.get("/bots/{bot_key}/browser/screen/stream")
    def bot_browser_screen_stream(bot_key: str, space_id: str = "",
                                  interval_ms: int = Query(default=1000),
                                  max_frames: int = Query(default=60),
                                  viewer: Any = Depends(dependency)) -> EventSourceResponse:
        """该 Bot 浏览器真截图 SSE 流；未启动首帧即 409 明示。"""
        _require_owner(viewer)
        lease = _acquire_screen_lease_or_503()
        try:
            from src.ai.tools.browser_tools import BrowserError, get_bot_session

            try:
                first = get_bot_session(
                    bot_key, space_id=space_id).screenshot_png()
            except BrowserError as exc:
                raise _http(409, "browser_screen_unavailable",
                            type(exc).__name__)
            if screenshot_bytes_or_none(first) is None:
                raise _http(409, "browser_screen_unavailable", "无真截图")
        except BaseException:
            lease.release()
            raise

        def fetch():
            import hashlib

            data = screenshot_bytes_or_none(get_bot_session(
                bot_key, space_id=space_id).screenshot_png())
            if data is None:
                raise RuntimeError("browser_screen_unavailable")
            return "image/png", data, hashlib.sha256(data).hexdigest()

        return EventSourceResponse(
            ManagedStream(
                _sse_frames(fetch, interval_ms, max_frames),
                lease.release),
            sep="\n",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    # -- per-bot 终端：flag 默认关 + 每命令逐条审批（computer/terminal）--
    @router.get("/bots/{bot_key}/terminal")
    def bot_terminal_state(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        from src.common.terminal_value import terminal_state_presentation

        try:
            return {"terminal": terminal_state_presentation(
                _term().state(bot_key))}
        except Exception:
            return {"terminal": terminal_state_presentation(None)}

    @router.post("/bots/{bot_key}/terminal/sessions", status_code=201)
    def bot_terminal_start(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        try:
            sess = _term().start_session(bot_key=bot_key, owner_account_id=owner)
        except Exception as exc:  # noqa: BLE001
            raise _map_terminal_error(exc)
        from src.common.terminal_value import (
            terminal_session_presentation)

        return {"session": terminal_session_presentation(sess)}

    @router.get("/bots/{bot_key}/terminal/sessions/{session_id}")
    def bot_terminal_session(bot_key: str, session_id: str,
                             viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            from src.common.terminal_value import (
                terminal_session_presentation)

            return {"session": terminal_session_presentation(
                _term().session_status(bot_key, session_id))}
        except Exception as exc:  # noqa: BLE001
            raise _map_terminal_error(exc)

    @router.post("/bots/{bot_key}/terminal/sessions/{session_id}/commands")
    def bot_terminal_command(bot_key: str, session_id: str,
                             payload: TerminalCommandRequest,
                             viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """无 approval_id 只建待批单不执行；批准后凭 id 执行一次。"""
        _require_owner(viewer)
        try:
            from src.common.terminal_value import (
                terminal_command_result_presentation)

            return terminal_command_result_presentation(
                _term().run_command(
                    bot_key=bot_key, session_id=session_id,
                    command=payload.command,
                    approval_id=payload.approval_id,
                    timeout_seconds=payload.timeout_seconds,
                    secret_names=list(payload.secret_names)))
        except Exception as exc:  # noqa: BLE001
            raise _map_terminal_error(exc)

    @router.post("/bots/{bot_key}/terminal/sessions/{session_id}/close")
    def bot_terminal_close(bot_key: str, session_id: str,
                           viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        try:
            from src.common.terminal_value import (
                terminal_session_presentation)

            return {"session": terminal_session_presentation(
                _term().close_session(bot_key, session_id))}
        except Exception as exc:  # noqa: BLE001
            raise _map_terminal_error(exc)

    return router


__all__ = ["build_router"]
