"""numpy 描述统计唯一权威等价/负测（全球扩展第二十六批分片 B）。

旧面三处手写 mean/样本方差/std/median/z-score：ai/ada analyze 与
detect_anomalies、evaluation/human_eval mean_aggregation。探针实测旧
缺陷：NaN/Inf 样本返回 NaN/Inf 污染结果、bool 当数值、字符串/None
裸 TypeError、异常阈值 NaN 静默无异常/负阈值全标异常、巨值求和
溢出 Inf。

新单出口 ``src.common.descriptive_stats``：描述统计归 numpy（BSD，
锁 2.5.4，pyproject 直接声明已在位，余弦/百分位面已用），外壳只做
产品契约（空集/单点既有契约、非有限/非数值/bool 样本与非法阈值
typed error fail-closed、结果溢出不回 Inf、numpy 缺失不回落手写）。
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from src.common.descriptive_stats import (
    DescriptiveStatsError,
    descriptive_summary,
    mean_sample_std,
    zscore_outlier_indices,
)

ROOT = Path(__file__).resolve().parents[1]


def _old_summary(data):
    n = len(data)
    if n == 0:
        return {"count": 0.0, "mean": 0.0, "median": 0.0, "std": 0.0,
                "min": 0.0, "max": 0.0, "sum": 0.0}
    total = sum(data)
    mean = total / n
    std = 0.0 if n == 1 else (
        sum((x - mean) ** 2 for x in data) / (n - 1)) ** 0.5
    ordered = sorted(data)
    mid = n // 2
    median = ordered[mid] if n % 2 else (ordered[mid - 1] + ordered[mid]) / 2.0
    return {"count": float(n), "mean": mean, "median": median, "std": std,
            "min": min(data), "max": max(data), "sum": total}


def _old_outliers(data, threshold=2.0):
    n = len(data)
    if n < 2:
        return []
    mean = sum(data) / n
    std = (sum((x - mean) ** 2 for x in data) / (n - 1)) ** 0.5
    if std == 0:
        return []
    return [i for i, x in enumerate(data) if abs((x - mean) / std) > threshold]


@pytest.mark.parametrize("data", [
    [], [5], [2, 4, 4, 4, 5, 5, 7, 9], [1.5, -2.5, 3.25],
    [10, 10, 10], list(range(-20, 21)),
])
def test_summary_equivalent(data):
    got, want = descriptive_summary(data), _old_summary(data)
    assert got.keys() == want.keys()
    for key in want:
        assert got[key] == pytest.approx(want[key], rel=1e-12, abs=1e-12), key
        assert isinstance(got[key], float), key


def test_summary_random_equivalent():
    rng = random.Random(20261219)
    for n in range(0, 60):
        data = [rng.uniform(-1000, 1000) for _ in range(n)]
        got, want = descriptive_summary(data), _old_summary(data)
        for key in want:
            assert got[key] == pytest.approx(
                want[key], rel=1e-9, abs=1e-9), (n, key)


@pytest.mark.parametrize("data,want", [
    ([], (0.0, 0.0)), ([7], (7.0, 0.0)), ([2.0, 4.0, 6.0], (4.0, 2.0)),
])
def test_mean_sample_std_equivalent(data, want):
    assert mean_sample_std(data) == pytest.approx(want)


@pytest.mark.parametrize("data,threshold", [
    ([1, 1, 1, 1, 1, 1, 1, 100], 2.0),
    ([1, 2, 3, 4, 5], 2.0),
    ([10, 10, 10, 10, 10, 50], 1.0),
    ([], 2.0), ([1], 2.0), ([3, 3, 3], 2.0), ([1, 2, 3], 0.0),
])
def test_outliers_equivalent(data, threshold):
    assert zscore_outlier_indices(data, threshold) == _old_outliers(
        data, threshold)


def test_callers_use_single_exit():
    from src.ai.ada import ComputeEngine
    from src.evaluation.human_eval import mean_aggregation

    stats = ComputeEngine().analyze([2, 4, 4, 4, 5, 5, 7, 9])
    assert stats["mean"] == pytest.approx(5.0)
    assert stats["median"] == pytest.approx(4.5)
    assert ComputeEngine().analyze([])["count"] == 0.0
    assert ComputeEngine().detect_anomalies([1] * 7 + [100]) == [7]
    assert mean_aggregation([2.0, 4.0, 6.0]) == pytest.approx((4.0, 2.0))
    assert mean_aggregation([]) == (0.0, 0.0)
    for rel in ("src/ai/ada.py", "src/evaluation/human_eval.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "src.common.descriptive_stats" in text or \
            "common.descriptive_stats" in text, rel
        assert "/ (n - 1)" not in text, rel


@pytest.mark.parametrize("bad", [
    None, "123", b"123", {"a": 1}, 42,
    [1, float("nan")], [1, float("inf")], [float("-inf")],
    [True, False], ["1", "2"], [None], [[1]], [10 ** 400],
])
def test_invalid_samples_fail_closed(bad):
    with pytest.raises(DescriptiveStatsError):
        descriptive_summary(bad)
    with pytest.raises(DescriptiveStatsError):
        mean_sample_std(bad)
    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices(bad)


@pytest.mark.parametrize("threshold", [
    float("nan"), float("inf"), -1, -0.5, "2", None, True,
])
def test_invalid_threshold_fail_closed(threshold):
    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices([1, 2, 100], threshold)
    # 空集也不掩盖非法阈值（配置错误必须响）
    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices([], threshold)


def test_overflow_result_fail_closed_not_inf():
    # 巨值求和溢出：旧面回 Inf，新面 typed error；mean/std 本身有限
    # 时 mean_sample_std 仍可用（不连带 sum 溢出）。
    with pytest.raises(DescriptiveStatsError):
        descriptive_summary([1e308, 1e308])
    assert mean_sample_std([1e308, 1e308]) == (1e308, 0.0)
    assert zscore_outlier_indices([1e308, 1e308, 1e308]) == []


def test_generator_input_consumed_once():
    assert descriptive_summary(iter([1, 2, 3]))["mean"] == pytest.approx(2.0)
    assert math.isfinite(descriptive_summary([1e16, 1, -1e16])["std"])
