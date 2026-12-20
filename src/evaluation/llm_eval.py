"""LLM 评估面唯一权威：Opik 本地启发式指标（单机嵌入，无服务端）。

触发候选装入（2026-12-19 Hughes 令）：Opik/Langfuse 平台服务端均须
常驻集群（Opik: MySQL/Redis/ClickHouse/ZooKeeper/MinIO+Java/Python
后端；Langfuse: web/worker/Postgres/ClickHouse/Redis/S3，ee 禁），
与单机形态冲突，不装服务端。Langfuse SDK 无本地指标面（分数/数据集
须服务端），只装 SDK 即假装，不采用。Opik SDK 的启发式指标可在
本进程内计算（实测 2.5.7），故真引入该面：

* 只用指标计算，绝不实例化 Opik 客户端、不发追踪、不上报分析：
  ``track=False`` + 导入前写死 ``OPIK_TRACK_DISABLE=true`` 与
  ``OPIK_ANALYTICS_ENABLE=false``。OpenTelemetry 仍是唯一追踪权威，
  本模块不产生 span、不双写。
* 评估分数落用量单一账本（``account_usage`` 同一 SQLite 库新表
  ``llm_eval_scores``），带 ``space_id`` 作用域；读面按 Space 过滤，
  无 Space 归属的行不进任何 Space 汇总（fail-closed）。
* 凭证只给引用：本模块不收任何 API Key（本地指标不需要）。
* opik 缺失即 fail-closed 报错，绝不回落手写指标冒充。
"""
from __future__ import annotations

import os
import sqlite3
import threading
from typing import Any, Dict, List, Optional

# 必须在 import opik 之前写死：关追踪与分析上报（opik config 读 env）。
os.environ.setdefault("OPIK_TRACK_DISABLE", "true")
os.environ.setdefault("OPIK_ANALYTICS_ENABLE", "false")

