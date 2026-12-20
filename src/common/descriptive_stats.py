"""描述统计唯一权威单出口（委托 numpy）。

全球扩展第二十六批分片 B 真替换：此前三处手写 mean/样本方差/std/
median/z-score——``src.ai.ada`` analyze 与 detect_anomalies、
``src.evaluation.human_eval`` mean_aggregation。探针实测旧缺陷：
NaN/Inf 样本返回 NaN/Inf 污染结果、bool 当数值、字符串/None 裸
``TypeError``、异常阈值 NaN 静默无异常/负阈值全标异常、巨值求和
溢出 Inf。

现描述统计委托 numpy（BSD，锁 2.5.4，pyproject 直接声明已在位，
余弦面第十八批 B、百分位面第二十三批 B 已用）为唯一权威，本模块
只做产品契约外壳：

- 空集/单点保既有契约：summary 全零、mean/std 回 ``(0.0, 0.0)`` /
  ``(value, 0.0)``、异常检测 ``n < 2`` 或 std 为 0 回 ``[]``。
- std 为样本标准差（ddof=1），与三处旧面一致；median 为 numpy
  线性中位（偶数取两中点均值），与 ada 旧面一致。
- fail-closed：样本含非有限（NaN/Inf）、非数值（字符串/None/映射
  等，数字字符串也不收）、bool、超 float 范围巨整数，一律
  :class:`DescriptiveStatsError`；阈值须有限非负数（空集也不掩盖
  非法阈值）；结果溢出（如巨值 sum）typed error，绝不回 Inf/NaN。
- numpy 延迟导入保冷启动；缺失直接 ``ImportError``，绝不回落手写
  公式（回落即第二权威）。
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


class DescriptiveStatsError(ValueError):
    """描述统计契约非法（fail-closed）。"""


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DescriptiveStatsError(
            f"{label}不是数值：{type(value).__name__}")
    try:
        number = float(value)
    except OverflowError:
        raise DescriptiveStatsError(f"{label}超出 float 范围") from None
    if not math.isfinite(number):
        raise DescriptiveStatsError(f"{label}不是有限数：{value!r}")
    return number


def _samples(values: Iterable[Any]) -> List[float]:
    if values is None or isinstance(values, (str, bytes, dict)):
        raise DescriptiveStatsError(
            f"样本不是数值序列：{type(values).__name__}")
    try:
        return [_finite_number(v, "样本") for v in values]
    except TypeError:
        raise DescriptiveStatsError(
            f"样本不是数值序列：{type(values).__name__}") from None


def _array(samples: List[float]) -> Any:
    import numpy as np

    return np.asarray(samples, dtype=np.float64)


def _scaled(arr: Any) -> Tuple[Any, float]:
    """按最大绝对值缩放（mean/std/median 尺度齐次），巨值不溢出。

    sum 同样按缩放后求和再乘回，真溢出仍由有限性检查 fail-closed。
    """
    import numpy as np

    scale = float(np.max(np.abs(arr))) if len(arr) else 0.0
    if scale == 0.0:
        return arr, 1.0
    return arr / scale, scale


def _finite_result(value: float, label: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise DescriptiveStatsError(f"{label}结果溢出：非有限")
    return result


def descriptive_summary(values: Iterable[Any]) -> Dict[str, float]:
    """count/mean/median/std/min/max/sum；空集全零（既有契约）。

    std 为样本标准差（n-1），单点回 0.0。非法样本/结果溢出一律
    :class:`DescriptiveStatsError`；numpy 缺失抛 ``ImportError``。
    """
    samples = _samples(values)
    if not samples:
        return {"count": 0.0, "mean": 0.0, "median": 0.0, "std": 0.0,
                "min": 0.0, "max": 0.0, "sum": 0.0}
    import numpy as np

    arr = _array(samples)
    scaled, scale = _scaled(arr)
    with np.errstate(over="ignore", invalid="ignore"):
        summary = {
            "count": float(len(samples)),
            "mean": _finite_result(np.mean(scaled) * scale, "mean"),
            "median": _finite_result(np.median(scaled) * scale, "median"),
            "std": _finite_result(
                (np.std(scaled, ddof=1) if len(samples) > 1 else 0.0)
                * scale, "std"),
            "min": _finite_result(np.min(arr), "min"),
            "max": _finite_result(np.max(arr), "max"),
            "sum": _finite_result(np.sum(scaled) * scale, "sum"),
        }
    return summary


def mean_sample_std(values: Iterable[Any]) -> Tuple[float, float]:
    """(mean, 样本 std)；空集 ``(0.0, 0.0)``、单点 ``(value, 0.0)``。"""
    samples = _samples(values)
    if not samples:
        return 0.0, 0.0
    import numpy as np

    arr = _array(samples)
    scaled, scale = _scaled(arr)
    with np.errstate(over="ignore", invalid="ignore"):
        mean = _finite_result(np.mean(scaled) * scale, "mean")
        std = _finite_result(
            (np.std(scaled, ddof=1) if len(samples) > 1 else 0.0)
            * scale, "std")
    return mean, std


def zscore_outlier_indices(
    values: Iterable[Any], threshold: Any = 2.0
) -> List[int]:
    """|z| 超 ``threshold`` 的样本下标；``n < 2``/std 为 0 回 ``[]``。

    阈值须有限非负数，非法一律 :class:`DescriptiveStatsError`
    （空集也不掩盖）；非法样本同理 fail-closed，不静默无异常。
    """
    limit = _finite_number(threshold, "阈值")
    if limit < 0:
        raise DescriptiveStatsError(f"阈值不能为负：{threshold!r}")
    samples = _samples(values)
    if len(samples) < 2:
        return []
    import numpy as np

    scaled, _scale = _scaled(_array(samples))
    with np.errstate(over="ignore", invalid="ignore"):
        mean = float(np.mean(scaled))
        std = float(np.std(scaled, ddof=1))
        if std == 0:
            return []
        zscores = np.abs((scaled - mean) / std)
    return [int(i) for i in np.flatnonzero(zscores > limit)]
