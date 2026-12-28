"""驾驶舱遥测端点 —— console CEO Command Center 的真实数据源。

只暴露**真实**运行数据，不编造任何业务指标：

- ``GET /v1/dashboard/summary``   系统摘要（状态 / 运行时长 / provider / 会话 / 审计统计）
- ``GET /v1/dashboard/activity``  最近动态（真实审计事件）
- ``GET /v1/dashboard/analytics`` 图表数据（真实审计时序 + 真实事件分布）

设计要点（NO-FAKE）：

- 审计事件里 99% 是 kernel 内部 ``state_change``（3w+ 条），对驾驶舱是噪声，
  过滤后才是有业务含义的动态；事件确实为空时如实返回空列表，不伪造条目。
- 任何数据源异常时返回 ``*_error`` 字段并降级为空值，不用假数据填充。
"""

from __future__ import annotations

import logging
import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query

from ..common import dashboard_value as _dv
from .policy import require_bearer_payload

router = APIRouter(prefix="/v1", tags=["dashboard"])

logger = logging.getLogger(__name__)

# 进程启动时刻（运行时长基准）
_START_TIME = time.time()

# kernel 内部状态变更事件，量极大且无业务语义，驾驶舱动态里过滤掉
_NOISE_EVENT_TYPES = {"state_change"}

# 动态取样窗口：审计噪声占比 >99%，窗口必须够大才能取到有意义的事件
_ACTIVITY_WINDOW = 5000


def _uptime_seconds() -> float:
    # dashboard-check 20261227: a tampered start epoch reads 0,
    # never crashes the summary.
    return _dv.uptime_or_zero(_START_TIME, time.time())


def _provider_info() -> Dict[str, Any]:
    """当前生效的 provider（必须与 ``/v1/health`` 使用同一个权威判据）。

    这里**不能**直接读 ``AI_PROVIDER_TYPE`` 环境变量：模型配置中心里的默认
    模型优先于环境变量，真实 Ollama/OpenAI 部署会因此被错报成 ``mock``。
    ``ai_provider_status()`` 是唯一裁决处（环境变量与配置库都已合并进去）。

    dashboard-check 20261227: only the allowlisted judged
    presentation rides into HTTP (dashboard_value); container /
    secret status shapes and provider model/name never echo,
    ``simulated="false"`` never reads simulated.
    """
    from ..ai.providers import ai_provider_status, get_provider

    status: Any = None
    error = None
    try:
        status = ai_provider_status()
    except Exception as exc:  # provider 不可用时不编造，记录真实原因
        logger.warning("dashboard provider status failed: %s",
                       type(exc).__name__)
        error = "模型服务状态暂时读不到，请稍后重试。"
    model = name = None
    try:
        provider = get_provider()
        model = getattr(provider, "model", None)
        name = getattr(provider, "name", None)
    except Exception as exc:
        logger.warning("dashboard provider instance failed: %s",
                       type(exc).__name__)
        error = error or "模型服务状态暂时读不到，请稍后重试。"
    if error and not (type(status) is dict and status.get("error")):
        status = dict(status) if type(status) is dict else {}
        status.setdefault("error", error)
    return _dv.provider_presentation(status, model, name)


def _caller_scope(payload) -> tuple[Any, Optional[List[str]], str]:
    """请求者可读的主体集合（与 audit.py 的账号树口径一致）。

    * 成员：只看自己（``[自己]``）；
    * 根：整棵子树（``list(subtree)``），并把归属标在响应里；
    * 无账号节点的老部署：沿用既有口径 —— L0 不设限（``None``），其余只看自己。

    ``payload`` 不是经核验令牌（进程内直接调用 / 单元测试）时同样返回不设限：
    这条分支在 HTTP 上不可达，路由永远先经过 ``require_bearer_payload``。
    """
    try:
        sub = getattr(payload, "sub", None) if payload is not None else None
    except Exception:
        sub = None
    if _dv.token_or_none(sub) is None:
        return None, None, "all"
    from .audit import _account_scope, _scope_filter

    context, sovereign = _account_scope(payload)
    principals, mode = _scope_filter(context, sovereign, None)
    # dashboard-check: garbage scope fails closed, never "all"
    # by accident and never character-split.
    judged = _dv.principals_or_none(principals)
    if judged is None and mode != "all":
        judged = []
    # dashboard-check-b: mode is a judged vocabulary word.
    if type(mode) is not str or mode not in ("all", "self",
                                              "subtree"):
        mode = "self"
    return context, judged, mode


