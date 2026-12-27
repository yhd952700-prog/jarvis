"""主人汇总条只读聚合（``GET /v1/owner-summary``）。

早上打开一屏五数：待审批 / 失败 / 在跑 / 昨夜完成 / 未读。
本模块**不持有任何数据、不新建第二权威**，五个数全部复用各域
现成唯一口径：

* 待审批：``approvals.pending_approval_count``（与
  ``GET /v1/approvals/summary`` 同一查询、同一 Space 门）；
* 失败 / 在跑 / 昨夜完成：任务台账 ``TASK_LEDGER``
  （``TaskLedger.list_tasks`` 的 ``total``，owners 子树 +
  ``visible_space_ids`` 本人 membership 过滤，与 ``GET /v1/tasks``
  列表同口径，跨 Space 不泄漏计数）；
* 未读：``a2a.list_notices(principal, only_unacked=True)``
  （与 ``a2a.todo_counts`` 的 notifications_unacked 同口径；
  通知无 space_id 列，只有 owner，不另造 Space 口径）。

判定唯一权威在 TS 核心
``sidecar/src/owner-summary-judgement.ts``（dual273 A，
Paperclip MIT validator 判定形，只借形不复制）：五数
key/source 序、昨夜完成窗口（generated_at 减 86400 秒
闭区间）、逐源成功/失败判定（读不到返回 ``null`` +
``available=false`` + 固定重试文案，绝不装成 0）与总
``available``（全源可用才真）均由 TS 判定，Python 旧
判定已删除。本模块只按旧序探针五源、提取 typed facts
（generated_at 的 kind/value、逐源 ok 布尔与十进制串
计数）；viewer/principal/owners/visible Space ids 与
异常原文不进 IPC、本地回填，源查询/int 强制/日志留
Python。核心不可用 fail-closed 抛错，绝不编造汇总。

口径（界面逐字展示用，响应 ``definitions`` 同步给出）：

* 昨夜完成 = 最近 24 小时内完成：台账 ``status=completed`` 且
  ``completed_at`` 落在 ``[now-86400, now]`` 闭区间；未来完成
  时间与 ``completed_at`` 为空的行不计（不拿创建时间冒充）。
* 空数据返回真实的 0；某数据源读不到时该数返回 ``null`` 并在
  ``sources`` 标 ``available=false`` + ``error``，总标记
  ``available=false`` —— 读不到绝不装成 0（未连接/故障与没事
  必须能分清，界面不得把 null 渲染成 0）。
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends

from src.common.owner_value import (
    owner_count, owner_flag, owner_principal_or_none)

logger = logging.getLogger(__name__)

#: 昨夜完成窗口（秒）：最近 24 小时。判定值在 TS 核心，
#: 此常量仅作既有导出兼容保留。
COMPLETED_WINDOW_SECONDS = 24 * 60 * 60

_DEFINITIONS: Dict[str, str] = {
    "pending_approvals": "待审批：流程审批 pending 数，与审批汇总同口径（含 Space 门）",
    "failed_tasks": "失败：任务台账 status=failed（当前可见范围内全部，不限时间）",
    "running_tasks": "在跑：任务台账 status=running（当前可见范围内全部）",
    "completed_last_24h": "昨夜完成：任务台账 status=completed 且完成时间在最近 24 小时内",
    "unread_notifications": "未读：本人未确认通知数，与通知中心未读同口径",
}


def _no_viewer() -> None:  # pragma: no cover - 仅无鉴权依赖时兜底
    return None


def _task_count(ledger: Any, status: str, owners, visible_space_ids,
                *, completed_since: Optional[float] = None,
                completed_until: Optional[float] = None) -> int:
    result = ledger.list_tasks(
        status=status,
        owners=owners,
        visible_space_ids=visible_space_ids,
        completed_since=completed_since,
        completed_until=completed_until,
        limit=1,
        offset=0,
    )
    # total 必须是非负 int：缺失/非 int/负数/bool 都是数据源故障，
    # 抛错让上层标 null+available=false，绝不 int() 强转装成 0/3。
    # 错误中性不回吐：容器 total 的 repr（含 secret）曾骑行异常进
    # 日志（owner-check-d）；判定走 owner_count 唯一权威。
    total = owner_count(result.get("total")) \
        if isinstance(result, dict) else None
    if total is None:
        raise ValueError("task ledger total invalid")
    return total


def _generated_facts(generated_at: float) -> dict[str, Any]:
    if math.isnan(generated_at):
        return {"generated_kind": "nan", "generated_value": None}
    if math.isinf(generated_at):
        kind = "pos_inf" if generated_at > 0 else "neg_inf"
        return {"generated_kind": kind, "generated_value": None}
    return {"generated_kind": "finite",
            "generated_value": generated_at}


def _refill_float(kind: Any, value: Any) -> float:
    if kind == "pos_inf":
        return math.inf
    if kind == "neg_inf":
        return -math.inf
    if kind == "nan":
        return math.nan
    return float(value)


def owner_summary(viewer: Any = None, *, now: Optional[float] = None,
                  ledger: Any = None) -> Dict[str, Any]:
    """五数只读聚合。``viewer`` 为 GoalViewer 形状；内部调用传
    None 时沿各域既有口径不限域（HTTP 路径永远有真实 viewer，
    鉴权在路由依赖层）。``ledger`` 仅供测试注入临时台账。
    判定在 TS 核心，核心不可用 fail-closed。"""
    from src.dual_engine import owner_summary_judgement as contract

    from .ai_management import _as_viewer, _visible_scope
    from .approvals import _owners_for, pending_approval_count

    if now is None:
        generated_at = time.time()
    elif type(now) in (int, float):
        generated_at = float(now)
    else:
        # 字符串强转/容器裸崩（owner-check-d）：now 只认真数值。
        raise ValueError("owner summary now invalid")
    facts = _generated_facts(generated_at)
    from src.common.summary_value import (
        owner_summary_verdict_or_none,
        owner_window_verdict_or_none)
    window = owner_window_verdict_or_none(contract.judge(
        "summary", contract.GLOBAL_SPACE,
        {"phase": "window", **facts}), generated_at)
    if window is None:
        raise contract.OwnerSummaryContractError(
            "owner summary core refused: malformed window verdict")
    completed_since = _refill_float(
        window["completed_since_kind"],
        window["completed_since_value"])
    real = _as_viewer(viewer)
    owners = _owners_for(viewer)
    rows = []

    def _record(name: str, fn: Callable[[], int]) -> None:
        try:
            # 计数判定不强转：int() 曾把 True/3.9/-5/"7" 装成真数
            # （owner-check-d）；垃圾计数按数据源故障标 null。
            count = owner_count(fn())
            if count is None:
                raise ValueError("owner summary count invalid")
            rows.append({"ok": True, "count": str(count)})
        except Exception as exc:  # noqa: BLE001 - 读不到如实标，不装 0
            # 只留异常类型名：原文/exc_info 曾带 secret 进日志。
            logger.warning("owner summary %s failed: %s", name,
                           type(exc).__name__)
            rows.append({"ok": False, "count": None})

    _record(
        "pending_approvals",
        lambda: pending_approval_count(owners, viewer),
    )

    def _ledger() -> Any:
        if ledger is not None:
            return ledger
        from .task_ledger import get_task_ledger

        return get_task_ledger()

    def _visible_space_ids():
        from .space_guard import viewer_visible_space_ids

        return viewer_visible_space_ids(real)

    for name, status in (("failed_tasks", "failed"),
                         ("running_tasks", "running")):
        _record(
            name,
            lambda status=status: _task_count(
                _ledger(), status, owners, _visible_space_ids()),
        )
    _record(
        "completed_last_24h",
        lambda: _task_count(
            _ledger(), "completed", owners, _visible_space_ids(),
            completed_since=completed_since,
            completed_until=generated_at),
    )

    def _unread() -> int:
        from .a2a import list_notices

        principal = (owner_principal_or_none(real.principal) or ""
                     if real is not None else "")
        # 严格 owner 标记：is_root/standalone="false" 真值曾读
        # root 通知范围（owner-check-d）。
        is_root = real is not None and (
            owner_flag(real.is_root) or owner_flag(real.standalone))
        # 损坏状态在此抛错 → 上层标 null，绝不装未读 0。
        return len(list_notices(
            principal, only_unacked=True, is_root=is_root))

    _record("unread_notifications", _unread)

    verdict = owner_summary_verdict_or_none(contract.judge(
        "summary", contract.GLOBAL_SPACE,
        {"phase": "summary", "rows": rows, **facts}),
        rows, generated_at)
    if verdict is None:
        raise contract.OwnerSummaryContractError(
            "owner summary core refused: malformed verdict")
    counts: Dict[str, Optional[int]] = {}
    sources: Dict[str, Dict[str, Any]] = {}
    for row in verdict["rows"]:
        counts[row["key"]] = (
            None if row["count"] is None else int(row["count"]))
        source: dict[str, Any] = {
            "source": row["source"],
            "available": row["available"],
        }
        if row["error"] is not None:
            source["error"] = row["error"]
        sources[row["key"]] = source
    return {
        "counts": counts,
        "definitions": dict(_DEFINITIONS),
        "window": {
            "completed_hours": verdict["completed_hours"],
            "completed_since": _refill_float(
                verdict["completed_since_kind"],
                verdict["completed_since_value"]),
            "completed_until": generated_at,
        },
        "generated_at": generated_at,
        "visible_scope": _visible_scope(real),
        "available": verdict["available"],
        "sources": sources,
    }


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    """构造主人汇总路由；viewer 依赖由 main 注入 ``_goal_viewer``
    （与 approvals/tasks 同一鉴权与可见范围口径）。"""
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/owner-summary", tags=["owner-summary"])

    @router.get("")
    def get_owner_summary(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        return owner_summary(viewer)

    return router
