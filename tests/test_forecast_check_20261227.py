"""forecast-check 20261227: series forecast adapter/verdict judged."""

import pytest

SECRET = "SECRETXYZ"


def test_envelope_and_build_judged():
    from src.dual_engine import series_forecast as sf
    from src.dual_engine.computer import MissingSpaceError

    assert sf.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert sf.envelope_space_id("x" * 100000) == "global_legacy"
    assert sf.envelope_space_id("s1") == "s1"
    with pytest.raises(sf.SeriesForecastContractError) as e:
        sf.build_request(["forecast"], "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(sf.SeriesForecastContractError) as e:
        sf.build_request(SECRET, "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(sf.SeriesForecastContractError):
        sf.build_request("forecast", "s1", "abc")
    req = sf.build_request("forecast", "s1",
                           {"api_key": SECRET, "steps": {"t": "int", "v": 1}})
    assert SECRET not in repr(req) and req["params"]["steps"]["v"] == 1
    with pytest.raises(MissingSpaceError):
        sf.build_request("forecast", "x" * 100000)


def test_unwrap_judged():
    from src.dual_engine import series_forecast as sf

    with pytest.raises(sf.SeriesForecastContractError):
        sf.unwrap_response("nope")
    with pytest.raises(sf.SeriesForecastContractError) as e:
        sf.unwrap_response({"ok": False, "error": {
            "name": {"k": SECRET}, "message": {"k": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(sf.SeriesForecastContractError):
        sf.unwrap_response({"ok": False, "error": "x"})
    # true TS refusal stays typed
    with pytest.raises(sf.SeriesForecastRefusalError) as e:
        sf.unwrap_response({"ok": False, "error": {
            "name": "ForecastCoreError", "reason": "forecast_invalid",
            "message": "bad steps"}})
    assert e.value.reason == "forecast_invalid"


def test_transport_and_sidecar_no_echo_no_garbage_touch():
    from src.dual_engine import series_forecast as sf
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(req):
        raise RuntimeError(SECRET)

    with pytest.raises(SidecarUnavailableError) as e:
        sf.SeriesForecastClient(boom).call("forecast", "s1", {})
    assert SECRET not in str(e.value)

    calls = []

    class Side:
        def call(self, *a, **k):
            calls.append(a)
            raise RuntimeError(SECRET)

    with pytest.raises(SidecarUnavailableError) as e:
        sf.sidecar_transport(Side())(
            {"space_id": "s1", "method": "forecast", "params": {}})
    assert SECRET not in str(e.value)
    calls.clear()
    with pytest.raises(SidecarUnavailableError):
        sf.sidecar_transport(Side())(
            {"space_id": {"k": SECRET}, "method": "forecast",
             "params": {}})
    assert calls == []

    class Garbage:
        def call(self, *a, **k):
            return "garbage"

    with pytest.raises(SidecarUnavailableError):
        sf.sidecar_transport(Garbage())(
            {"space_id": "s1", "method": "forecast", "params": {}})


def test_steps_fact_never_rides_content():
    from src.common.forecast import _steps_fact

    assert SECRET not in repr(_steps_fact({"api_key": SECRET}))
    assert SECRET not in repr(_steps_fact(SECRET))
    assert _steps_fact(True) == {"t": "bool", "repr": "True"}
    assert _steps_fact(3) == {"t": "int", "v": 3}
    assert len(repr(_steps_fact(10 ** 100000))) < 200


def _fake(monkeypatch, result):
    import src.dual_engine.series_forecast as sf

    class Fake:
        def call(self, *a, **k):
            return result

    monkeypatch.setattr(sf, "default_client", lambda: Fake())


def test_verdict_backfill_judged(monkeypatch):
    from src.common.forecast import ForecastError, forecast_series

    good = {"projected": [50.0, 60.0], "historical_avg": 25.0,
            "trend": "increasing", "confidence": 0.4,
            "basis_points": 4, "slope": 10.0}
    _fake(monkeypatch, good)
    r = forecast_series([10, 20, 30, 40], steps=2)
    assert r.projected == [50.0, 60.0] and r.trend == "increasing"

    bads = [
        {**good, "projected": "12"},
        {**good, "projected": [-1.0, 2.0]},
        {**good, "projected": [True, 2.0]},
        {**good, "projected": [50.0]},          # length != steps
        {**good, "confidence": float("nan")},
        {**good, "confidence": 99},
        {**good, "trend": {"k": SECRET}},
        {**good, "trend": "bogus"},
        {**good, "basis_points": True},
        {**good, "basis_points": -3},
        {**good, "slope": float("inf")},
        {**good, "historical_avg": "x"},
        {**good, "extra": SECRET},
        "garbage",
        {},
    ]
    for bad in bads:
        _fake(monkeypatch, bad)
        with pytest.raises(ForecastError) as e:
            forecast_series([10, 20, 30, 40], steps=2)
        assert SECRET not in str(e.value)


def test_verdict_basis_consistency(monkeypatch):
    from src.common.forecast import ForecastError, forecast_series

    _fake(monkeypatch, {"projected": [0, 0], "historical_avg": 0,
                        "trend": "stable", "confidence": 0,
                        "basis_points": 0, "slope": 0})
    assert forecast_series([], steps=2).projected == [0.0, 0.0]
    _fake(monkeypatch, {"projected": [5, 5], "historical_avg": 9,
                        "trend": "increasing", "confidence": 0.9,
                        "basis_points": 0, "slope": 3})
    with pytest.raises(ForecastError):
        forecast_series([], steps=2)
