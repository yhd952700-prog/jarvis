"""只读分析查询唯一出口（duckdb，MIT，嵌入式分析引擎）。

分工与唯一权威（2026-12-20 be-add2 分片 C）：

* **SQLite 用量账本是唯一真相**（``account_usage_events``）。
  duckdb 只做报表聚合：行经既有权限过滤读路径
  （``account_usage.usage_events`` 的 principal/owners/可见
  Space 交集）取得后进内存连接，聚合完即关连接，**绝不写
  账本、不落 duckdb 文件、不立第二账本**。
* Space 过滤双门：调用方作用域先过滤，duckdb SQL 内再按
  ``space_id`` 精确过滤（给了才过滤；legacy 行 space_id=''
  不进任何 Space 报表，fail-closed）。
* extra 分档：``pip install .[analytics]`` 才装 duckdb；
  未装时 ``usage_analytics`` 如实返回 ``available=False``
  + 原因，用量页其余数字不受影响，不编造分析结果。
* 未定价模型 cost=None 不按 0 冒充：只报已知部分合计 +
  ``cost_complete=False``，与用量账本同一口径。

本模块是全仓唯一 ``import duckdb`` 的地方（单出口）。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

from src.common.analytics_value import (
    analytics_result_or_none,
    analytics_rows_or_none,
    analytics_space_ok,
    analytics_space_or_none,
    analytics_error_name,
    analytics_version,
)

logger = logging.getLogger(__name__)


def _unavailable(reason: str) -> Dict[str, Any]:
    return {"engine": "duckdb", "available": False,
            "reason": reason, "calls": 0, "total_tokens": 0,
            "daily_by_model": [], "p95_total_tokens": None,
            "cost_known_part": None, "cost_complete": False}


def duckdb_status() -> Dict[str, Any]:
    """分析引擎状态（用量/设置面呈现；未装 extra 如实标）。"""
    try:
        import duckdb
    except Exception as exc:  # noqa: BLE001 - 缺失即诚实降级
        return {
            "engine": "duckdb",
            "available": False,
            "reason": f"duckdb 未安装（{analytics_error_name(exc)}）；"
                      "安装 analytics extra 后启用只读分析报表",
        }
    try:
        version = getattr(duckdb, "__version__", "")
    except Exception:  # noqa: BLE001 - hook must not crash status
        version = ""
    return {
        "engine": "duckdb",
        "available": True,
        "version": analytics_version(version),
        "note": "用量只读分析（SQLite 账本为唯一真相，duckdb 只聚合不落账）",
    }


def usage_analytics(
    rows: Sequence[Dict[str, Any]],
    *,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """对权限过滤后的用量行做 duckdb 聚合报表。

    返回日×模型矩阵、调用/token 总量、单次 token p95 与
    已知费用部分。``space_id`` 给定时 SQL 内精确过滤。
    duckdb 不可用返回 ``available=False`` 形状（不抛错、
    不拖垮用量汇总）。
    """
    status = duckdb_status()
    if not status["available"]:
        return {**status, "calls": 0, "total_tokens": 0,
                "daily_by_model": [], "p95_total_tokens": None,
                "cost_known_part": None, "cost_complete": False}
    judged_rows = analytics_rows_or_none(rows)
    if judged_rows is None or not analytics_space_ok(space_id):
        return _unavailable("分析输入形状非法")
    judged_space = analytics_space_or_none(space_id)
    import duckdb

    connection = None
    try:
        connection = duckdb.connect(":memory:")
        connection.execute(
            "CREATE TABLE usage_rows ("
            " created_at VARCHAR, model VARCHAR, actor VARCHAR,"
            " space_id VARCHAR, tokens_in BIGINT, tokens_out BIGINT,"
            " cost DOUBLE)"
        )
        if judged_rows:
            connection.executemany(
                "INSERT INTO usage_rows VALUES (?, ?, ?, ?, ?, ?, ?)",
                judged_rows,
            )
        where = ""
        params: List[Any] = []
        if judged_space is not None:
            where = " WHERE space_id = ?"
            params = [judged_space]
        totals = connection.execute(
            "SELECT COUNT(*) AS calls,"
            " COALESCE(SUM(tokens_in + tokens_out), 0) AS total_tokens,"
            " COALESCE(SUM(cost), 0.0) AS cost_known,"
            " COUNT(*) FILTER (WHERE cost IS NULL) AS unpriced,"
            " quantile_cont(tokens_in + tokens_out, 0.95) AS p95"
            f" FROM usage_rows{where}",
            params,
        ).fetchone()
        daily = connection.execute(
            "SELECT substr(created_at, 1, 10) AS date, model,"
            " COUNT(*) AS calls,"
            " SUM(tokens_in) AS tokens_in, SUM(tokens_out) AS tokens_out,"
            " SUM(tokens_in + tokens_out) AS total_tokens,"
            " SUM(cost) AS cost_known,"
            " COUNT(*) FILTER (WHERE cost IS NULL) AS unpriced"
            f" FROM usage_rows{where}"
            " GROUP BY date, model ORDER BY date, model"
            " LIMIT 10001",
            params,
        ).fetchall()
        judged = analytics_result_or_none(totals, daily)
        if judged is None:
            return _unavailable("分析结果形状非法")
        return {**status, "space_id": judged_space, **judged}
    except Exception as exc:  # noqa: BLE001 - 分析失败不拖垮用量页
        logger.warning("duckdb usage analytics failed: %s",
                       analytics_error_name(exc))
        return _unavailable(
            f"duckdb 分析查询失败（{analytics_error_name(exc)}）")
    finally:
        try:
            if connection is not None:
                connection.close()
        except Exception:  # noqa: BLE001 - 关闭失败不掩盖结果
            pass
