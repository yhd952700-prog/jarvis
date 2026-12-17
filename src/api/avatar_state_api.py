"""E 线工人2：吉祥物 13 状态快照 API + SSE 推送 + avatar_id 绑定。

路由（产品 app src/gateway/main.py 注册；每个端点走
require_account_principal / write 版做账号鉴权与视角，SSE 另允许
?token= 兜底，故不整组挂只读请求头的 _require_human）：
- GET  /v1/avatar-state/snapshot            全员工状态快照
- GET  /v1/avatar-state/snapshot/{bot_id}   单员工状态快照
- GET  /v1/avatar-state/stream              SSE 推送（先发快照对齐）
- PUT  /v1/avatar-state/bots/{bot_id}/avatar-id  绑定/更换/解绑头像
- GET  /v1/avatar-state/config              D4/D5 开关 + 事件源接入清单

鉴权：复用现有本地令牌校验唯一实现
src/gateway/policy.require_bearer_payload（X-Jarvis-Token /
X-Liuhao-Token / Authorization: Bearer，含账号撤销与离席锁预检）
+ account_context.require_account_principal。绝不搬
src/api/events_ws.py 的无鉴权 WebSocket。SSE 的 EventSource 不能设
请求头，/stream 额外允许 ?token= 兜底（与 a2a /ws/status 同口径）。

可见性：只返回调用者账号子树内可见的 Bot（与 workbench 同口径，
看不见当不存在 404）；引擎里其它账号的 agent 状态不下发。
桌面与手机订阅同一条 SSE 流、同一份快照，天然同源。
"""

from __future__ import annotations

import json
import logging
import queue
import threading
from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.avatar_state import (
    STATE_LABELS_ZH,
    AvatarState,
    full_presentation_matrix,
    presentation_for,
)
from src.avatar_state_adapters import (
    CUSTOM_AVATAR_ID,
    VALID_AVATAR_IDS,
    adapter_status,
    avatar_asset_url,
    ensure_adapters_attached,
    get_avatar_engine,
    get_feature_config,
    validate_avatar_id,
)
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.workbench.store import get_workbench_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/avatar-state", tags=["avatar-state"])

#: SSE 心跳间隔秒（注释行保活，不伪造状态事件）。
HEARTBEAT_SECONDS = 15.0


def _principals(context: AccountContext) -> List[str]:
    return list(context.subtree) if context.subtree else [context.principal]


def _employee_item(bot: Dict[str, Any]) -> Dict[str, Any]:
    """一个员工的对外状态：avatar_id + state + 中文标签 + 锁定 + seq。"""
    engine = get_avatar_engine()
    snap = engine.snapshot(str(bot["id"]))
    seq = snap.last_seq if snap.last_seq >= 0 else 0
    avatar_id = str(bot.get("avatar_id") or "")
    # 诚实态：本进程从未收到该员工真实 Runtime 事件时不冒充待命，
    # 呈现 offline + detail.source=no_runtime_event_yet（与前端
    # mapBot 口径一致；paused 由前端 bot.paused 覆盖）。引擎 idle
    # 快照语义不变，只在 API 呈现层标注。
    no_event = not snap.last_event_id
    state = AvatarState.OFFLINE if no_event else snap.state
    detail = dict(snap.detail)
    if no_event:
        detail.setdefault("source", "no_runtime_event_yet")
    return {
        "bot_id": str(bot["id"]),
        "agent_id": str(bot["id"]),
        "employee_id": str(bot["id"]),
        "name": str(bot.get("name") or ""),
        "avatar_id": avatar_id,
        "avatar_url": str(bot.get("avatar_url") or ""),
        "avatar_asset_url": avatar_asset_url(avatar_id),
        "state": state.value,
        "label_zh": STATE_LABELS_ZH[state],
        "label": STATE_LABELS_ZH[state],
        "locked": snap.locked and not no_event,
        "seq": seq,
        "last_seq": seq,
        "last_event_id": snap.last_event_id,
        "updated_at": snap.updated_at_iso,
        "tasks": {k: v.value for k, v in snap.tasks.items()},
        # 13 状态增量：等待内容/受阻原因+等待对象、协作活动、任务层、
        # 受阻/等待任务清单、14 吉祥物表现映射（徽标/动画/reduced-motion）。
        "detail": detail,
        "activity": dict(snap.activity) if snap.activity else None,
        "task_states": {
            k: v.to_dict() for k, v in snap.task_states.items()
        },
        "blocked_tasks": [dict(item) for item in snap.blocked_tasks],
        "waiting_tasks": [dict(item) for item in snap.waiting_tasks],
        "presentation": presentation_for(
            avatar_id, state, snap.activity, detail
        ),
    }


