"""S3-4 GOV 机主面:治理管控端点(正式暂停 / 总急停 / 每 Bot 工具白名单 B3)。

端点(前缀 /v1/governance,鉴权沿例程/蒸馏口径:Owner 人类):
- GET  /control/status            当前暂停/急停状态面(停止请求中/已停止如实区分)
- POST /control/pause             暂停(scope=all|bot|task;停永远安全,不限 Owner)
- POST /control/resume            恢复(Owner-only;不得自行恢复)
- POST /control/emergency-stop    全局总急停(已接线执行面拦新任务+在途取消;Owner-only)
- POST /control/emergency-stop/clear  解除急停(Owner-only,须显式动作)
- GET  /tool-whitelist/{bot_key}  某 Bot 的工具白名单与策略
- POST /tool-whitelist/grant      逐项加工具(Owner-only,记审计)
- POST /tool-whitelist/revoke     撤销工具(Owner-only,记审计)
- GET  /tool-whitelist/check      is_tool_allowed(bot_key, tool_name) 查询面

机制本体在 src/ai/governance_control.py(落盘状态,重启不失效)。
急停语义与 S3-1 三停机状态机对齐:急停 = 人类主权停(stop_kind=
human_sovereign),不另造平行语义。界面层按 A3 先后序后置,本面只有
后端与数据面。
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.governance_control import GovernanceControl, GovernanceError, get_governance_control

logger = logging.getLogger(__name__)


class PauseRequest(BaseModel):
    scope: str = Field(default="all", max_length=20)
    target: str = Field(default="", max_length=200)
    reason: str = Field(default="", max_length=500)


class ToolChangeRequest(BaseModel):
    bot_key: str = Field(min_length=1, max_length=200)
    tool_name: str = Field(min_length=1, max_length=200)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None,
                 control: Optional[GovernanceControl] = None) -> APIRouter:
    from .approvals import _is_root, _no_viewer, _principal

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/governance", tags=["governance"])
    _control = control

    def _get_control() -> GovernanceControl:
        nonlocal _control
        if _control is None:
            _control = get_governance_control()
        return _control

    def _require_root(viewer: Any) -> None:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能执行治理管控动作"},
            )

    def _actor(viewer: Any) -> str:
        try:
            return str(_principal(viewer) or "owner")
        except Exception:  # noqa: BLE001
            return "owner"

    def _guard(fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
        try:
            return fn()
        except GovernanceError as exc:
            raise HTTPException(
                status_code=exc.status_code,
                detail={"code": exc.code, "message": exc.message},
            ) from exc

    @router.get("/control/status")
    def control_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _get_control().status()

    @router.post("/control/pause")
    def control_pause(body: PauseRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _get_control().pause(
            scope=body.scope, target=body.target,
            actor=_actor(viewer), reason=body.reason)

    @router.post("/control/resume")
    def control_resume(body: PauseRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _guard(lambda: _get_control().resume(
            scope=body.scope, target=body.target,
            actor=_actor(viewer), owner=True))

    @router.post("/control/emergency-stop")
    def control_emergency_stop(body: PauseRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _get_control().trigger_estop(
            actor=_actor(viewer), owner=True, reason=body.reason)

    @router.post("/control/emergency-stop/clear")
    def control_emergency_stop_clear(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _guard(lambda: _get_control().clear_estop(actor=_actor(viewer), owner=True))

    @router.get("/tool-whitelist/check")
    def tool_check(bot_key: str = Query(min_length=1),
                   tool_name: str = Query(min_length=1),
                   viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        ctl = _get_control()
        return {
            "bot_key": bot_key,
            "tool_name": tool_name,
            "allowed": ctl.is_tool_allowed(bot_key, tool_name),
        }

    @router.get("/claims")
    def claims_list(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _get_control().list_claims()

    @router.get("/tool-whitelist/{bot_key}")
    def tool_whitelist(bot_key: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _get_control().list_whitelist(bot_key)

    @router.post("/tool-whitelist/grant")
    def tool_grant(body: ToolChangeRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _guard(lambda: _get_control().grant_tool(
            body.bot_key, body.tool_name, actor=_actor(viewer), owner=True))

    @router.post("/tool-whitelist/revoke")
    def tool_revoke(body: ToolChangeRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        return _guard(lambda: _get_control().revoke_tool(
            body.bot_key, body.tool_name, actor=_actor(viewer), owner=True))

    return router
