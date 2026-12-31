"""Dual-engine 241A: percentile judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.percentile import PercentileError, percentile
from src.dual_engine.percentile_judgement import build_request


def test_contract_shape():
    request = build_request("percentile", "global_legacy",
                            {"phase": "method"})
    assert request["method"] == "percentile"
    assert request["space_id"] == "global_legacy"


def test_methods_and_empty():
    assert percentile([], 50) == 0.0
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([1, 2, 3, 4], 50, method="higher") == 3.0
    assert percentile([1, 2, 3, 4], 50, method="nearest") == 3.0
    assert percentile(
        [1, 2, 3, 4], 50, method="inverted_cdf") == 2.0
    assert percentile([5], 100) == 5.0
    assert percentile(iter([1, 2, 3]), 0) == 1.0


def test_invalid_gates_fail_closed():
    with pytest.raises(PercentileError, match="未知百分位 method"):
        percentile([1], 50, method="lower")
    with pytest.raises(PercentileError, match="百分位超出 0-100"):
        percentile([], 101)
    with pytest.raises(PercentileError, match="百分位不是数值"):
        percentile([1], "50")
    with pytest.raises(PercentileError, match="样本不是数值序列"):
        percentile("123", 50)
    with pytest.raises(PercentileError, match="样本不是数值"):
        percentile([1, "2"], 50)
    with pytest.raises(PercentileError, match="样本不是有限数"):
        percentile([1, float("nan")], 50)
    with pytest.raises(PercentileError, match="样本超出 float 范围"):
        percentile([10 ** 400], 50)