def _snapshot_payload(context: AccountContext) -> Dict[str, Any]:
    ensure_adapters_attached()
    store = get_workbench_store()
    bots = store.list_bots(_principals(context))
    employees = [_employee_item(bot) for bot in bots]
    return {
        "type": "avatar_state.snapshot",
        "seq": max((item["seq"] for item in employees), default=0),
        "employees": employees,
        "count": len(employees),
        "config": get_feature_config().to_dict(),
    }


@router.get("/snapshot")
def get_snapshot(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """全员工状态快照（断线重连对齐以此为准）。"""
    return _snapshot_payload(context)


@router.get("/snapshot/{bot_id}")
def get_snapshot_one(
    bot_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """单员工状态快照；不存在/不可见统一 404。"""
    ensure_adapters_attached()
    bot = get_workbench_store().get_bot(_principals(context), bot_id)
    if bot is None:
        raise HTTPException(status_code=404, detail="找不到该内容")
    item = _employee_item(bot)
    return {"type": "avatar_state.snapshot", "seq": item["seq"],
            "employee": item}


@router.get("/config")
def get_config(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """D4/D5 开关、合法 avatar_id、事件源接入清单与适配统计。"""
    ensure_adapters_attached()
    status = adapter_status()
    return {
        "config": status["config"],
        "valid_avatar_ids": list(VALID_AVATAR_IDS),
        "custom_avatar_id": CUSTOM_AVATAR_ID,
        "jarvis_master_avatar_id": "jarvis-family-00",
        "jarvis_master_selectable": False,
        "adapters_attached": status["attached"],
        "adapter_stats": status["stats"],
        "sources": status["sources"],
        "persistence": status.get("persistence"),
        "states": [
            {"state": state.value, "label_zh": STATE_LABELS_ZH[state]}
            for state in AvatarState
        ],
        "presentation_matrix": full_presentation_matrix(),
    }


class AvatarIdRequest(BaseModel):
    avatar_id: str = Field(default="", max_length=64)


@router.put("/bots/{bot_id}/avatar-id")
def put_avatar_id(
    bot_id: str,
    body: AvatarIdRequest,
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """绑定/更换/解绑 avatar_id（空串解绑，custom=自定义上传头像）。

    只动 bots.avatar_id 一列，不影响聊天/记忆/任务/模型/权限。
    非法值（含 jarvis-family-00 本体）422；Bot 不可见 404。
    """
    try:
        clean = validate_avatar_id(body.avatar_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    store = get_workbench_store()
    bot = store.set_bot_avatar_id(_principals(context), bot_id, clean)
    if bot is None:
        raise HTTPException(status_code=404, detail="找不到该内容")
    item = _employee_item(bot)
    _publish_avatar_change(item)
    return {"employee": item, "avatar_id": clean}


# ---------------------------------------------------------------------------
# SSE 推送：引擎订阅 + avatar 变更广播，同一条流给桌面与手机
# ---------------------------------------------------------------------------

_listeners_lock = threading.Lock()
_listeners: Set["queue.Queue[Dict[str, Any]]"] = set()
_listener_visible: Dict[int, Set[str]] = {}


def _publish_avatar_change(item: Dict[str, Any]) -> None:
    event = {"type": "avatar.changed", "employee": item,
             "seq": item["seq"]}
    with _listeners_lock:
        targets = [
            q for q in _listeners
            if item["bot_id"] in _listener_visible.get(id(q), set())
        ]
    for q in targets:
        try:
            q.put_nowait(event)
        except queue.Full:
            pass


def _stream_context(request: Request) -> AccountContext:
    """SSE 鉴权：先走请求头令牌，无头时允许 ?token= 兜底。

    两条路都过 policy.require_bearer_payload 唯一校验 +
    require_account_principal，无令牌/假令牌一律 401。
    """
    from src.gateway.policy import require_bearer_payload

    query_token = str(request.query_params.get("token") or "").strip()
    payload = require_bearer_payload(
        request.headers.get("x-jarvis-token"),
        request.headers.get("x-liuhao-token"),
        request.headers.get("authorization")
        or ("Bearer %s" % query_token if query_token else None),
    )
    return require_account_principal(payload=payload)


@router.get("/stream")
def stream_avatar_state(
    request: Request,
    since_seq: Optional[int] = Query(default=None, ge=0),
) -> StreamingResponse:
    """SSE 状态流：连接先发全量快照（重连对齐），再推状态变化。

    since_seq 为客户端上次见到的最大 seq；服务端不做增量重放，
    一律先发快照对齐，快照里带 resync 标记与当前 seq。
    只推调用者可见员工的变化。
    """
    context = _stream_context(request)
    ensure_adapters_attached()
    snapshot = _snapshot_payload(context)
    snapshot["resync"] = since_seq is not None and since_seq != snapshot["seq"]
    snapshot["requested_since_seq"] = since_seq
    visible_ids = {item["bot_id"] for item in snapshot["employees"]}
    avatar_by_bot = {
        item["bot_id"]: item for item in snapshot["employees"]
    }

    events: "queue.Queue[Dict[str, Any]]" = queue.Queue(maxsize=100)
    engine = get_avatar_engine()

    def _on_change(snap: Any, event: Any) -> None:
        if snap.agent_id not in visible_ids:
            # 连接后新建的员工不在首帧可见集：按当前可见性复核，
            # 可见才纳入推送（否则新员工状态变化永远推不到已开 UI）。
            try:
                bot = get_workbench_store().get_bot(
                    _principals(context), snap.agent_id)
            except Exception:  # noqa: BLE001
                bot = None
            if bot is None:
                return
            visible_ids.add(snap.agent_id)
            avatar_by_bot[snap.agent_id] = _employee_item(bot)
        base = dict(avatar_by_bot.get(snap.agent_id) or {})
        seq = snap.last_seq if snap.last_seq >= 0 else 0
        base.update(
            {
                "bot_id": snap.agent_id,
                "agent_id": snap.agent_id,
                "state": snap.state.value,
                "label_zh": snap.label_zh,
                "label": snap.label_zh,
                "locked": snap.locked,
                "seq": seq,
                "last_seq": seq,
                "last_event_id": snap.last_event_id,
                "updated_at": snap.updated_at_iso,
                "tasks": {k: v.value for k, v in snap.tasks.items()},
                "detail": dict(snap.detail),
                "activity": dict(snap.activity) if snap.activity else None,
                "task_states": {
                    k: v.to_dict() for k, v in snap.task_states.items()
                },
                "blocked_tasks": [
                    dict(item) for item in snap.blocked_tasks
                ],
                "waiting_tasks": [
                    dict(item) for item in snap.waiting_tasks
                ],
                "presentation": presentation_for(
                    str(base.get("avatar_id") or ""),
                    snap.state, snap.activity, snap.detail,
                ),
            }
        )
        # avatar_id 可能刚被换过：以库为准刷新这一项。
        try:
            bot = get_workbench_store().get_bot(
                _principals(context), snap.agent_id
            )
            if bot is not None:
                base = _employee_item(bot)
                avatar_by_bot[snap.agent_id] = base
        except Exception:  # noqa: BLE001 - 推送不因读库失败中断
            logger.warning("avatar stream refresh failed", exc_info=True)
        try:
            events.put_nowait(
                {"type": "avatar_state.changed", "seq": seq,
                 "employee": base}
            )
        except queue.Full:
            pass

    unsubscribe = engine.subscribe(_on_change)
    with _listeners_lock:
        _listeners.add(events)
        _listener_visible[id(events)] = set(visible_ids)

    def _generate():
        try:
            yield "event: snapshot\ndata: %s\n\n" % json.dumps(
                snapshot, ensure_ascii=False
            )
            while True:
                try:
                    event = events.get(timeout=HEARTBEAT_SECONDS)
                except queue.Empty:
                    yield ": heartbeat\n\n"
                    continue
                yield "event: %s\ndata: %s\n\n" % (
                    event.get("type", "message"),
                    json.dumps(event, ensure_ascii=False),
                )
        finally:
            unsubscribe()
            with _listeners_lock:
                _listeners.discard(events)
                _listener_visible.pop(id(events), None)

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
