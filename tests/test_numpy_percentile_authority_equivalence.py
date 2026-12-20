"""numpy 百分位唯一权威等价/负测（全球扩展第二十三批分片 B）。

旧面四处手写百分位、语义各异：observability/metrics 延迟摘要内嵌
``int(p*n)`` 索引、模块级 ``_percentile`` round 最近秩、evaluation/
metrics 线性插值、pipelines/aggregation nearest-rank ceil。探针 brute
force（n=1..59、四面各自百分位集）实测四面与 numpy method
higher/nearest/linear/inverted_cdf 逐一零失配，故等价迁移不改数值
契约。旧缺陷：NaN 样本返回 NaN 污染指标、Inf 直通 p99、字符串样本
TypeError 崩、evaluation 百分位 110 IndexError / -10 静默编造、
pipelines 150/-5 静默钳制、quantile NaN 裸 ValueError。

新单出口 ``src.common.percentile``：百分位计算归 numpy（BSD，锁
2.5.4，pyproject 直接声明已在位，第十八批余弦面已用），外壳只做
产品契约（空集回 0.0、百分位 0-100 与 method 白名单、非有限/非
数值/bool 样本 typed error 不编造、numpy 缺失不回落手写）。
"""

from __future__ import annotations

import math
import sys

import pytest

from src.common.percentile import PercentileError, percentile


# ---------------------------------------------------------------------------
# 等价：四套旧公式为基准（合法有限数值、合法百分位）
# ---------------------------------------------------------------------------

def _old_latency(samples, p):
    ordered = sorted(samples)
    index = min(len(ordered) - 1, max(0, int(p * len(ordered))))
    return float(ordered[index])


def _old_observability(values, q):
    if not values:
        return 0.0
    ordered = sorted(values)
    if q <= 0.0:
        return float(ordered[0])
    if q >= 1.0:
        return float(ordered[-1])
    idx = int(round(q * (len(ordered) - 1)))
    return float(ordered[max(0, min(len(ordered) - 1, idx))])


def _old_evaluation(values, pct):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    k = (len(ordered) - 1) * pct / 100.0
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return float(ordered[int(k)])
    return ordered[f] * (c - k) + ordered[c] * (k - f)


def _old_pipelines(sorted_values, p):
    if not sorted_values:
        return 0.0
    n = len(sorted_values)
    rank = max(1, min(math.ceil(p / 100.0 * n), n))
    return float(sorted_values[rank - 1])


_VALUES = [
    [42.0],
    [10.0, 20.0],
    [5.0, 1.0, 9.0, 3.0, 7.0],
    [float(i) for i in range(1, 101)],
    [0.1, 0.4, 0.35, 0.9, 0.65, 0.2, 0.8],
    [-3.0, 0.0, 2.5, 100.0],
]


@pytest.mark.parametrize("values", _VALUES)
@pytest.mark.parametrize("p", [50, 95, 99])
def test_latency_higher_equivalence(values, p):
    assert percentile(values, p, method="higher") == pytest.approx(
        _old_latency(values, p / 100.0)
    )


@pytest.mark.parametrize("values", _VALUES)
@pytest.mark.parametrize("q", [0, 25, 50, 90, 99, 100])
def test_observability_nearest_equivalence(values, q):
    assert percentile(values, q, method="nearest") == pytest.approx(
        _old_observability(values, q / 100.0)
    )


@pytest.mark.parametrize("values", _VALUES)
@pytest.mark.parametrize("p", [0, 25, 50, 75, 90, 99.5, 100])
def test_evaluation_linear_equivalence(values, p):
    assert percentile(values, p, method="linear") == pytest.approx(
        _old_evaluation(values, p)
    )


@pytest.mark.parametrize("values", _VALUES)
@pytest.mark.parametrize("p", [0, 25, 50, 75, 90, 95, 99, 100])
def test_pipelines_inverted_cdf_equivalence(values, p):
    assert percentile(values, p, method="inverted_cdf") == pytest.approx(
        _old_pipelines(sorted(values), p)
    )


def test_default_method_is_linear_and_empty_is_zero():
    assert percentile([1.0, 2.0, 3.0, 4.0], 50) == pytest.approx(2.5)
    for method in ("linear", "higher", "nearest", "inverted_cdf"):
        assert percentile([], 99, method=method) == 0.0
    assert percentile(iter([3.0, 1.0, 2.0]), 50) == pytest.approx(2.0)


# ---------------------------------------------------------------------------
# 调用方等价 + 旧手写面已删
# ---------------------------------------------------------------------------

def test_caller_surfaces_equivalence_and_old_helpers_deleted():
    from src.evaluation.metrics import MetricAggregator
    from src.observability import metrics as obs
    from src.pipelines.aggregation import PercentileAggregator
    from src.pipelines.base import PipelineContext

    assert not hasattr(obs, "_percentile")
    assert not hasattr(PercentileAggregator, "_compute_percentile")

    agg = MetricAggregator()
    for v in [1.0, 2.0, 3.0, 4.0, 5.0]:
        agg.add_result("lat", v)
    assert agg.percentile("lat", 50) == pytest.approx(3.0)
    assert agg.percentile("missing", 50) == 0.0
    with pytest.raises(PercentileError):
        agg.percentile("lat", 110)

    pipe = PercentileAggregator(field="v", percentiles=[50, 90, 99])
    result = pipe([{"v": i} for i in range(1, 101)], PipelineContext())
    assert result[0]["p50"] == 50
    assert result[0]["p90"] == 90
    assert result[0]["p99"] == 99

    obs.reset_http_latency()
    for ms in (10, 20, 30, 40, 50, 60):
        obs.record_http_request(
            "GET", {"route": type("R", (), {"path": "/v1/chat"})()}, 200, ms / 1000.0
        )
    chat = obs.http_latency_snapshot()["endpoints"]["/v1/chat"]
    assert chat["p50_ms"] == pytest.approx(40.0)
    assert chat["p95_ms"] == pytest.approx(60.0)
    assert chat["p99_ms"] == pytest.approx(60.0)
    obs.reset_http_latency()


# ---------------------------------------------------------------------------
# 负测：fail-closed typed error，绝不编造/钳制/回落
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "values",
    [
        [1.0, float("nan")],
        [1.0, float("inf")],
        [float("-inf"), 1.0],
        [1.0, "2.0"],
        [1.0, None],
        [True, False],
        [1.0, 10**400],
        "123",
        b"123",
        {"a": 1.0},
        None,
        42,
    ],
)
def test_invalid_values_fail_closed(values):
    with pytest.raises(PercentileError):
        percentile(values, 50)


@pytest.mark.parametrize("p", [-1, -0.1, 100.1, 150, float("nan"), float("inf"), "50", None, True])
def test_invalid_percent_fail_closed(p):
    with pytest.raises(PercentileError):
        percentile([1.0, 2.0], p)
    # 空集也不掩盖非法百分位（配置错误必须响）
    with pytest.raises(PercentileError):
        percentile([], p)


@pytest.mark.parametrize("method", ["lower", "midpoint", "weibull", "", None, 42])
def test_unknown_method_fail_closed(method):
    with pytest.raises(PercentileError):
        percentile([1.0, 2.0], 50, method=method)


def test_numpy_missing_does_not_fall_back(monkeypatch):
    monkeypatch.setitem(sys.modules, "numpy", None)
    with pytest.raises(ImportError):
        percentile([1.0, 2.0, 3.0], 50)
