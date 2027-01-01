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
已删除的无鉴权 WebSocket 先例（events_ws）。SSE 的 EventSource 不能设
请求头，/stream 额外允许 ?token= 兜底（与 a2a /ws/status 同口径）。

可见性：只返回调用者账号子树内可见的 Bot（与 workbench 同口径，
看不见当不存在 404）；引擎里其它账号的 agent 状态不下发。
桌面与手机订阅同一条 SSE 流、同一份快照，天然同源。

Jarvis 本体 00（mascot-jarvis00-events）：快照另带 ``jarvis`` 项
（bot_id=jarvis、avatar_id=jarvis-family-00、不可选），状态由真实
Runtime 事件驱动——引擎 ``jarvis`` 归属事件（无 Bot 聊天、语音
聆听等）与调用者可见的 chief 员工（JARVIS 总负责人，舞台上由
本体顶替）事件按注意力优先级聚合，不再恒 idle；两源都无真实
事件时与员工同口径呈 offline/no_runtime_event_yet，不冒充待命。
SSE 中本体或 chief 变化都推一条 jarvis changed，桌面/手机同源。
"""

from __future__ import annotations

import asyncio
import collections
import contextlib
import json
import logging
import queue
import threading
from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse, ServerSentEvent

from src.common.mascot_value import detail_text
from src.common.stream_admission import (
    ManagedStream, StreamAdmissionBusy, acquire_stream_lease)
from src.common.profile_value import avatar_url_or_empty
from src.avatar_state import (
    STATE_LABELS_ZH,
    AvatarState,
    full_presentation_matrix,
    presentation_for,
)
from src.avatar_state_adapters import (
    CUSTOM_AVATAR_ID,
    JARVIS_MASTER_AVATAR_ID,
    VALID_AVATAR_IDS,
    adapter_status,
    avatar_asset_url,
    ensure_adapters_attached,
    get_avatar_engine,
    get_feature_config,
)
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.common.role_value import is_chief_config
from src.workbench.store import get_workbench_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/avatar-state", tags=["avatar-state"])

#: SSE 心跳间隔秒（注释行保活，不伪造状态事件）。
HEARTBEAT_SECONDS = 15.0


def _principals(context: AccountContext) -> List[str]:
    return list(context.subtree) if context.subtree else [context.principal]


def _space_ok(context: AccountContext, bot_id: str) -> bool:
    """Space 成员门（十九批，space_guard.agent_space_member_ok
    单权威）：绑了 Space 的员工非 root 调用者须本人是成员——
    祖先借下属 owner、被移出成员 owner 本人不绕门；未绑员工沿
    子树口径，root/standalone 本地不回退。"""
    from src.gateway.space_guard import agent_space_member_ok

    return agent_space_member_ok(
        context.principal, bot_id,
        is_root=bool(context.is_root or context.standalone))


def _visible_bots(context: AccountContext,
                  bots: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [b for b in bots if _space_ok(context, str(b.get("id") or ""))]


def _employee_item(bot: Dict[str, Any]) -> Dict[str, Any]:
    """一个员工的对外状态：avatar_id + state + 中文标签 + 锁定 + seq。"""
    engine = get_avatar_engine()
    snap = engine.snapshot(str(bot["id"]))
    seq = snap.last_seq if snap.last_seq >= 0 else 0
    _raw_avatar_id = bot.get("avatar_id")
    avatar_id = _raw_avatar_id if (
        isinstance(_raw_avatar_id, str)
        and (_raw_avatar_id in VALID_AVATAR_IDS
             or _raw_avatar_id in (JARVIS_MASTER_AVATAR_ID,
                                   CUSTOM_AVATAR_ID))) else ""
    # 本体 00 只许 chief 持有：存量成员行持有 00（降级残留/按名
    # 误授）读面不冒充本体，降为未绑定走前端家族默认
    # （mascot-check 2026-12-26）。
    if avatar_id == JARVIS_MASTER_AVATAR_ID and not _is_chief_bot(bot):
        avatar_id = ""
    # chief 员工合法持有本体头像 jarvis-family-00（创建表单 _isChief
    # 写死、后端落库接受）；员工素材校验拒绝 00 可选，但呈现层绝不能
    # 因此抛错拖垮整份 snapshot/stream（fullaccept 实测全员 400）。
    # 与 _jarvis_item 同口径：00 的 asset_url 为 None。
    try:
        asset_url = avatar_asset_url(avatar_id)
    except ValueError:
        asset_url = None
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
        "name": detail_text(bot.get("name"), cap=64),
        "avatar_id": avatar_id,
        "avatar_url": avatar_url_or_empty(
            bot.get("avatar_url"), str(bot["id"])),
        "avatar_asset_url": asset_url,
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


#: Jarvis 本体在引擎/前端的固定 agent_id（无 Bot 会话与语音聆听归属）。
JARVIS_AGENT_ID = "jarvis"

#: 本体双源聚合优先级：需要 Hughes 注意的锁定态最高，执行态次之，
#: 暂停/完成/待命/离线依次降低；同级取 seq 更高（更新）的快照。
#: 只决定本体呈现哪一源的真实状态，不新造状态、不改 13 态口径。
_JARVIS_STATE_RANK = {
    AvatarState.ERROR: 90,
    AvatarState.AWAITING_APPROVAL: 85,
    AvatarState.WAITING_FOR_INPUT: 80,
    AvatarState.BLOCKED: 75,
    AvatarState.TOOL_RUNNING: 70,
    AvatarState.WORKING: 65,
    AvatarState.PLANNING: 60,
    AvatarState.THINKING: 55,
    AvatarState.LISTENING: 50,
    AvatarState.PAUSED: 40,
    AvatarState.COMPLETED: 30,
    AvatarState.IDLE: 20,
    AvatarState.OFFLINE: 10,
}


def _is_chief_bot(bot: dict[str, Any]) -> bool:
    # 角色判定唯一权威 role_value；identity 非 dict 不崩。
    return is_chief_config(bot.get("advanced_config")) \
        and bot.get("archived") not in (True, 1)


def _jarvis_item(context: AccountContext,
                 bots: list[dict[str, Any]] | None = None
                 ) -> dict[str, Any]:
    """Jarvis 本体 00 的对外状态项（与员工项同形，前端同路 apply）。

    双源：引擎 ``jarvis`` 快照 + 调用者可见 chief 员工快照（chief
    不可见时只用本体源，绝不下发不可见员工状态）。无真实事件的
    源按 offline 参与聚合；双源皆无事件呈 offline +
    detail.source=no_runtime_event_yet，与员工诚实态同口径。
    """
    engine = get_avatar_engine()
    if bots is None:
        bots = _visible_bots(
            context, get_workbench_store().list_bots(_principals(context)))
    chief = next((b for b in bots if _is_chief_bot(b)), None)
    candidates = [(JARVIS_AGENT_ID, engine.snapshot(JARVIS_AGENT_ID))]
    if chief is not None:
        candidates.append(
            (str(chief["id"]), engine.snapshot(str(chief["id"]))))

    def _effective(snap: Any) -> AvatarState:
        return AvatarState.OFFLINE if not snap.last_event_id else snap.state

    source_id, snap = max(
        candidates,
        key=lambda pair: (
            _JARVIS_STATE_RANK[_effective(pair[1])],
            pair[1].last_seq,
        ),
    )
    no_event = not snap.last_event_id
    state = AvatarState.OFFLINE if no_event else snap.state
    detail = dict(snap.detail)
    detail["source_agent_id"] = source_id
    if no_event:
        detail.setdefault("source", "no_runtime_event_yet")
    seq = snap.last_seq if snap.last_seq >= 0 else 0
    return {
        "bot_id": JARVIS_AGENT_ID,
        "agent_id": JARVIS_AGENT_ID,
        "employee_id": JARVIS_AGENT_ID,
        "name": "JARVIS",
        "avatar_id": "jarvis-family-00",
        "avatar_url": "",
        # 本体素材不走员工 avatar_asset_url（其校验拒绝 00 可选）；
        # 素材分发永久关，本体呈现由前端 rig-00/EGG 固定绑定。
        "avatar_asset_url": None,
        "state": state.value,
        "label_zh": STATE_LABELS_ZH[state],
        "label": STATE_LABELS_ZH[state],
        "locked": snap.locked and not no_event,
        "seq": seq,
        "last_seq": seq,
        "last_event_id": snap.last_event_id,
        "updated_at": snap.updated_at_iso,
        "tasks": {k: v.value for k, v in snap.tasks.items()},
        "detail": detail,
        "activity": dict(snap.activity) if snap.activity else None,
        "task_states": {
            k: v.to_dict() for k, v in snap.task_states.items()
        },
        "blocked_tasks": [dict(item) for item in snap.blocked_tasks],
        "waiting_tasks": [dict(item) for item in snap.waiting_tasks],
        "presentation": presentation_for(
            "jarvis-family-00", state, snap.activity, detail
        ),
        "is_jarvis_master": True,
        "jarvis_master_selectable": False,
        "source_agent_id": source_id,
        "chief_bot_id": str(chief["id"]) if chief is not None else None,
    }


def _snapshot_payload(context: AccountContext) -> Dict[str, Any]:
    ensure_adapters_attached()
    store = get_workbench_store()
    bots = _visible_bots(context, store.list_bots(_principals(context)))
    employees = [_employee_item(bot) for bot in bots]
    jarvis = _jarvis_item(context, bots)
    return {
        "type": "avatar_state.snapshot",
        "seq": max(
            [item["seq"] for item in employees] + [jarvis["seq"]],
            default=0,
        ),
        "employees": employees,
        "jarvis": jarvis,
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
    """单员工状态快照；不存在/不可见统一 404。jarvis=本体项。"""
    ensure_adapters_attached()
    if bot_id == JARVIS_AGENT_ID:
        item = _jarvis_item(context)
        return {"type": "avatar_state.snapshot", "seq": item["seq"],
                "employee": item, "jarvis": item}
    bot = get_workbench_store().get_bot(_principals(context), bot_id)
    if bot is None or not _space_ok(context, bot_id):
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
    """绑定/更换 avatar_id（空串回落家族默认款，custom=自定义上传头像）。

    只动 bots.avatar_id 一列，不影响聊天/记忆/任务/模型/权限。
    jarvis-family-00 只许 chief/JARVIS 本体；非法值 422；Bot 不可见 404。
    """
    # Jarvis 本体不是员工行：给本体选本体头像 00 是「不可选」422，
    # 不是「找不到」404；给本体选其它头像仍 404（本体头像恒定不可换）。
    if bot_id == JARVIS_AGENT_ID:
        if str(body.avatar_id or "").strip() == JARVIS_MASTER_AVATAR_ID:
            raise HTTPException(
                status_code=422,
                detail="jarvis-family-00 是 Jarvis 本体，不能选作员工头像")
        raise HTTPException(status_code=404, detail="找不到该内容")
    store = get_workbench_store()
    if store.get_bot(_principals(context), bot_id) is None or not _space_ok(
            context, bot_id):
        raise HTTPException(status_code=404, detail="找不到该内容")
    try:
        bot = store.set_bot_avatar_id(
            _principals(context), bot_id, body.avatar_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if bot is None:
        raise HTTPException(status_code=404, detail="找不到该内容")
    item = _employee_item(bot)
    _publish_avatar_change(item)
    return {"employee": item, "avatar_id": bot.get("avatar_id") or ""}


# ---------------------------------------------------------------------------
# SSE 推送：引擎订阅 + avatar 变更广播，同一条流给桌面与手机
# ---------------------------------------------------------------------------

class _AvatarStreamQueue:
    """Thread-free bounded SSE queue (I/J v44).

    The generator used ``asyncio.to_thread(events.get, ...)``, parking
    one default-executor thread per stream for up to the heartbeat
    (probe: 40 stream waits exhausted the executor and starved
    unrelated ``to_thread`` work >0.5s, same class as events v43).
    Publishers run on engine/endpoint threads before the generator's
    loop is known, so items buffer in a bounded deque; the consumer
    binds its loop on first ``get`` and publishers wake it via
    ``call_soon_threadsafe``.  Full drops the copy, as before.
    """

    def __init__(self, maxsize: int = 100) -> None:
        self._maxsize = maxsize
        self._items: collections.deque[dict[str, Any]] = (
            collections.deque())
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._ready: asyncio.Event | None = None

    def put_nowait(self, item: dict[str, Any]) -> None:
        with self._lock:
            if len(self._items) >= self._maxsize:
                raise queue.Full
            self._items.append(item)
            loop, ready = self._loop, self._ready
        if loop is not None and ready is not None:
            # loop closed at shutdown; stream is gone
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(ready.set)

    async def get(self, timeout: float) -> dict[str, Any]:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while True:
            with self._lock:
                if self._loop is not loop:
                    self._loop = loop
                    self._ready = asyncio.Event()
                ready = self._ready
                if self._items:
                    item = self._items.popleft()
                    if not self._items:
                        ready.clear()
                    return item
                ready.clear()
            # A wake scheduled before the last item was consumed can
            # fire on an empty deque; re-wait within the deadline.
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise TimeoutError
            await asyncio.wait_for(ready.wait(), remaining)


_listeners_lock = threading.Lock()
_listeners: set[_AvatarStreamQueue] = set()
_listener_visible: Dict[int, Set[str]] = {}


def _publish_avatar_change(item: Dict[str, Any]) -> None:
    # queue-check d: garbage item/listener never crashes the
    # publisher; identity/seq judged in queue_value sole
    # authority, only real queues receive, evil put_nowait
    # drops that listener's copy only.
    from src.common.queue_value import (
        judged_queue_count, judged_queue_identity)

    if type(item) is not dict:
        return
    bot_id = judged_queue_identity(item.get("bot_id"))
    if not bot_id or type(item.get("seq")) is not int:
        return
    event = {"type": "avatar.changed", "employee": item,
             "seq": judged_queue_count(item.get("seq"))}
    with _listeners_lock:
        targets = []
        for q in list(_listeners):
            if not isinstance(q, _AvatarStreamQueue):
                continue
            visible = _listener_visible.get(id(q))
            if isinstance(visible, (set, frozenset)) \
                    and bot_id in visible:
                targets.append(q)
    for q in targets:
        try:
            q.put_nowait(event)
        except Exception:  # noqa: BLE001 - Full/evil: drop copy
            pass


def _stream_context(request: Request) -> AccountContext:
    """SSE 鉴权：先走请求头令牌，无头时允许 ?token= 兜底。

    两条路都过 policy.require_bearer_payload 唯一校验 +
    require_account_principal，无令牌/假令牌一律 401。
    """
    from src.common.token_value import bearer_token_or_none
    from src.gateway.policy import require_bearer_payload

    query_token = str(request.query_params.get("token") or "").strip()
    authorization = request.headers.get("authorization")
    # Garbage Authorization must not shadow the ?token= fallback
    # (bearer-check-d, same fall-through as policy extract).
    if bearer_token_or_none(authorization) is None and query_token:
        authorization = "Bearer %s" % query_token
    payload = require_bearer_payload(
        request.headers.get("x-jarvis-token"),
        request.headers.get("x-liuhao-token"),
        authorization,
    )
    return require_account_principal(payload=payload)


@router.get("/stream")
def stream_avatar_state(
    request: Request,
    since_seq: Optional[int] = Query(default=None, ge=0),
) -> EventSourceResponse:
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
    visible_ids.add(JARVIS_AGENT_ID)
    avatar_by_bot = {
        item["bot_id"]: item for item in snapshot["employees"]
    }
    # chief 身份可能在连接期间变更（晋升/降级）：每次员工事件以库
    # 为准复核，chief 变化同步驱动本体项，不靠首帧缓存猜。
    chief_ids = {
        snapshot["jarvis"]["chief_bot_id"]
    } if snapshot["jarvis"].get("chief_bot_id") else set()

    events = _AvatarStreamQueue(maxsize=100)
    engine = get_avatar_engine()

    def _push(item: dict[str, Any]) -> None:
        with contextlib.suppress(queue.Full):
            events.put_nowait(
                {"type": "avatar_state.changed", "seq": item["seq"],
                 "employee": item}
            )

    def _push_jarvis() -> None:
        try:
            _push(_jarvis_item(context))
        except Exception:  # noqa: BLE001 - 本体推送失败不中断员工流
            logger.warning("jarvis stream push failed", exc_info=True)

    def _on_change(snap: Any, event: Any) -> None:
        if snap.agent_id == JARVIS_AGENT_ID:
            _push_jarvis()
            return
        if snap.agent_id not in visible_ids:
            # 连接后新建的员工不在首帧可见集：按当前可见性复核，
            # 可见才纳入推送（否则新员工状态变化永远推不到已开 UI）。
            try:
                bot = get_workbench_store().get_bot(
                    _principals(context), snap.agent_id)
            except Exception:  # noqa: BLE001
                bot = None
            if bot is None or not _space_ok(context, snap.agent_id):
                return
            visible_ids.add(snap.agent_id)
            avatar_by_bot[snap.agent_id] = _employee_item(bot)
            # 同步 avatar.changed 广播可见集，新员工换头像也推得到。
            with _listeners_lock:
                _listener_visible.setdefault(id(events), set()).add(
                    snap.agent_id)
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
        bot = None
        try:
            bot = get_workbench_store().get_bot(
                _principals(context), snap.agent_id
            )
            if bot is not None and not _space_ok(context, snap.agent_id):
                # 连接期间被移出 Space：立即停止推送该员工并清可见集。
                visible_ids.discard(snap.agent_id)
                avatar_by_bot.pop(snap.agent_id, None)
                with _listeners_lock:
                    _listener_visible.get(id(events), set()).discard(
                        snap.agent_id)
                if snap.agent_id in chief_ids:
                    chief_ids.clear()
                    _push_jarvis()
                return
            if bot is not None:
                base = _employee_item(bot)
                avatar_by_bot[snap.agent_id] = base
        except Exception:  # noqa: BLE001 - 推送不因读库失败中断
            logger.warning("avatar stream refresh failed", exc_info=True)
        _push(base)
        # chief 员工（JARVIS 总负责人）状态即本体状态源之一：其
        # 变化（或 chief 身份刚变更）同步推本体项，舞台 00 随之动；
        # 普通员工变化不推本体，不冒充本体在忙。
        was_chief = snap.agent_id in chief_ids
        is_chief = bot is not None and _is_chief_bot(bot)
        if is_chief:
            chief_ids.clear()
            chief_ids.add(snap.agent_id)
        elif was_chief:
            chief_ids.discard(snap.agent_id)
        if was_chief or is_chief:
            _push_jarvis()

    # Bounded SSE admission (I/J v47), shared with event/signal
    # streams: full -> 503 retryable before subscribing.
    try:
        lease = acquire_stream_lease()
    except StreamAdmissionBusy:
        raise HTTPException(
            status_code=503,
            detail={"code": "avatar_stream_busy", "retryable": True,
                    "message": "头像状态流连接已满，请稍后再试。"},
            headers={"Retry-After": "5"}) from None
    try:
        unsubscribe = engine.subscribe(_on_change)
        with _listeners_lock:
            _listeners.add(events)
            _listener_visible[id(events)] = set(visible_ids)
    except BaseException:
        lease.release()
        raise

    cleaned = {"done": False}

    def _cleanup() -> None:
        if cleaned["done"]:
            return
        cleaned["done"] = True
        unsubscribe()
        with _listeners_lock:
            _listeners.discard(events)
            _listener_visible.pop(id(events), None)
        lease.release()

    async def _generate():
        # 帧/心跳/断连层 sse-starlette（BSD-3）：sep="\n" 保旧帧
        # 字节形状；心跳由 ping 发 ``: heartbeat`` 注释帧（与旧
        # 手写心跳同形）；断连取消本生成器，finally 退订。
        try:
            yield {
                "event": "snapshot",
                "data": json.dumps(snapshot, ensure_ascii=False),
            }
            while True:
                try:
                    event = await events.get(HEARTBEAT_SECONDS)
                except TimeoutError:
                    continue
                yield {
                    "event": event.get("type", "message"),
                    "data": json.dumps(event, ensure_ascii=False),
                }
        finally:
            _cleanup()

    return EventSourceResponse(
        ManagedStream(_generate(), _cleanup),
        sep="\n",
        ping=HEARTBEAT_SECONDS,
        ping_message_factory=lambda: ServerSentEvent(
            comment="heartbeat", sep="\n"
        ),
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
