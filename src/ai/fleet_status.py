"""统一 Bot/任务状态台账（S3-4 巡检监督增量，定版第八节）。

现状是只有原语、没有统一视图：试用期状态在 EmployeeStore/probation、
派活与任务在 DispatchQueue/TaskLedger、例程在 RoutineStore、常驻泵
状态在 resident_pump、熔断在 ProviderHealthRegistry。本模块把它们
聚合成**一个只读视图**，供 Owner-only 网关端点与巡检消费。

铁律：**不另立事实源**——本模块不写任何存储，只读既有存储；
任一来源读失败时该节如实记 ``error`` 降级，不假装为空、更不拖垮
其余节。聚合判定（各节计数 + headline 四数）唯一权威是 TS 核心
``sidecar/src/fleet-status.ts``（双引擎单一权威，本模块旧判定已删）；
本模块是适配层：提取 typed facts（probation/ledger 状态枚举编码、
标志与计数，bot/routine/circuit 身份不进 IPC），调用核心后拼回
各节。核心不可用 fail-closed 抛错，绝不本地伪造视图。字段口径
（每个字段来自哪个存储）见 LINE-REPORT 与下方各节注释。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, List, Optional
from src.common.bool_value import parse_bool

logger = logging.getLogger(__name__)

#: 台账任务终态（与 resident_pump.TERMINAL_LEDGER 同口径）。
TERMINAL_TASK_STATES = frozenset({"completed", "failed", "cancelled"})


def _section(fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    """跑一个来源节：失败如实降级为 {"error": ...}，绝不抛给聚合面。"""
    try:
        out = fn()
        return out if isinstance(out, dict) else {"value": out}
    except Exception as exc:  # noqa: BLE001 - 单源失败只坏一节
        logger.warning("fleet_status section failed: %s", type(exc).__name__)
        return {"error": f"{type(exc).__name__}: {exc}"}


# --------------------------------------------------------------------------- #
# 各来源节（字段口径逐节注明来源存储）
# --------------------------------------------------------------------------- #


def _bots_section(employee_store: Any) -> Dict[str, Any]:
    """Bot 本体 + 试用期状态。

    来源：``EmployeeStore.export_employees()``（员工序列化全量，含
    probation 原始记录与任务计数器）+ ``probation.probation_state()``
    （把原始记录归一成状态面口径）。不构造 Employee 对象（重型）。
    """
    from src.ai.probation import probation_state

    bots: List[Dict[str, Any]] = []
    for row in employee_store.export_employees():
        if not isinstance(row, dict):
            continue
        probation = probation_state(row)
        bots.append(
            {
                "id": str(row.get("employee_id") or row.get("name") or ""),
                "name": str(row.get("name") or ""),
                "owner_account_id": str(row.get("owner_account_id") or ""),
                "probation_state": probation["state"],
                "probation_level": probation["level"],
                "approved_streak": probation["approved_streak"],
                "required_streak": probation["required_streak"],
                "pending_approvals": probation["pending_approvals"],
                "total_tasks_submitted": int(row.get("total_tasks_submitted") or 0),
                "total_tasks_completed": int(row.get("total_tasks_completed") or 0),
                "total_tasks_failed": int(row.get("total_tasks_failed") or 0),
            }
        )
    return {"bots": bots}


def _pumps_section() -> Dict[str, Any]:
    """常驻泵状态。来源：``resident_pump.get_pump_status()``（进程内
    注册表，只读状态面，S3-1 已备）。"""
    from src.ai.resident_pump import get_pump_status

    return get_pump_status()


def _queue_section(queue: Any) -> Dict[str, Any]:
    """派活队列。来源：``DispatchQueue.status()``（gateway/a2a）。"""
    return queue.status()


def _ledger_section(ledger: Any) -> Dict[str, Any]:
    """任务台账。来源：``TaskLedger.summary()``（gateway/task_ledger，
    counts + by_status + 最近迁移）。"""
    return ledger.summary()


def _routines_section(routine_store: Any, *, limit: int = 200) -> Dict[str, Any]:
    """例程。来源：``RoutineStore.list_routines()``（tasks/routines）；
    只取计数与轻量字段，不带 plan_steps 正文。"""
    rows = routine_store.list_routines(limit=limit)
    items = [
        {
            "id": str(r.get("id") or ""),
            "name": str(r.get("name") or ""),
            "enabled": parse_bool(r.get("enabled")),
            "auto_paused": parse_bool(r.get("auto_paused")),
            # bool-check-c: "false" read pending while the
            # sibling flags already went through parse_bool.
            "first_run_pending": parse_bool(r.get("first_run_pending")),
            "trigger_type": str(r.get("trigger_type") or ""),
            "action_kind": str(r.get("action_kind") or ""),
            "agent_bot": str(r.get("agent_bot") or ""),
            "next_run_at": r.get("next_run_at"),
            "last_run_at": r.get("last_run_at"),
        }
        for r in rows
        if isinstance(r, dict)
    ]
    return {"routines": items}


def _circuits_section() -> Dict[str, Any]:
    """模型通道熔断。来源：``providers.get_provider_health_registry()
    .snapshot()``（只列正在冷却/有失败记录的通道）。"""
    from src.ai.providers import get_provider_health_registry

    rows = get_provider_health_registry().snapshot()
    # Touch cooling_down here so a malformed row degrades this
    # section (the deleted count did the same), not the headline.
    for r in rows:
        bool(r.get("cooling_down"))
    return {"circuits": rows}


# --------------------------------------------------------------------------- #
# 聚合面
# --------------------------------------------------------------------------- #


def build_fleet_status(
    *,
    employee_store: Any = None,
    queue: Any = None,
    ledger: Any = None,
    routine_store: Any = None,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """聚合统一台账视图（只读）。来源可注入（测试用）；默认取进程内
    既有单例/默认存储。任一来源失败只坏一节（``error`` 字段如实记）。
    """
    if employee_store is None:
        from src.ai.employee_store import EmployeeStore

        employee_store = EmployeeStore()
    if queue is None:
        from src.gateway.a2a import DISPATCH_QUEUE

        queue = DISPATCH_QUEUE
    if ledger is None:
        from src.gateway.task_ledger import get_task_ledger

        ledger = get_task_ledger()
    if routine_store is None:
        from src.tasks.routines import get_routine_store

        routine_store = get_routine_store()

    bots = _section(lambda: _bots_section(employee_store))
    pumps = _section(_pumps_section)
    queue_view = _section(lambda: _queue_section(queue))
    ledger_view = _section(lambda: _ledger_section(ledger))
    routines = _section(lambda: _routines_section(routine_store))
    circuits = _section(_circuits_section)

    # 聚合判定唯一权威 TS 核心 fleet-status.ts（旧 Python 计数/
    # headline 判定已删）：身份不进 IPC，状态枚举编码 + typed
    # facts；降级节以 null 过界、headline 计零（旧口径）。核心
    # 不可用 fail-closed，绝不本地伪造。
    from src.dual_engine.fleet_status import (
        GLOBAL_SPACE,
        FleetStatusRefusalError,
        default_client,
    )

    def _encode(values):
        codes: Dict[Any, int] = {}
        for value in values:
            if value not in codes:
                codes[value] = len(codes)
        return codes

    bots_rows = bots.get("bots") if "error" not in bots else None
    state_codes = _encode(
        [b["probation_state"] for b in bots_rows] if bots_rows else [])
    routines_rows = (
        routines.get("routines") if "error" not in routines else None)
    circuits_rows = (
        circuits.get("circuits") if "error" not in circuits else None)
    by_status = (
        (ledger_view.get("by_status") or {})
        if "error" not in ledger_view else None)
    status_codes = _encode(list(by_status) if by_status else [])
    pump_counts = pumps.get("counts") or {}
    params = {
        "bots": (
            [{"state": state_codes[b["probation_state"]]}
             for b in bots_rows] if bots_rows is not None else None),
        "probation_code": state_codes.get("probation", -1),
        "supervised_code": state_codes.get("supervised", -1),
        "promoted_code": state_codes.get("promoted", -1),
        "routines": (
            [{"enabled": bool(r["enabled"]),
              "auto_paused": bool(r["auto_paused"]),
              "first_run_pending": bool(r["first_run_pending"])}
             for r in routines_rows]
            if routines_rows is not None else None),
        "circuits": (
            [{"cooling_down": bool(r.get("cooling_down"))}
             for r in circuits_rows]
            if circuits_rows is not None else None),
        "ledger": (
            [{"status": status_codes[k], "count": int(v)}
             for k, v in by_status.items()]
            if by_status is not None else None),
        "terminal_codes": [
            status_codes[s] for s in TERMINAL_TASK_STATES
            if s in status_codes],
        "pump_running": (
            int(pump_counts.get("running") or 0)
            if "error" not in pumps else None),
        "queue_queued": (
            int(queue_view.get("queued") or 0)
            if "error" not in queue_view else None),
    }
    try:
        judged = default_client().call("aggregate", GLOBAL_SPACE, params)
    except FleetStatusRefusalError as exc:
        raise ValueError(str(exc)) from exc
    except Exception as exc:  # core unavailable: fail closed
        raise RuntimeError(f"fleet status core unavailable: {exc}") from exc
    if judged.get("bots") is not None:
        bots.update(judged["bots"])
    if judged.get("routines") is not None:
        routines.update(judged["routines"])
    if judged.get("circuits") is not None:
        circuits.update(judged["circuits"])
    headline = {
        key: int(judged["headline"][key])
        for key in ("running_bots", "active_tasks", "queued_tasks",
                    "circuits_cooling_down")
    }
    return {
        "generated_at": float(now if now is not None else time.time()),
        "headline": headline,
        "bots": bots,
        "pumps": pumps,
        "queue": queue_view,
        "ledger": ledger_view,
        "routines": routines,
        "circuits": circuits,
    }


def build_fleet_router() -> Any:
    """FastAPI router：Owner-only 只读台账端点（网关以 _require_human
    依赖挂载，与 resident-pump 状态面同口径）。"""
    from fastapi import APIRouter

    router = APIRouter(deprecated=True)

    return router


__all__ = ["build_fleet_router", "build_fleet_status"]
