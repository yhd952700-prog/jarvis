"""Dual-engine descriptive stats core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import math
import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.descriptive_stats import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route descriptive-stats adapter calls to the one-shot TS core."""
    import src.dual_engine.descriptive_stats as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_empty_and_single(ts_core):
    from src.common.descriptive_stats import (
        descriptive_summary,
        mean_sample_std,
        zscore_outlier_indices,
    )

    assert descriptive_summary([]) == {
        "count": 0.0, "mean": 0.0, "median": 0.0, "std": 0.0,
        "min": 0.0, "max": 0.0, "sum": 0.0,
    }
    single = descriptive_summary([7])
    assert single["mean"] == 7.0 and single["std"] == 0.0
    assert mean_sample_std([]) == (0.0, 0.0)
    assert mean_sample_std([7]) == (7.0, 0.0)
    assert zscore_outlier_indices([7]) == []


def test_summary_and_outliers_exact(ts_core):
    from src.common.descriptive_stats import (
        descriptive_summary,
        mean_sample_std,
        zscore_outlier_indices,
    )

    out = descriptive_summary([2, 4, 4, 4, 5, 5, 7, 9])
    assert out["mean"] == pytest.approx(5.0)
    assert out["median"] == pytest.approx(4.5)
    assert out["std"] == pytest.approx(2.138089935299395)
    assert out["sum"] == pytest.approx(40.0)
    assert mean_sample_std([2.0, 4.0, 6.0]) == pytest.approx((4.0, 2.0))
    assert zscore_outlier_indices([1] * 7 + [100]) == [7]
    assert zscore_outlier_indices([3, 3, 3]) == []


@pytest.mark.parametrize(
    "bad", [[math.nan], [math.inf], [-math.inf], ["1"], [True], [None],
            [[1]], [{"a": 1}], [10**400], "12", None, {"a": 1}, b"12", 42])
def test_fail_closed_samples(ts_core, bad):
    from src.common.descriptive_stats import (
        DescriptiveStatsError,
        descriptive_summary,
        mean_sample_std,
        zscore_outlier_indices,
    )

    with pytest.raises(DescriptiveStatsError):
        descriptive_summary(bad)
    with pytest.raises(DescriptiveStatsError):
        mean_sample_std(bad)
    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices(bad)


def test_refusal_texts_exact(ts_core):
    from src.common.descriptive_stats import (
        DescriptiveStatsError,
        descriptive_summary,
        zscore_outlier_indices,
    )

    with pytest.raises(DescriptiveStatsError, match="样本不是有限数：nan"):
        descriptive_summary([math.nan])
    with pytest.raises(DescriptiveStatsError, match="样本不是数值：bool"):
        descriptive_summary([True])
    with pytest.raises(DescriptiveStatsError, match="样本不是数值序列：dict"):
        descriptive_summary({"a": 1})
    with pytest.raises(DescriptiveStatsError, match="样本超出 float 范围"):
        descriptive_summary([10**400])
    with pytest.raises(DescriptiveStatsError, match="阈值不能为负：-0.5"):
        zscore_outlier_indices([], -0.5)
    with pytest.raises(DescriptiveStatsError, match="sum结果溢出：非有限"):
        descriptive_summary([1e308, 1e308])


@pytest.mark.parametrize(
    "threshold", [math.nan, math.inf, -1, -0.5, "2", None, True])
def test_fail_closed_threshold(ts_core, threshold):
    from src.common.descriptive_stats import (
        DescriptiveStatsError,
        zscore_outlier_indices,
    )

    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices([1, 2, 100], threshold)
    with pytest.raises(DescriptiveStatsError):
        zscore_outlier_indices([], threshold)


def test_string_sample_content_never_crosses_ipc():
    """Fact extraction sends type names only for non-numeric samples."""
    from src.common.descriptive_stats import _values_facts

    facts = _values_facts(["secret-content", 1.0])
    assert "secret-content" not in json.dumps(facts)
    assert facts["values"][0] == {"t": "str"}


def test_space_mismatch_refused():
    from src.dual_engine.descriptive_stats import (
        DescriptiveStatsRefusalError,
    )

    client = _oneshot()
    with pytest.raises(DescriptiveStatsRefusalError) as excinfo:
        client.call(
            "summary", "global_legacy",
            {"values_kind": "sequence", "values": [],
             "stats_space_id": "other-space"})
    assert excinfo.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed(monkeypatch):
    """No transport: the statistics call raises -- never a fabricated
    summary and never a local fallback judgement."""
    import src.dual_engine.descriptive_stats as contract
    from src.common.descriptive_stats import descriptive_summary
    from src.dual_engine.computer import SidecarUnavailableError

    def down_client():
        def transport(request):
            raise SidecarUnavailableError("sidecar down")

        return contract.DescriptiveStatsClient(transport)

    monkeypatch.setattr(contract, "default_client", down_client)
    with pytest.raises(SidecarUnavailableError):
        descriptive_summary([1.0, 2.0, 3.0])