#: 本地可算的启发式指标白名单（LLM-as-judge 类须模型调用，不在此面）。
SUPPORTED_METRICS = ("equals", "contains", "levenshtein", "is_json", "regex")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_eval_scores (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    space_id   TEXT NOT NULL,
    metric     TEXT NOT NULL,
    value      REAL NOT NULL,
    dataset    TEXT NOT NULL DEFAULT '',
    model      TEXT NOT NULL DEFAULT '',
    actor      TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_llm_eval_space
    ON llm_eval_scores(space_id);
"""
_lock = threading.Lock()
_initialised: Dict[str, bool] = {}


class LlmEvalError(ValueError):
    """评估入参/指标不可用（fail-closed，不编分数）。"""


def _metric_instance(metric: str, regex: Optional[str]):
    try:
        from opik.evaluation.metrics import (
            Contains,
            Equals,
            IsJson,
            LevenshteinRatio,
            RegexMatch,
        )
    except ImportError as exc:  # 缺包即报错，不回落手写
        raise LlmEvalError(f"opik 评估包不可用: {exc}") from exc
    if metric == "equals":
        return Equals(track=False)
    if metric == "contains":
        return Contains(track=False)
    if metric == "levenshtein":
        return LevenshteinRatio(track=False)
    if metric == "is_json":
        return IsJson(track=False)
    if metric == "regex":
        if not regex:
            raise LlmEvalError("regex 指标必须给 regex 模式")
        return RegexMatch(regex=regex, track=False)
    raise LlmEvalError(
        f"不支持的评估指标 {metric!r}，只认 {', '.join(SUPPORTED_METRICS)}"
    )


def score_local(
    metric: str,
    output: str,
    *,
    reference: Optional[str] = None,
    regex: Optional[str] = None,
) -> Dict[str, Any]:
    """本进程内算一个启发式评估分数（无网络、无追踪、无上报）。"""
    metric = str(metric or "").strip().lower()
    if metric not in SUPPORTED_METRICS:
        raise LlmEvalError(
            f"不支持的评估指标 {metric!r}，只认 {', '.join(SUPPORTED_METRICS)}"
        )
    if not isinstance(output, str):
        raise LlmEvalError("output 必须是字符串")
    kwargs: Dict[str, Any] = {"output": output}
    if metric in ("equals", "contains", "levenshtein"):
        if not isinstance(reference, str):
            raise LlmEvalError(f"{metric} 指标必须给 reference 字符串")
        kwargs["reference"] = reference
    instance = _metric_instance(metric, regex)
    try:
        result = instance.score(**kwargs)
    except Exception as exc:
        raise LlmEvalError(f"评估计算失败: {exc}") from exc
    value = float(result.value)
    if value != value or value in (float("inf"), float("-inf")):
        raise LlmEvalError("评估分数非有限值，拒绝落账")
    return {
        "metric": metric,
        "value": value,
        "name": str(getattr(result, "name", "") or metric),
        "reason": getattr(result, "reason", None),
        "engine": "opik-local",
    }


def _connect() -> sqlite3.Connection:
    # 单一账本：与用量行同一 SQLite 库（account_usage.db_path），
    # 不另建评估库、不双写。
    from src.gateway.account_usage import db_path

    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    if not _initialised.get(path):
        with _lock:
            if not _initialised.get(path):
                connection.executescript(_SCHEMA)
                connection.commit()
                _initialised[path] = True
    return connection


def record_score(
    *,
    space_id: str,
    metric: str,
    output: str,
    reference: Optional[str] = None,
    regex: Optional[str] = None,
    dataset: str = "",
    model: str = "",
    actor: str = "",
) -> Dict[str, Any]:
    """算分并落单一账本。space_id 必填（无归属不落账，fail-closed）。"""
    space_id = str(space_id or "").strip()
    if not space_id:
        raise LlmEvalError("space_id 必填：评估分数必须有 Space 归属")
    scored = score_local(metric, output, reference=reference, regex=regex)
    from src._time import utc_now

    created_at = utc_now().isoformat()
    connection = _connect()
    try:
        with _lock:
            cursor = connection.execute(
                "INSERT INTO llm_eval_scores "
                "(created_at, space_id, metric, value, dataset, model, actor) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    created_at,
                    space_id,
                    scored["metric"],
                    scored["value"],
                    str(dataset or "")[:128],
                    str(model or "")[:128],
                    str(actor or "")[:128],
                ),
            )
            connection.commit()
            row_id = int(cursor.lastrowid)
    finally:
        connection.close()
    return {**scored, "id": row_id, "space_id": space_id,
            "created_at": created_at}


def eval_summary(
    *,
    space_id: Optional[str] = None,
    visible_space_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """评估汇总读面（设置/用量 LLM 观测行消费）。

    Space 作用域 fail-closed：给了 space_id 只看该 Space；给了
    visible_space_ids（成员视角）只看清单内 Space，空清单即零行；
    两者都给时取交集。都不给（根/无视角）才看全部。
    """
    clauses: List[str] = []
    params: List[Any] = []
    if space_id:
        clauses.append("space_id = ?")
        params.append(str(space_id))
    if visible_space_ids is not None:
        if not visible_space_ids:
            return {"engine": "opik-local", "total": 0, "by_metric": [],
                    "space_id": space_id}
        marks = ",".join("?" for _ in visible_space_ids)
        clauses.append(f"space_id IN ({marks})")
        params.extend(str(s) for s in visible_space_ids)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    connection = _connect()
    try:
        rows = connection.execute(
            "SELECT metric, COUNT(*) AS n, AVG(value) AS avg_value, "
            "MIN(value) AS min_value, MAX(value) AS max_value "
            f"FROM llm_eval_scores{where} GROUP BY metric ORDER BY metric",
            params,
        ).fetchall()
    finally:
        connection.close()
    by_metric = [
        {
            "metric": str(row["metric"]),
            "count": int(row["n"]),
            "avg": round(float(row["avg_value"]), 6),
            "min": float(row["min_value"]),
            "max": float(row["max_value"]),
        }
        for row in rows
    ]
    return {
        "engine": "opik-local",
        "total": sum(item["count"] for item in by_metric),
        "by_metric": by_metric,
        "space_id": space_id,
    }


__all__ = [
    "SUPPORTED_METRICS",
    "LlmEvalError",
    "score_local",
    "record_score",
    "eval_summary",
]
