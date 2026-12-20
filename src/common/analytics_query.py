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

logger = logging.getLogger(__name__)


def duckdb_status() -> Dict[str, Any]:
    """分析引擎状态（用量/设置面呈现；未装 extra 如实标）。"""
    try:
        import duckdb
    except Exception as exc:  # noqa: BLE001 - 缺失即诚实降级
        return {
            "engine": "duckdb",
            "available": False,
            "reason": f"duckdb 未安装（{type(exc).__name__}: {exc}）；"
                      "安装 analytics extra 后启用只读分析报表",
        }
    return {
        "engine": "duckdb",
        "available": True,
        "version": str(getattr(duckdb, "__version__", "") or ""),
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
    import duckdb

    connection = duckdb.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE usage_rows ("
            " created_at VARCHAR, model VARCHAR, actor VARCHAR,"
            " space_id VARCHAR, tokens_in BIGINT, tokens_out BIGINT,"
            " cost DOUBLE)"
        )
        if rows:
            connection.executemany(
                "INSERT INTO usage_rows VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        str(row.get("created_at") or ""),
                        str(row.get("model") or ""),
                        str(row.get("actor") or ""),
                        str(row.get("space_id") or ""),
                        int(row.get("tokens_in") or 0),
                        int(row.get("tokens_out") or 0),
                        (None if row.get("cost") is None
                         else float(row["cost"])),
                    )
                    for row in rows
                ],
            )
        where = ""
        params: List[Any] = []
        if space_id is not None:
            where = " WHERE space_id = ?"
            params = [str(space_id)]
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
            " GROUP BY date, model ORDER BY date, model",
            params,
        ).fetchall()
        return {
            **status,
            "space_id": space_id,
            "calls": int(totals[0] or 0),
            "total_tokens": int(totals[1] or 0),
            "cost_known_part": round(float(totals[2] or 0.0), 6),
            "cost_complete": int(totals[3] or 0) == 0,
            "p95_total_tokens": (
                None if totals[4] is None else float(totals[4])),
            "daily_by_model": [
                {
                    "date": str(row[0] or ""),
                    "model": str(row[1] or ""),
                    "calls": int(row[2] or 0),
                    "tokens_in": int(row[3] or 0),
                    "tokens_out": int(row[4] or 0),
                    "total_tokens": int(row[5] or 0),
                    "cost_known_part": (
                        None if row[6] is None
                        else round(float(row[6]), 6)),
                    "cost_complete": int(row[7] or 0) == 0,
                }
                for row in daily
            ],
        }
    except Exception as exc:  # noqa: BLE001 - 分析失败不拖垮用量页
        logger.warning("duckdb usage analytics failed: %s", exc)
        return {
            "engine": "duckdb",
            "available": False,
            "reason": f"duckdb 分析查询失败（{type(exc).__name__}: {exc}）",
            "calls": 0, "total_tokens": 0, "daily_by_model": [],
            "p95_total_tokens": None, "cost_known_part": None,
            "cost_complete": False,
        }
    finally:
        connection.close()
