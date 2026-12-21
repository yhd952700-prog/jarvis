"""Dual-engine series forecast core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import math
import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.series_forecast import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route forecast adapter calls to the one-shot TS core."""
    import src.dual_engine.series_forecast as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_empty_and_single(ts_core):
    from src.common.forecast import forecast_series

    r = forecast_series([], steps=3)
    assert r.projected == [0.0, 0.0, 0.0] and r.confidence == 0.0
    assert r.trend == "stable" and r.basis_points == 0
    r = forecast_series([5.0], steps=2)
    assert r.projected == [5.0, 5.0] and r.trend == "stable"
    r = forecast_series([-5.0], steps=2)
    assert r.projected == [0.0, 0.0] and r.historical_avg == -5.0


def test_linear_exact_and_clamp(ts_core):
    from src.common.forecast import forecast_series

    r = forecast_series([10, 20, 30, 40], steps=2)
    assert r.projected == pytest.approx([50.0, 60.0])
    assert r.trend == "increasing" and r.slope == pytest.approx(10.0)
    assert r.confidence == pytest.approx(0.4)
    r = forecast_series([40, 30, 20, 10], steps=3)
    assert r.trend == "decreasing"
    assert r.projected == pytest.approx([0.0, 0.0, 0.0])
    r = forecast_series([10.0] * 10, steps=7)
    assert r.projected == pytest.approx([10.0] * 7)
    assert r.confidence == pytest.approx(1.0)


@pytest.mark.parametrize(
    "bad", [[math.nan], [math.inf], [-math.inf], ["1"], [True], [None],
            [[1]], [{"a": 1}], [10**400], "12", None, {"a": 1}, b"12", 42])
def test_fail_closed_samples(ts_core, bad):
    from src.common.forecast import ForecastError, forecast_series

    with pytest.raises(ForecastError):
        forecast_series(bad)


def test_refusal_texts_exact(ts_core):
    from src.common.forecast import ForecastError, forecast_series

    with pytest.raises(ForecastError, match="样本不是有限数：nan"):
        forecast_series([math.nan])
    with pytest.raises(ForecastError, match="样本不是数值：bool"):
        forecast_series([True])
    with pytest.raises(ForecastError, match="样本不是数值序列：dict"):
        forecast_series({"a": 1})
    with pytest.raises(ForecastError, match="样本超出 float 范围"):
        forecast_series([10**400])


@pytest.mark.parametrize("steps", [0, -1, 1.5, True, "3", None])
def test_fail_closed_steps(ts_core, steps):
    from src.common.forecast import ForecastError, forecast_series

    with pytest.raises(ForecastError):
        forecast_series([1, 2], steps=steps)


def test_string_sample_content_never_crosses_ipc():
    """Fact extraction sends type names only for non-numeric samples."""
    from src.common.forecast import _values_facts

    facts = _values_facts(["secret-content", 1.0])
    assert "secret-content" not in json.dumps(facts)
    assert facts["values"][0] == {"t": "str"}


def test_space_mismatch_refused():
    from src.dual_engine.series_forecast import SeriesForecastRefusalError

    client = _oneshot()
    with pytest.raises(SeriesForecastRefusalError) as excinfo:
        client.call(
            "forecast", "global_legacy",
            {"steps": {"t": "int", "v": 1}, "values_kind": "sequence",
             "values": [], "forecast_space_id": "other-space"})
    assert excinfo.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed(monkeypatch):
    """No transport: the forecast raises -- never a fabricated
    projection and never a local fallback judgement."""
    import src.dual_engine.series_forecast as contract
    from src.common.forecast import forecast_series
    from src.dual_engine.computer import SidecarUnavailableError

    def down_client():
        def transport(request):
            raise SidecarUnavailableError("sidecar down")

        return contract.SeriesForecastClient(transport)

    monkeypatch.setattr(contract, "default_client", down_client)
    with pytest.raises(SidecarUnavailableError):
        forecast_series([1.0, 2.0, 3.0], steps=2)
