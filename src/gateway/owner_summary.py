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
import time
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends

logger = logging.getLogger(__name__)

#: 昨夜完成窗口（秒）：最近 24 小时。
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
    return int(result.get("total") or 0)


def owner_summary(viewer: Any = None, *, now: Optional[float] = None,
                  ledger: Any = None) -> Dict[str, Any]:
    """五数只读聚合。``viewer`` 为 GoalViewer 形状；内部调用传
    None 时沿各域既有口径不限域（HTTP 路径永远有真实 viewer，
    鉴权在路由依赖层）。``ledger`` 仅供测试注入临时台账。"""
    from .ai_management import _as_viewer, _visible_scope
    from .approvals import _owners_for, pending_approval_count

    generated_at = float(now if now is not None else time.time())
    completed_since = generated_at - COMPLETED_WINDOW_SECONDS
    real = _as_viewer(viewer)
    owners = _owners_for(viewer)
    counts: Dict[str, Optional[int]] = {}
    sources: Dict[str, Dict[str, Any]] = {}

    def _record(name: str, source: str, fn: Callable[[], int]) -> None:
        try:
            counts[name] = int(fn())
            sources[name] = {"source": source, "available": True}
        except Exception as exc:  # noqa: BLE001 - 读不到如实标，不装 0
            logger.warning("owner summary %s failed: %s", name, exc,
                           exc_info=True)
            counts[name] = None
            sources[name] = {
                "source": source,
                "available": False,
                "error": "暂时读不到，请稍后重试。",
            }

    _record(
        "pending_approvals", "workflow_approvals",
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
            name, "task_ledger",
            lambda status=status: _task_count(
                _ledger(), status, owners, _visible_space_ids()),
        )
    _record(
        "completed_last_24h", "task_ledger",
        lambda: _task_count(
            _ledger(), "completed", owners, _visible_space_ids(),
            completed_since=completed_since,
            completed_until=generated_at),
    )

    def _unread() -> int:
        from .a2a import list_notices

        principal = real.principal if real is not None else ""
        return len(list_notices(principal, only_unacked=True))

    _record("unread_notifications", "notifications", _unread)

    return {
        "counts": counts,
        "definitions": dict(_DEFINITIONS),
        "window": {
            "completed_hours": 24,
            "completed_since": completed_since,
            "completed_until": generated_at,
        },
        "generated_at": generated_at,
        "visible_scope": _visible_scope(real),
        "available": all(item["available"] for item in sources.values()),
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
