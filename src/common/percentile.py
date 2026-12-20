"""百分位唯一权威单出口（委托 numpy ``percentile``）。

全球扩展第二十三批分片 B 真替换：此前四处手写百分位、语义各异——
``src.observability.metrics`` 延迟摘要内嵌 ``int(p*n)`` 索引与模块级
``_percentile`` round 最近秩、``src.evaluation.metrics`` 线性插值、
``src.pipelines.aggregation`` nearest-rank ceil。探针 brute force
（n=1..59、四面各自百分位集）实测四面与 numpy method
higher/nearest/linear/inverted_cdf 逐一零失配，故等价迁移不改数值
契约，只删手写实现。旧缺陷：NaN 样本返回 NaN 污染指标、Inf 直通
p99、字符串样本 ``TypeError`` 崩、evaluation 百分位 110
``IndexError`` / -10 静默编造、pipelines 150/-5 静默钳制、quantile
NaN 裸 ``ValueError``。

现百分位计算委托 numpy（BSD，锁 2.5.4，pyproject 直接声明已在位，
第十八批余弦面已用 ``src.common.cosine``）为唯一权威，本模块只做
产品契约外壳：

- ``method`` 白名单只收四面在用的 higher/nearest/linear/
  inverted_cdf，语义即 numpy 同名 method，不另造口径。
- 空集回 0.0（四面既有契约）；百分位须 0-100 有限数，空集也不
  掩盖非法百分位/未知 method（配置错误必须响）。
- fail-closed：样本含非有限（NaN/Inf）、非数值（字符串/None/
  映射等，数字字符串也不收）、bool、超 float 范围巨整数，一律
  :class:`PercentileError`，绝不编造、钳制或静默丢弃样本。
- numpy 延迟导入保冷启动；缺失直接 ``ImportError``，绝不回落手写
  公式（回落即第二权威）。
"""

from __future__ import annotations

import math
from typing import Any, Iterable

__all__ = ["PercentileError", "percentile"]

_METHODS = frozenset({"linear", "higher", "nearest", "inverted_cdf"})


class PercentileError(ValueError):
    """百分位契约非法（fail-closed）。"""


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PercentileError(f"{label}不是数值：{type(value).__name__}")
    try:
        number = float(value)
    except OverflowError:
        raise PercentileError(f"{label}超出 float 范围") from None
    if not math.isfinite(number):
        raise PercentileError(f"{label}不是有限数：{value!r}")
    return number


def percentile(
    values: Iterable[Any], percent: Any, *, method: str = "linear"
) -> float:
    """``values`` 的 ``percent``（0-100）百分位；空集回 0.0。

    ``method`` 为 numpy 同名插值/取秩语义（白名单四种，见模块
    docstring）。非法百分位、未知 method、非有限/非数值样本一律
    :class:`PercentileError`；numpy 缺失抛 ``ImportError`` 不回落。
    """
    if method not in _METHODS:
        raise PercentileError(f"未知百分位 method：{method!r}")
    pct = _finite_number(percent, "百分位")
    if not 0.0 <= pct <= 100.0:
        raise PercentileError(f"百分位超出 0-100：{percent!r}")
    if values is None or isinstance(values, (str, bytes, dict)):
        raise PercentileError(f"样本不是数值序列：{type(values).__name__}")
    try:
        samples = [_finite_number(v, "样本") for v in values]
    except TypeError:
        raise PercentileError(
            f"样本不是数值序列：{type(values).__name__}"
        ) from None
    if not samples:
        return 0.0

    import numpy as np

    result = float(np.percentile(samples, pct, method=method))
    if not math.isfinite(result):  # 有限样本的百分位恒有限，防御性核
        raise PercentileError("百分位结果非有限")
    return result