def _read_scope(context, principals, mode) -> Dict[str, Any]:
    """读取范围必须显式标记：根的整树视图不能与"只看自己"长得一样。"""
    try:
        is_root = context.is_root if context is not None else False
    except Exception:
        is_root = False
    return _dv.scope_presentation(is_root, principals, mode)


def recent_activity(
    limit: int = 8, principals: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """返回最近的有业务含义的审计事件（真实数据，噪声已过滤）。

    取样窗口必须足够大：审计里 ``state_change`` 噪声占 99%+（3w 条量级），
    窗口太小时最新一批可能全是噪声，过滤后得到空列表（曾导致驾驶舱动态长期空白）。

    ``principals`` 非空时只取这些主体的事件（成员=自己，根=子树），过滤在 SQL
    层完成，避免"窗口里恰好只有别人的事件"把成员的动态挤成空白。
    """
    # dashboard-check: judged limit/principals/rows -- a bare
    # string is ONE principal (never its characters), garbage
    # scope reads empty, garbage rows never crash or ride raw.
    limit = _dv.activity_limit(limit)
    principals = _dv.principals_or_none(principals)
    window = max(limit * 50, _ACTIVITY_WINDOW)
    try:
        if principals is None:
            from ..kernels.audit import audit_query

            events = audit_query(reverse=True, limit=window)
        elif not principals:
            events = []
        else:
            from .audit import _read_events

            events = _read_events(
                principals=list(principals), limit=window, reverse=True
            )
    except Exception as exc:
        logger.warning("recent_activity query failed: %s",
                       type(exc).__name__)
        return []
    return _dv.activity_rows(events, limit)


def _session_details(
    session_ids: List[str], owners: Optional[Dict[str, str]] = None
) -> List[Dict[str, Any]]:
    """会话明细：每个会话的真实对话轮次（来自持久化的 ConversationStore）。

    键必须是 ``jarvis-{principal}-{session}``（新）或 ``jarvis-{session}``（0.1.0
    旧键）。旧实现拼 ``jarvis-{sid}`` 却把「主体」漏掉，真实会话一行都命中
    不到，驾驶舱的 ``turns`` 因此恒为 0。这里按 ``chat`` 的同一套候选键取最大轮次。
    """
    try:
        from ..ai.conversation_store import get_conversation_store

        store = get_conversation_store()
    except Exception:
        return []

    try:
        from .chat import _history_principal_candidates
    except Exception:  # pragma: no cover - chat 模块异常时退回单键口径
        _history_principal_candidates = lambda principal, sid: [f"jarvis-{sid}"]  # noqa: E731

    # dashboard-check: a bare string is ONE session id (never
    # its characters); container ids/owners/turns never ride.
    owners = _dv.owners_or_empty(owners)
    details: List[Dict[str, Any]] = []
    for sid in _dv.session_ids(session_ids):
        owner = owners.get(sid)
        turns = 0
        try:
            keys = _history_principal_candidates(owner, sid)
            if type(keys) is str:
                keys = [keys]
            keys = [k for k in keys[:8]
                    if type(k) is str and len(k) <= 1024] \
                if type(keys) in (list, tuple) else []
            for key in keys:
                turns = max(
                    turns, _dv.turns_or_zero(store.get_last_turn(key)))
        except Exception:
            turns = 0
        details.append({"id": sid, "turns": turns})
    return details


def _sessions_payload(context, principals) -> Dict[str, Any]:
    """会话列表（账号作用域内）。

    * 不限（老部署 L0 / 直接调用）：沿用进程内全局视图；
    * 有作用域：按子树逐个主体取会话，并把 ``owner`` 标在明细上 —— 根的整树
      视图必须能看出"这条会话是谁的"，成员的视图则只有自己。
    """
    from .chat import list_sessions

    principals = _dv.principals_or_none(principals)
    if principals is None:
        ids = _dv.session_ids(list_sessions())
        return {"count": len(ids), "ids": ids, "detail": _session_details(ids)}

    owners: Dict[str, str] = {}
    for principal in principals:
        # known_principals 必须传全子树：否则根会把"lh1-s-member"这类新键
        # 误当成旧键（旧键无主体段），同一条会话在列表里出现第二次。
        found = list_sessions(principal=principal,
                              known_principals=principals)
        for sid in _dv.session_ids(found):
            owners.setdefault(sid, principal)
    try:
        _is_root = context.is_root if context is not None else False
        _principal = context.principal if context is not None else None
    except Exception:
        _is_root, _principal = False, None
    # dashboard-check-b: a garbage/secret principal never
    # compares or rides as identity.
    _principal = _dv.token_or_none(_principal)
    if context is not None and _is_root is not True:
        # 十六批实体成员门：space-bound 会话非 root 调用者须本人是
        # 成员——owner 本人被移出不绕门（与 chat 读面同口径，
        # space_guard.entity_space_member_ok 单权威）；无 Space
        # 会话沿账号口径不变。
        from .chat import _session_space_id
        from .space_guard import entity_space_member_ok

        owners = {
            sid: owner for sid, owner in owners.items()
            if entity_space_member_ok(
                _principal,
                _session_space_id(sid, owner, backfill=False))
        }
    ids = sorted(owners)
    detail = _session_details(ids, owners)
    for item in detail:
        owner = owners.get(item["id"])
        if owner is not None:
            item["owner"] = owner
            item["is_self"] = bool(
                _principal is not None and owner == _principal
            )
    return {"count": len(ids), "ids": ids, "detail": detail}


def _scoped_audit_stats(principals: Optional[List[str]]) -> Dict[str, Any]:
    """审计统计（账号作用域内），并显式给出每个数字的口径。

    此前三处数字互相矛盾：驾驶舱 ``total_events=24``（按主体子树过滤）、
    ``/v1/ready`` 审计检查 ``total_events=372``（全库）、事件页只显示
    业务事件（过滤 ``state_change`` 后另一套数字）。三处都是真实的，但
    同一个字段名装不同的东西，用户看到的就是"两套话"。

    现在统一为：

    * ``total_events``   全库存储事件（与 ``/v1/ready`` 的 audit_store 同口径）；
    * ``noise_events``   其中内核内部 ``state_change`` 噪声；
    * ``business_events`` 全库业务事件 = total - noise（事件页展示的就是这类）；
    * ``visible_events`` / ``visible_business_events`` 当前账号子树能看到的部分；
    * ``scope`` / ``scope_principals`` / ``definition`` 供界面逐字展示口径。

    绝对 ``db_path`` 永不出现在 HTTP 响应里。
    """
    from ..common.audit_value import (
        stats_breakdown,
        stats_count,
        stats_presentation,
        stats_principals,
    )
    from ..kernels.audit import audit_stats, get_audit_store

    # stats-check 20261227: allowlisted judged presentation only --
    # raw get_stats paths/segment/anchor/backup/identity shapes
    # never ride into HTTP, garbage counts never crash or fake.
    stats = stats_presentation(audit_stats())
    total = stats["total_events"]
    stats["definition"] = {
        "total_events": "全库存储的审计事件（与 /v1/ready 的 audit_store.total_events 同源）",
        "noise_events": "内核内部 state_change 事件（不进事件页、不进驾驶舱动态）",
        "business_events": "total_events - noise_events，即事件页可展示的业务事件",
        "visible_events": "当前账号子树可读的审计事件",
    }
    principals = stats_principals(principals)
    if principals is None:
        stats["visible_events"] = total
        stats["visible_business_events"] = stats["business_events"]
        stats["scope"] = "all"
        return stats

    def _read(conn):
        if not principals:
            return 0, {}
        placeholders = ",".join(["?"] * len(principals))
        where = f" WHERE principal_id IN ({placeholders})"
        args = tuple(principals)
        breakdown = stats_breakdown({
            f"{row[0]}:{row[1]}": row[2]
            for row in conn.execute(
                "SELECT event_type, outcome, COUNT(*) FROM audit_events"
                + where
                + " GROUP BY event_type, outcome",
                args,
            ).fetchall()
        })
        total = conn.execute(
            "SELECT COUNT(*) FROM audit_events" + where, args
        ).fetchone()[0]
        return stats_count(total), breakdown

    visible, breakdown = get_audit_store()._read_only(_read)
    visible_noise = min(visible, sum(
        count for key, count in breakdown.items()
        if key.split(":", 1)[0] == "state_change"))
    stats["visible_events"] = visible
    stats["visible_business_events"] = visible - visible_noise
    stats["scope"] = "principal_subtree"
    stats["scope_principals"] = list(principals)
    stats["breakdown"] = breakdown
    return stats


@router.get("/dashboard/summary")
def dashboard_summary(payload=Depends(require_bearer_payload)) -> Dict[str, Any]:
    """系统摘要：状态、运行时长、provider、会话、审计统计（账号作用域内）。"""
    context, principals, mode = _caller_scope(payload)
    summary: Dict[str, Any] = {
        "status": "ready",
        "uptime_seconds": _uptime_seconds(),
        "provider": _provider_info(),
        "timestamp": time.time(),
        "read_scope": _read_scope(context, principals, mode),
    }

    # 会话（真实：进程内活跃会话表 + ConversationStore 的轮次）
    try:
        summary["sessions"] = _sessions_payload(context, principals)
    except Exception as exc:
        logger.warning("dashboard sessions failed: %s", type(exc).__name__)
        summary["sessions"] = {
            "count": 0,
            "ids": [],
            "detail": [],
            "error": "活跃会话暂时读不到，请稍后重试。",
        }

    # 审计（真实：审计存储统计）— CRIT-1C：审计不可用必须如实暴露，不得伪装成 "0 条事件"
    try:
        from ..kernels.audit import audit_failure_count

        summary["audit"] = _scoped_audit_stats(principals)
    except Exception as exc:
        logger.warning("dashboard_summary audit_stats failed: %s", type(exc).__name__)
        # dashboard-check-b: failures is a judged count and
        # its own failure never crashes the summary.
        try:
            failures = _dv.count_or_none(audit_failure_count())
        except Exception:
            failures = None
        summary["audit"] = {
            "available": False,
            "error": "审计记录暂时读不到，请稍后重试。",
            "failures": failures if failures is not None else 0,
        }

    return summary


@router.get("/dashboard/activity")
def dashboard_activity(
    limit: int = Query(8, ge=1, le=100),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """最近动态：真实审计事件（已过滤 kernel state_change 噪声，账号作用域内）。"""
    context, principals, mode = _caller_scope(payload)
    items = recent_activity(limit=limit, principals=principals)
    if context is not None:
        try:
            _principal = context.principal
        except Exception:
            _principal = None
        _principal = _dv.token_or_none(_principal)
        for item in items:
            item["is_self"] = item.get("principal") is not None \
                and item.get("principal") == _principal
    return {
        "activity": items,
        "count": len(items),
        "limit": limit,
        "read_scope": _read_scope(context, principals, mode),
    }


# ---------------------------------------------------------------------------
# 分析面（时序 + 分布）—— 仅供驾驶舱图表使用
# ---------------------------------------------------------------------------
#
# 与 summary/activity 同一 NO-FAKE 约定：图表的每一点都来自审计存储的真实
# 事件。**不做**趋势外推、不做平滑填充 —— 某天没有事件就是 0，那是真实的 0，
# 不是缺失数据。审计不可用时返回 available:false + error，前端必须显示
# "数据不可用"而不是画一条假曲线。

#: 噪声事件类型排除判定在 TS 核心（dashboard-analytics.ts）：
#: kernel 内部 state_change 占比 >99%，时序只计 noise、分布排除。

#: 单次查询的事件上限来自内核（``audit_query`` 会把任何 limit 截到
#: ``_QUERY_EVENTS_MAX_ROWS`` = 10000）。这里曾经写死 200_000，于是：
#:   * ``truncated = len(events) >= 200_000`` 永远为 false；
#:   * 事件超过 1 万条时图表静默少计，且没有任何提示。
#: 现在上限直接引用内核常量，并用 ``audit_count`` 取真实条数来判定截断。


def _day_key(timestamp: float) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(timestamp))


def event_timeseries(
    days: int = 14, principals: Optional[List[str]] = None
) -> Dict[str, Any]:
    """按天统计真实审计事件（total / allowed / denied，账号作用域内）。"""
    from ..kernels.audit import _QUERY_EVENTS_MAX_ROWS, audit_count, audit_query

    # 窗口 clamp 判定唯一权威在 TS 核心（dashboard-analytics.ts，
    # IPC dashboard.analytics）；核心不可用 fail-closed 上抛，
    # 绝不本地猜窗口。日期轴构造与审计查询仍是 Python 单一真相。
    from ..dual_engine.dashboard_analytics import judge_clamp_days

    days = judge_clamp_days(days)
    # 以本地"今天"为最后一天，向前取 days 个**日历日**。
    #
    # 不能用 ``now - (days-1)*86400`` 再加 86400 秒推日期：一天不总是 86400 秒。
    # 在实行夏令时的时区（例如 US Pacific，2026-11-01 回拨一小时），跨过回拨点
    # 后 "+86400s" 会落在前一天的 23:00，于是轴上少一天、且末点变成"昨天"——
    # CI 跑在 UTC 永远看不到，用户机器在本地时区却每天都会看到。按日历日构造
    # 才是唯一定义正确的做法。
    today = date.today()
    first = today - timedelta(days=days - 1)
    axis = [first + timedelta(days=offset) for offset in range(days)]
    start = time.mktime(datetime.combine(first, datetime.min.time()).timetuple())

    principals = _dv.principals_or_none(principals)
    try:
        if principals is None:
            events = audit_query(start_time=start, limit=_QUERY_EVENTS_MAX_ROWS)
        elif not principals:
            events = []
        else:
            from .audit import _read_events

            events = _read_events(
                principals=list(principals),
                since=start,
                limit=_QUERY_EVENTS_MAX_ROWS,
            )
    except Exception as exc:
        logger.warning("event_timeseries query failed: %s",
                       type(exc).__name__)
        return {
            "available": False,
            "error": "这段时间的审计趋势暂时读不到，请稍后重试。",
            "days": [],
        }

    # 分桶聚合判定（noise/total/allowed/denied）在 TS 核心；
    # 本地只把事件形状转成 typed facts：桶下标（轴外 -1）、
    # 系统 event_type 串、outcome 串。审计载荷与主体 id 不进 IPC。
    # 预置全部日期：没有事件的日子显示 0 而不是从轴上消失（那会歪曲趋势）。
    axis_keys = [day.isoformat() for day in axis]
    bucket_index = {key: index for index, key in enumerate(axis_keys)}
    # dashboard-check: garbage/NaN/inf timestamps read bucket
    # -1, container outcomes never str()-ify toward IPC.
    event_facts = _dv.event_facts(events, bucket_index, _day_key)

    sampled = len(event_facts)
    # 真实条数用 COUNT(*) 取，而不是拿"返回条数"当总数：查询被内核截断在
    # 1 万条，超出的部分必须能被 ``truncated`` 如实标出，否则图表会静默偏低。
    try:
        if principals is None:
            actual = audit_count(start_time=start)
        elif not principals:
            actual = 0
        else:
            # dashboard-check-b: each count is judged before
            # summing; garbage reads unknown (sampled fallback),
            # never an evil-int hook or astronomical total.
            parts = [_dv.count_or_none(audit_count(
                principal_id=principal, start_time=start))
                for principal in principals]
            actual = sum(parts) if all(
                part is not None for part in parts) else None
    except Exception as exc:
        logger.warning("event_timeseries count failed: %s",
                       type(exc).__name__)
        actual = sampled
    actual = _dv.count_or_none(actual)
    if actual is None:
        actual = sampled

    from ..dual_engine.dashboard_analytics import judge_timeseries

    verdict = judge_timeseries(len(axis_keys), event_facts, sampled, actual)
    return {
        "available": True,
        "days": [
            {"date": key, **counts}
            for key, counts in zip(axis_keys, verdict["buckets"])
        ],
        "sampled_events": verdict["sampled_events"],
        "actual_events": verdict["actual_events"],
        "truncated": verdict["truncated"],
    }


def event_breakdown(principals: Optional[List[str]] = None) -> Dict[str, Any]:
    """真实事件分布（event_type × outcome），供环形图使用（账号作用域内）。"""
    principals = _dv.principals_or_none(principals)
    try:
        if principals is None:
            from ..kernels.audit import audit_stats

            from ..common.audit_value import stats_presentation

            stats = stats_presentation(audit_stats())
        else:
            stats = _scoped_audit_stats(principals)
    except Exception as exc:
        logger.warning("event_breakdown failed: %s", type(exc).__name__)
        return {
            "available": False,
            "error": "事件分布暂时读不到，请稍后重试。",
            "items": [],
        }

    # 分布判定（键拆分/噪声排除/int(count or 0)/稳定降序）在
    # TS 核心；本地只送系统键串与数值事实。核心不可用
    # fail-closed 上抛，绝不本地猜分布。
    from ..dual_engine.dashboard_analytics import judge_breakdown

    breakdown = stats.get("breakdown") if type(stats) is dict else None
    rows = list(breakdown.items()) if type(breakdown) is dict else []
    verdict = judge_breakdown(
        rows,
        stats.get("total_events") if type(stats) is dict else None,
    )
    return {
        "available": True,
        "items": verdict["items"],
        # 如实说明有多少噪声被排除，而不是让总数对不上却不说原因。
        "excluded_noise_events": verdict["excluded_noise_events"],
        "total_events": verdict["total_events"],
    }


@router.get("/dashboard/analytics")
def dashboard_analytics(
    days: int = Query(14, ge=1, le=90),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """驾驶舱图表数据源：真实审计时序 + 真实事件分布（账号作用域内）。"""
    context, principals, mode = _caller_scope(payload)
    return {
        "generated_at": time.time(),
        "read_scope": _read_scope(context, principals, mode),
        "timeseries": event_timeseries(days=days, principals=principals),
        "breakdown": event_breakdown(principals=principals),
    }
