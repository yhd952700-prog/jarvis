"""事件产品面 —— 把内核事件总线的真实事件摊开给人看（只读）。

LHX-C-008 事件内核长期只有内部 publisher/subscriber（无鉴权事件
WebSocket 已删除，replace9），没有任何"人类可见"的出口。
本模块给产品 app（``src/gateway/main.py``）补上第一个诚实的只读出口：

- ``GET /v1/events?limit=50`` 返回内核总线里**真实发生**的近期事件
  （id/type/source/timestamp/scope/priority/payload 摘要）；
- ``GET /v1/events/history`` 返回**落盘的**审计历史（读审计库
  ``audit_events``），支持按主体/类型/结果/时间窗过滤。前者是内存环形缓冲
  （最多 10000 条、进程重启即丢），后者才是"上次之后发生了什么"的持久答案；
  两个出口都如实标注数据来源，避免把内存缓冲冒充成历史；
- 数据直接来自事件内核的 ``get_event_history`` —— 内核已经维护了一份内存近期
  事件缓冲（最多 10000 条），这里只是忠实地把它呈现出来，**不**另建一份可能
  与之分叉/造假的环形缓冲（任务明确允许"若内核已暴露，则复用"）；
- 人类主权闸门（``require_human_principal``）：未带令牌 → 401；
- 严格只读：本模块没有任何发布/订阅写入入口，不会伪造一条"心跳"事件来假装系统
  忙碌。
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.common.filter_value import filter_time_window, normalize_filter_text
from src.common.stream_admission import (
    ManagedStream, StreamAdmissionBusy, acquire_stream_lease)
from src.kernels.event import (
    Event, get_event_bus, stream_heartbeat_ms,
)
from .display import (
    UserReadableHTTPException,
    decorate_event,
    event_display_title,
    status_label,
)
from .policy import require_bearer_payload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/events", tags=["events"])


def _caller(payload) -> tuple[str, bool]:
    """Return ``(subject, is_L0)`` from the verified token."""
    from src.common.event_value import attribution_id, event_label
    subject = attribution_id(getattr(payload, "sub", None)) or ""
    metadata = getattr(payload, "metadata", None)
    if type(metadata) is not dict:
        metadata = {}
    return subject, event_label(metadata.get("scope")) == "L0"


def _belongs_to(event: Event, subject: str) -> bool:
    """True when an in-memory event can be attributed to ``subject``.

    Event-bus payloads are produced by kernels; a human only ever sees
    events whose payload names them as the principal (or whose source is
    their own identity). Everything else is treated as cross-subject and
    withheld unless the caller holds L0.
    """
    from src.common.event_value import attribution_id, event_label
    subject = attribution_id(subject)
    if subject is None:
        return False
    data = event.data
    if isinstance(data, dict):
        for key in ("principal", "principal_id", "subject", "user_id", "human"):
            if attribution_id(data.get(key)) == subject:
                return True
    return event_label(getattr(event, "source", None)) == subject


def _space_member_ok(event: Event, subject: str, sovereign: bool) -> bool:
    """省略 space_id 的实体成员门（十六批）：space-bound 事件非
    sovereign 调用者须本人是该 Space 成员——payload principal 是
    本人（被移出成员）不绕门；无 Space 事件沿既有归属口径。"""
    if sovereign is True:
        return True
    from src.common.event_value import attribution_id
    space_id = attribution_id(getattr(event, "space_id", None))
    if space_id is None:
        # Tampered/container space attribution never widens: only a
        # genuinely unattributed event follows the belongs-to rule.
        return getattr(event, "space_id", None) is None
    from .space_guard import entity_space_member_ok, principal_is_root
    return entity_space_member_ok(
        subject, space_id, is_root=principal_is_root(subject))


def _json_safe_judge(method: str, **facts: Any) -> dict[str, Any]:
    from src.dual_engine import (
        event_json_safe_judgement as contract,
    )

    return contract.judge(
        method, contract.GLOBAL_SPACE, facts)


def _json_safe(value: Any, _bounded: bool = False) -> Any:
    """把任意事件载荷变成 JSON 安全的表示；无法序列化时回落到 repr。

    Representation judgement sole authority is the
    TS core ``event-json-safe-judgement.ts``
    (dual282 A): identity / datetime isoformat /
    dict rebuild / sequence rebuild / JSON-
    serializable identity / repr fallback are
    decided there; the Python old judgement is
    deleted. This adapter only probes in the old
    order (is-None, scalar/datetime isinstance,
    dict isinstance, list/tuple/set isinstance,
    json.dumps attempt) and extracts typed boolean
    facts. Payload keys/values never enter IPC;
    they are refilled locally per verdict. Core
    unavailable fails closed.
    """
    if not _bounded:
        from src.common.event_value import bounded_event_payload
        value = bounded_event_payload(value)
    if value is None:
        verdict = _json_safe_judge(
            "node", phase="none", is_none=True)
    elif isinstance(value, (str, int, float, bool, datetime)):
        verdict = _json_safe_judge(
            "node", phase="scalar", is_none=False,
            is_scalar=True,
            is_datetime=isinstance(value, datetime))
    elif isinstance(value, dict):
        verdict = _json_safe_judge(
            "node", phase="dict", is_none=False,
            is_scalar=False, is_dict=True)
    elif isinstance(value, (list, tuple, set)):
        verdict = _json_safe_judge(
            "node", phase="seq", is_none=False,
            is_scalar=False, is_dict=False, is_seq=True)
    else:
        try:
            json.dumps(value)
            dumps_ok = True
        except (TypeError, ValueError):
            dumps_ok = False
        verdict = _json_safe_judge(
            "node", phase="dumps", is_none=False,
            is_scalar=False, is_dict=False, is_seq=False,
            dumps_ok=dumps_ok)
    outcome = verdict["outcome"]
    if outcome == "isoformat":
        return value.isoformat()
    if outcome == "dict":
        return {str(k): _json_safe(v, True)
                for k, v in value.items()}
    if outcome == "seq":
        return [_json_safe(v, True) for v in value]
    if outcome == "repr":
        return repr(value)
    return value


def _event_summary_text(event: Event) -> str:
    """人类可读的简短摘要，绝不声称更多信息。

    Summary-branch judgement sole authority is the
    TS core ``event-json-safe-judgement.ts``
    (dual282 A); the Python old judgement is
    deleted. This adapter only probes in the old
    order (dict isinstance + truthiness, str
    isinstance + truthiness, is-None) and extracts
    typed boolean facts. The payload never enters
    IPC; it is refilled locally per verdict. Core
    unavailable fails closed.
    """
    from src.common.event_value import bounded_event_payload
    data = bounded_event_payload(event.data)
    is_dict = isinstance(data, dict)
    dict_truthy = bool(data) if is_dict else False
    if is_dict and dict_truthy:
        verdict = _json_safe_judge(
            "summary", phase="parts", is_dict=True,
            dict_truthy=True)
    else:
        is_str = isinstance(data, str)
        str_truthy = bool(data) if is_str else False
        if is_str and str_truthy:
            facts: dict[str, Any] = {
                "phase": "text", "is_dict": is_dict,
                "is_str": True, "str_truthy": True}
            if is_dict:
                facts["dict_truthy"] = dict_truthy
            verdict = _json_safe_judge("summary", **facts)
        else:
            facts = {
                "phase": "fallback", "is_dict": is_dict,
                "is_str": is_str,
                "is_none": data is None}
            if is_dict:
                facts["dict_truthy"] = dict_truthy
            if is_str:
                facts["str_truthy"] = str_truthy
            verdict = _json_safe_judge("summary", **facts)
    outcome = verdict["outcome"]
    if outcome == "parts":
        from .audit import _redact
        from src.common.event_value import summary_text_or_empty
        safe = _redact(data)
        parts = [f"{k}={v}" for k, v in list(safe.items())[:3]]
        return summary_text_or_empty("; ".join(parts))
    if outcome == "text":
        from src.common.event_value import summary_text_or_empty
        return summary_text_or_empty(data)
    if outcome == "empty":
        return ""
    from .audit import _redact
    from src.common.event_value import summary_text_or_empty
    return summary_text_or_empty(str(_redact(_json_safe(data, True))))


def _summarize(event: Event) -> Dict[str, Any]:
    """把一个真实 Event 收缩成前端友好的只读摘要。"""
    from .audit import _redact

    from src.common.event_value import (
        attribution_id, event_label, priority_or_normal, scope_or_closed,
        timestamp_or_none,
    )
    data = event.data if type(event.data) is dict else {}
    outcome = event_label(data.get("outcome")) or event_label(data.get("status"))
    stamp = timestamp_or_none(getattr(event, "timestamp", None))
    from src.common.event_value import counter_or_zero
    seq = counter_or_zero(event.seq)
    summary = {
        "id": attribution_id(event.correlation_id) or "",
        "type": event_label(event.type) or "",
        "source": event_label(event.source) or "",
        "timestamp": stamp.isoformat() if stamp is not None else "",
        "scope": scope_or_closed(event.scope),
        "priority": priority_or_normal(event.priority),
        "company_id": attribution_id(event.company_id),
        "space_id": attribution_id(event.space_id),
        "agent_id": attribution_id(event.agent_id),
        "task_id": attribution_id(event.task_id),
        "seq": seq,
        "cursor": event_label(event.cursor) or "",
        "summary": _event_summary_text(event),
        "data": _redact(_json_safe(event.data)),
    }
    # 界面直接展示派生的标题/状态，不再把 ``type`` 里的英文枚举原样贴出来。
    summary["display_title"] = event_display_title(
        {"type": summary["type"], "outcome": outcome})
    summary["status_label"] = status_label(outcome) if outcome else "已记录"
    return summary


@router.get("")
def list_events(
    limit: int = Query(50, ge=1, le=1000),
    space_id: Optional[str] = Query(default=None, max_length=128),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """近期真实事件（只读）。

    直接复用事件内核的内存近期事件缓冲 ``get_event_history`` —— 内核已保真地记录了
    总线上的真实事件；这里只呈现，不复制、不修饰。``limit`` 取最近 N 条。

    非 ``L0`` 调用者只看到能归属到自己的事件（见 ``_belongs_to``）；拿不到
    归属的事件按跨主体处理，一律不下发。
    """
    subject, sovereign = _caller(payload)
    if space_id and not sovereign:
        # space-tighten: 带 Space 上下文先服务端验本人 membership,
        # 非成员中性 404; 事件无 space_id 归属一律不进该 Space 视图。
        from ..company_space import IsolationError, resolve_space_context
        try:
            resolve_space_context(space_id, subject)
        except IsolationError:
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该 Space"}) from None
    bus = get_event_bus()
    events = bus.get_event_history(limit=limit)
    if not sovereign:
        events = [e for e in events if _belongs_to(e, subject)
                  and _space_member_ok(e, subject, sovereign)]
    if space_id:
        from src.common.event_value import attribution_id as _aid
        events = [e for e in events
                  if _aid(e.space_id) == _aid(space_id)]
    summaries = [_summarize(e) for e in events]
    truncated = len(summaries) == limit
    return {
        "events": summaries,
        "count": len(summaries),
        "limit": limit,
        "truncated": truncated,
        "source": "event_bus_history",
        "durable": False,
        "note": "内存近期缓冲；进程重启即丢。持久历史见 /v1/events/history",
    }


@router.get("/history")
def list_persisted_event_history(
    principal: Optional[str] = Query(None, description="按主体过滤"),
    event_type: Optional[str] = Query(None, description="按事件类型过滤"),
    outcome: Optional[str] = Query(None, description="按结果过滤（success/denied/...）"),
    correlation_id: Optional[str] = Query(
        None, description="按关联 ID 过滤 —— 一次目标执行产生的全部事件"),
    since: Optional[float] = Query(None, ge=0, description="起始 Unix 时间戳（秒，含）"),
    until: Optional[float] = Query(None, ge=0, description="结束 Unix 时间戳（秒，含）"),
    limit: int = Query(100, ge=1, le=1000, description="返回条数上限"),
    reverse: bool = Query(True, description="true = 最新的在前"),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """持久事件历史（只读，来自审计库）。

    与 ``/v1/events`` 的区别：那个读内存环形缓冲，只覆盖"本进程运行期间"；
    这里读审计库 ``audit_events``，覆盖"这个部署写过的全部事件"。两个都有
    存在的理由，但只有后者能回答"昨天发生了什么"。

    读库失败时返回 503 与真实原因 —— **绝不**返回空列表，否则调用方分不清
    "没有历史"和"历史读不出来"。

    非 ``L0`` 调用者的 ``principal`` 被强制为令牌主体；显式查询别人 → 403。
    """
    from .audit import (
        _account_scope,
        _read_events,
        _unreadable_detail,
        redact_foreign_targets,
    )

    subject, sovereign = _caller(payload)
    try:
        context, tree_sovereign = _account_scope(payload)
    except HTTPException:
        # 老部署/非账号主体：沿用 L0 口径，不做额外投影。
        context, tree_sovereign = None, sovereign
    if not sovereign:
        if principal and principal != subject:
            raise HTTPException(
                status_code=403,
                detail="查看其他账号的审计事件需要管理员权限",
            )
        principal = subject

    try:
        principal = normalize_filter_text(principal)
        event_type = normalize_filter_text(event_type)
        outcome = normalize_filter_text(outcome)
        correlation_id = normalize_filter_text(correlation_id)
        since, until = filter_time_window(since, until)
        events = _read_events(
            principal=principal,
            event_type=event_type,
            outcome=outcome,
            correlation_id=correlation_id,
            since=since,
            until=until,
            limit=limit,
            reverse=reverse,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "invalid_filter", "message": str(exc)}) from exc
    except Exception as exc:  # noqa: BLE001 - 读失败必须如实说出来
        logger.warning("persisted event history query failed: %s", exc, exc_info=True)
        # 必须用 UserReadableHTTPException：网关的唯一 HTTPException 处理器会把
        # 所有 5xx 的普通字符串 detail 换成通用兜底文案（main.py 的
        # structured_http_error_handler）。审计库读不到是**可照做**的运维状态，
        # 这句话必须原样上屏，否则用户只看得到"服务端处理这个请求时遇到意外问题"。
        raise UserReadableHTTPException(
            status_code=503, detail=_unreadable_detail(exc)
        )

    if context is not None:
        events = redact_foreign_targets(events, context, tree_sovereign)
    decorated = [decorate_event(dict(event)) for event in events]
    return {
        "events": decorated,
        "count": len(decorated),
        "limit": limit,
        "truncated": len(decorated) >= limit,
        "source": "audit_store",
        "durable": True,
        "filters": {
            "principal": principal,
            "event_type": event_type,
            "outcome": outcome,
            "correlation_id": correlation_id,
            "since": since,
            "until": until,
            "limit": limit,
            "reverse": reverse,
        },
    }


def _visible(event: Event, subject: str, sovereign: bool,
             space_id: Optional[str]) -> bool:
    """Stream/list visibility: space-bound fail-closed; approval events
    only to the sovereign (approval authority), never bypassing the gate."""
    sovereign = sovereign is True
    if event.is_approval and not sovereign:
        return False
    if space_id:
        from src.common.event_value import attribution_id
        return attribution_id(event.space_id) is not None and \
            attribution_id(event.space_id) == attribution_id(space_id)
    return sovereign or (_belongs_to(event, subject)
                         and _space_member_ok(event, subject, sovereign))


def _make_stream_queue(visible, ephemeral_drop: bool):
    """Thread-free SSE queue: publishers may run on any thread, so
    enqueue hops to the loop via call_soon_threadsafe instead of
    parking one default-executor thread per stream in q.get
    (probe: 40 stream waits exhausted the default executor and
    starved unrelated to_thread work >0.5s).  Bounded 1024;
    ephemeral *.delta/*.progress drop under backpressure when
    ephemeral_drop, durable overflow flags disconnect->replay.
    Returns (queue, overflow, push)."""
    loop = asyncio.get_running_loop()
    q: "asyncio.Queue[Event]" = asyncio.Queue(maxsize=1024)
    overflow = {"hit": False}

    def _enqueue(event: Event) -> None:
        if overflow["hit"]:
            return
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            if ephemeral_drop and type(event.type) is str \
                    and event.type.endswith(
                        (".delta", ".progress")):
                return  # ephemeral: drop under backpressure
            overflow["hit"] = True  # durable: disconnect -> replay

    def _push(event: Event) -> None:
        if not visible(event):
            return
        try:
            loop.call_soon_threadsafe(_enqueue, event)
        except RuntimeError:
            return  # loop closed at shutdown; stream is gone

    return q, overflow, _push


async def _next_stream_event(q, heartbeat: float):
    """Next event or None on heartbeat timeout (ping)."""
    try:
        return await asyncio.wait_for(q.get(), heartbeat)
    except asyncio.TimeoutError:
        return None


def _acquire_stream_lease_or_503():
    """Bounded SSE admission (I/J v47): full -> 503 retryable
    before subscribing, so no subscription/queue is pinned."""
    try:
        return acquire_stream_lease()
    except StreamAdmissionBusy:
        raise HTTPException(
            status_code=503,
            detail={"code": "event_stream_busy", "retryable": True,
                    "message": "事件流连接已满，请稍后再试。"},
            headers={"Retry-After": "5"}) from None


@router.get("/stream")
async def stream_events(
    request: Request,
    space_id: Optional[str] = Query(default=None, max_length=128),
    since: Optional[str] = Query(default=None, max_length=128),
    payload=Depends(require_bearer_payload),
):
    """Live SSE over the single Event Bus (OpenMausBot stream semantics:
    `id: <stream>:<seq>` frames, Last-Event-ID/since replay, heartbeat
    ping, bounded queue — overflow closes so the client reconnects and
    replays; ephemeral *.delta/*.progress frames drop instead)."""
    from sse_starlette.sse import EventSourceResponse, ServerSentEvent

    from src.common.event_value import event_label, frame_event_name
    subject, sovereign = _caller(payload)
    if space_id and not sovereign:
        from ..company_space import IsolationError, resolve_space_context
        try:
            resolve_space_context(space_id, subject)
        except IsolationError:
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该 Space"}) from None
    bus = get_event_bus()
    cursor = since or request.headers.get("last-event-id")
    lease = _acquire_stream_lease_or_503()
    try:
        q, overflow, _push = _make_stream_queue(
            lambda event: _visible(event, subject, sovereign, space_id),
            ephemeral_drop=True)
        sub_id = bus.subscribe("*", _push, space_id=space_id,
                               approval_authority=sovereign)
    except BaseException:
        lease.release()
        raise
    heartbeat = stream_heartbeat_ms(
        os.environ.get("JARVIS_EVENT_STREAM_HEARTBEAT_MS")) / 1000.0

    cleaned = {"done": False}

    def _cleanup() -> None:
        if cleaned["done"]:
            return
        cleaned["done"] = True
        bus.unsubscribe(sub_id)
        lease.release()

    async def gen():
        try:
            replayed_through = 0
            for event in bus.replay_since(cursor):
                replayed_through = max(replayed_through, event.seq)
                if _visible(event, subject, sovereign, space_id):
                    yield ServerSentEvent(
                        data=json.dumps(_summarize(event), ensure_ascii=False),
                        event=frame_event_name(event.type),
                        id=event_label(event.cursor) or "")
            while not overflow["hit"]:
                event = await _next_stream_event(q, heartbeat)
                if event is None:
                    yield ServerSentEvent(
                        data=json.dumps({"kind": "ping"}), event="ping")
                    continue
                if event.seq <= replayed_through:
                    continue
                yield ServerSentEvent(
                    data=json.dumps(_summarize(event), ensure_ascii=False),
                    event=frame_event_name(event.type),
                    id=event_label(event.cursor) or "")
        finally:
            _cleanup()

    return EventSourceResponse(ManagedStream(gen(), _cleanup), headers={
        "cache-control": "no-cache", "x-accel-buffering": "no"})


# ---------------------------------------------------------------------- #
# Rakazo 无轮询通知信号（tier1-e）：kind-only 失效信号流。
# 机制移植自 Rakazo roster-signals（Apache-2.0，@1cf4ae33）：
# 一条长连信号流替代客户端轮询；信号只带 kind（失效哪类读），
# 不带 payload，客户端收到后按 kind 刷新对应读面；每条连接打开
# 先发 catchup 信号，重连即补齐错过的刷新。可见性与 /stream
# 完全同门（Space 成员、审批仅 sovereign、归属），信号不泄漏
# 跨 Space 存在性。前端接线归界面单一负责人线，本面先行。
# ---------------------------------------------------------------------- #
#: Prefix probe order only; the kind each prefix
#: selects lives ONLY in the TS core
#: ``signal-coalesce-judgement.ts`` (dual281 A).
_SIGNAL_KIND_PREFIXES = (
    "approval.", "workflow.approval.",
    "push.approval.", "task.", "chat.", "message.",
    "skill.", "memory.", "reminder.", "push.",
    "notification.", "employee.", "bot.", "space.",
    "company.", "model.", "preferences.", "settings.",
)


def _signal_judge(method: str, **facts: Any) -> dict[str, Any]:
    from src.dual_engine import (
        signal_coalesce_judgement as contract,
    )

    return contract.judge(
        method, contract.GLOBAL_SPACE, facts)


def signal_kind(event_type: str) -> str:
    if event_type is not None and type(event_type) is not str:
        return "events"
    if event_type and (len(event_type) > 512 or any(
            ord(c) < 32 or ord(c) == 127 for c in event_type)):
        return "events"
    return _signal_kind_text(event_type or "")


def _signal_kind_text(event_type: str) -> str:
    """Event type -> invalidation kind.

    Kind judgement sole authority is the TS core
    ``signal-coalesce-judgement.ts`` (dual281 A):
    prefix first-hit kind selection and the
    first-segment fallback validity are decided
    there; the Python old judgement is deleted.
    This adapter only probes in the old order
    (str/or, prefix startswith stopping at the
    first hit, then split/strip/all for the
    fallback head) and extracts typed facts
    (matched prefix index, head booleans). The
    event type and head text never enter IPC;
    the head is refilled locally per verdict.
    Core unavailable fails closed.
    """
    # shape judgement only in signal_kind: non-text type is
    # no signal; kind mapping for real text stays TS core.
    text = event_type
    matched_index = -1
    for index, prefix in enumerate(_SIGNAL_KIND_PREFIXES):
        if text.startswith(prefix):
            matched_index = index
            break
    verdict = _signal_judge(
        "kind", phase="prefix", matched_index=matched_index)
    if verdict["outcome"] != "probe_head":
        return str(verdict["kind"])
    head = text.split(".", 1)[0].strip()
    head_present = bool(head)
    head_valid = (
        all(c.isalnum() or c in "_-" for c in head)
        if head_present else False)
    verdict = _signal_judge(
        "kind", phase="head",
        head_present=head_present, head_valid=head_valid)
    if verdict["outcome"] == "head":
        return head
    return str(verdict["kind"])


def coalesce_signals(events) -> list:
    """Merge consecutive same (kind, space) signals;
    keep latest seq.

    Merge judgement sole authority is the TS core
    ``signal-coalesce-judgement.ts`` (dual281 A);
    the Python old judgement is deleted. This
    adapter only probes in the old order (event
    type, kind equality, then space equality only
    when the kind matched) and extracts typed
    facts (booleans). Space id and seq never
    enter IPC; they are refilled locally per
    verdict. Core unavailable fails closed.
    """
    from src.common.signal_value import event_signal_parts
    if isinstance(events, (str, bytes)) or events is None:
        return []
    try:
        iterator = iter(events)
    except TypeError:
        return []
    out: list = []
    for event in iterator:
        parts = event_signal_parts(event)
        if parts is None:
            continue
        event_type, event_space, event_seq = parts
        kind = signal_kind(event_type)
        has_prev = bool(out)
        kind_eq = (
            bool(out[-1]["kind"] == kind) if has_prev
            else False)
        verdict = _signal_judge(
            "merge", phase="kind",
            has_prev=has_prev, kind_eq=kind_eq)
        if verdict["outcome"] == "probe_space":
            space_eq = bool(
                out[-1]["space_id"] == event_space)
            verdict = _signal_judge(
                "merge", phase="space", space_eq=space_eq)
        if verdict["outcome"] == "merge":
            out[-1]["seq"] = event_seq
            out[-1]["count"] += 1
        else:
            out.append({"kind": kind,
                        "space_id": event_space,
                        "seq": event_seq, "count": 1})
    return out


@router.get("/signals/stream")
async def stream_signals(
    request: Request,
    space_id: Optional[str] = Query(default=None, max_length=128),
    payload=Depends(require_bearer_payload),
):
    """Kind-only notification signals; first frame is catchup."""
    from sse_starlette.sse import EventSourceResponse, ServerSentEvent

    subject, sovereign = _caller(payload)
    if space_id and not sovereign:
        from ..company_space import IsolationError, resolve_space_context
        try:
            resolve_space_context(space_id, subject)
        except IsolationError:
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该 Space"}) from None
    bus = get_event_bus()
    lease = _acquire_stream_lease_or_503()
    try:
        q, overflow, _push = _make_stream_queue(
            lambda event: _visible(event, subject, sovereign, space_id),
            ephemeral_drop=False)
        sub_id = bus.subscribe("*", _push, space_id=space_id,
                               approval_authority=sovereign)
    except BaseException:
        lease.release()
        raise
    heartbeat = stream_heartbeat_ms(
        os.environ.get("JARVIS_EVENT_STREAM_HEARTBEAT_MS")) / 1000.0

    cleaned = {"done": False}

    def _cleanup() -> None:
        if cleaned["done"]:
            return
        cleaned["done"] = True
        bus.unsubscribe(sub_id)
        lease.release()

    async def gen():
        try:
            yield ServerSentEvent(
                data=json.dumps({"kind": "catchup",
                                 "space_id": space_id}),
                event="signal")
            while not overflow["hit"]:
                first = await _next_stream_event(q, heartbeat)
                if first is None:
                    yield ServerSentEvent(
                        data=json.dumps({"kind": "ping"}), event="ping")
                    continue
                batch = [first]
                while True:
                    try:
                        batch.append(q.get_nowait())
                    except asyncio.QueueEmpty:
                        break
                for signal in coalesce_signals(batch):
                    yield ServerSentEvent(
                        data=json.dumps(signal, ensure_ascii=False),
                        event="signal")
        finally:
            _cleanup()

    return EventSourceResponse(ManagedStream(gen(), _cleanup), headers={
        "cache-control": "no-cache", "x-accel-buffering": "no"})
