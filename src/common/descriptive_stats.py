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

from typing import Any, Dict, Iterable, List, Tuple

__all__ = [
    "DescriptiveStatsError",
    "descriptive_summary",
    "mean_sample_std",
    "zscore_outlier_indices",
]


class DescriptiveStatsError(ValueError):
    """描述统计契约非法（fail-closed）。"""


def numeric_element_fact(value: Any, *, include_repr: bool = True) -> Dict[str, Any]:
    """Numeric sample fact: series_value sole authority
    (series-check 20261227 exact-type/bounded judgement)."""
    from src.common.series_value import series_element_fact
    return series_element_fact(value, include_repr=include_repr)


def numeric_values_facts(values: Any, *, include_repr: bool = True):
    """Bounded series walk or None (evil/over-cap); the caller
    refuses neutrally, raw errors never propagate."""
    from src.common.series_value import series_values_facts_or_none
    return series_values_facts_or_none(
        values, include_repr=include_repr)


_element_fact = numeric_element_fact
_values_facts = numeric_values_facts


def _facts_or_raise(values: Any) -> Dict[str, Any]:
    facts = _values_facts(values)
    if facts is None:
        raise DescriptiveStatsError("样本序列不合法或超上限")
    return facts


def _staged_count(facts: Dict[str, Any]):
    values = facts.get("values")
    return len(values) if type(values) is list else None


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
    facts = _facts_or_raise(values)
    result = _call("summary", facts)
    from src.common.series_value import series_summary_verdict_or_none
    judged = series_summary_verdict_or_none(
        result, _staged_count(facts))
    if judged is None:
        raise DescriptiveStatsError("描述统计结果不合法")
    return judged


def mean_sample_std(values: Iterable[Any]) -> Tuple[float, float]:
    """(mean, 样本 std)；空集 ``(0.0, 0.0)``、单点 ``(value, 0.0)``。"""
    facts = _facts_or_raise(values)
    result = _call("mean_std", facts)
    from src.common.series_value import (
        series_mean_std_verdict_or_none)
    judged = series_mean_std_verdict_or_none(
        result, _staged_count(facts))
    if judged is None:
        raise DescriptiveStatsError("描述统计结果不合法")
    return judged


def zscore_outlier_indices(
    values: Iterable[Any], threshold: Any = 2.0
) -> List[int]:
    """|z| 超 ``threshold`` 的样本下标；``n < 2``/std 为 0 回 ``[]``。

    阈值须有限非负数，非法一律 :class:`DescriptiveStatsError`
    （空集也不掩盖，核心先判阈值）；非法样本同理 fail-closed，
    不静默无异常。
    """
    facts = _facts_or_raise(values)
    params: Dict[str, Any] = {"threshold": _element_fact(threshold)}
    params.update(facts)
    result = _call("outliers", params)
    from src.common.series_value import series_indices_verdict_or_none
    judged = series_indices_verdict_or_none(
        result, _staged_count(facts))
    if judged is None:
        raise DescriptiveStatsError("描述统计结果不合法")
    return judged
