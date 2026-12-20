"""描述统计唯一权威单出口（TS 双引擎核心判定）。

全球扩展第二十六批分片 B 真替换：此前三处手写 mean/样本方差/std/
median/z-score——``src.ai.ada`` analyze 与 detect_anomalies、
``src.evaluation.human_eval`` mean_aggregation。探针实测旧缺陷：
NaN/Inf 样本返回 NaN/Inf 污染结果、bool 当数值、字符串/None 裸
``TypeError``、异常阈值 NaN 静默无异常/负阈值全标异常、巨值求和
溢出 Inf。

判定唯一权威现为 TS 核心 ``sidecar/src/descriptive-stats.ts``
（双引擎第二十五批 A 真移植，判定形态 Paperclip MIT
validators）：summary 全零空集契约、样本标准差（ddof=1）、线性
中位（偶数取两中点均值）、按最大绝对值缩放防巨值溢出、结果溢出
typed error、z-score 异常下标（``n < 2`` 或 std 为 0 回 ``[]``）。
本模块只做事实提取与适配：样本/阈值编码为 typed facts 进 IPC
（字符串样本只送类型名，不送内容），Python 判定（含 numpy
mean/median/std）已删。

fail-closed：样本含非有限/非数值/bool/超 float 范围巨整数、阈值
非有限非负数，一律 :class:`DescriptiveStatsError`（核心拒绝文案
逐字保留）；核心不可用上抛，绝不本地编造统计、绝不回落手写
公式。
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Tuple

__all__ = [
    "DescriptiveStatsError",
    "descriptive_summary",
    "mean_sample_std",
    "zscore_outlier_indices",
]

_SAFE_INT = 2**53 - 1


class DescriptiveStatsError(ValueError):
    """描述统计契约非法（fail-closed）。"""


def _element_fact(value: Any) -> Dict[str, Any]:
    """事实提取（非判定）：单数值编码，只送类型/数值，不送内容。"""
    if isinstance(value, bool):
        return {"t": "bool"}
    if isinstance(value, int):
        if abs(value) <= _SAFE_INT:
            return {"t": "number", "v": value, "repr": repr(value)}
        return {"t": "bigint", "text": str(value), "repr": repr(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {"t": "number", "v": value, "repr": repr(value)}
        return {"t": "nonfinite", "repr": repr(value)}
    if value is None:
        return {"t": "none"}
    if isinstance(value, str):
        return {"t": "str"}
    if isinstance(value, list):
        return {"t": "list"}
    if isinstance(value, dict):
        return {"t": "dict"}
    return {"t": "other", "type": type(value).__name__}


def _values_facts(values: Any) -> Dict[str, Any]:
    """事实提取（非判定）：序列形态 + 逐样本编码。"""
    if values is None:
        return {"values_kind": "none"}
    if isinstance(values, str):
        return {"values_kind": "str"}
    if isinstance(values, bytes):
        return {"values_kind": "bytes"}
    if isinstance(values, dict):
        return {"values_kind": "dict"}
    try:
        samples = [_element_fact(v) for v in values]
    except TypeError:
        return {
            "values_kind": "other",
            "values_type": type(values).__name__,
        }
    return {"values_kind": "sequence", "values": samples}


def _call(method: str, params: Dict[str, Any]) -> Dict[str, Any]:
    from src.dual_engine.descriptive_stats import (
        GLOBAL_SPACE,
        DescriptiveStatsRefusalError,
        default_client,
    )

    try:
        return default_client().call(method, GLOBAL_SPACE, params)
    except DescriptiveStatsRefusalError as exc:
        if exc.reason == "stats_invalid":
            raise DescriptiveStatsError(str(exc)) from exc
        raise


def descriptive_summary(values: Iterable[Any]) -> Dict[str, float]:
    """count/mean/median/std/min/max/sum；空集全零（既有契约）。

    std 为样本标准差（n-1），单点回 0.0。判定唯一权威是 TS 核心
    ``sidecar/src/descriptive-stats.ts``；本函数只提取事实与适配
    结果。非法样本/结果溢出一律 :class:`DescriptiveStatsError`；
    核心不可用上抛（fail-closed），绝不编造统计。
    """
    result = _call("summary", _values_facts(values))
    return {
        "count": float(result["count"]),
        "mean": float(result["mean"]),
        "median": float(result["median"]),
        "std": float(result["std"]),
        "min": float(result["min"]),
        "max": float(result["max"]),
        "sum": float(result["sum"]),
    }


def mean_sample_std(values: Iterable[Any]) -> Tuple[float, float]:
    """(mean, 样本 std)；空集 ``(0.0, 0.0)``、单点 ``(value, 0.0)``。"""
    result = _call("mean_std", _values_facts(values))
    return float(result["mean"]), float(result["std"])


def zscore_outlier_indices(
    values: Iterable[Any], threshold: Any = 2.0
) -> List[int]:
    """|z| 超 ``threshold`` 的样本下标；``n < 2``/std 为 0 回 ``[]``。

    阈值须有限非负数，非法一律 :class:`DescriptiveStatsError`
    （空集也不掩盖，核心先判阈值）；非法样本同理 fail-closed，
    不静默无异常。
    """
    params: Dict[str, Any] = {"threshold": _element_fact(threshold)}
    params.update(_values_facts(values))
    result = _call("outliers", params)
    return [int(i) for i in result["indices"]]
