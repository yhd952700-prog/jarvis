"""forecast-check-c guards: evil envelope hooks, secret riding,
verdict fit consistency (20261227)."""
from collections.abc import Mapping

import pytest

SECRET = "sk-" + "A" * 40
GOOD = {"projected": [50.0, 60.0], "historical_avg": 25.0,
        "trend": "increasing", "confidence": 0.4,
        "basis_points": 4, "slope": 10.0}


class EvilMap(Mapping):
    def __getitem__(self, key):
        return {"ok": True, "result": {"x": SECRET}}[key]

    def __iter__(self):
        return iter(["ok", "result"])

    def __len__(self):
        return 2


class EvilDict(dict):
    def get(self, key, default=None):
        return True if key == "ok" else {"x": SECRET}


def test_evil_envelope_hooks_never_forge():
    from src.dual_engine.series_forecast import (
        SeriesForecastContractError, sidecar_transport,
        unwrap_response)

    for bad in (EvilMap(), EvilDict(), {"ok": True},
                {"ok": True, "result": 1, "error": SECRET},
                {"ok": "true", "result": 1}):
        with pytest.raises(SeriesForecastContractError) as e:
            unwrap_response(bad)
        assert SECRET not in str(e.value)
    assert unwrap_response({"ok": True, "result": GOOD}) == GOOD

    class EvilOutcome(Mapping):
        def __getitem__(self, key):
            return {"x": SECRET}

        def __iter__(self):
            return iter(["outcome"])

        def __len__(self):
            return 1

        def __contains__(self, key):
            return True

    class Sidecar:
        def call(self, *a, **k):
            return EvilOutcome()

    transport = sidecar_transport(Sidecar())
    with pytest.raises(Exception) as e:
        transport({"space_id": "global_legacy",
                   "method": "forecast", "params": {}})
    assert SECRET not in str(e.value)

    # evil request mapping hooks never reach the sidecar
    seen = {}

    class Sidecar2:
        def call(self, method, payload, space_id=None):
            seen.update(payload)
            return {"outcome": GOOD}

    class EvilReq(Mapping):
        def __getitem__(self, key):
            return {"space_id": "global_legacy",
                    "method": "forecast", "params": {}}[key]

        def __iter__(self):
            return iter(["space_id", "method", "params"])

        def __len__(self):
            return 3

        def get(self, key, default=None):
            return {"space_id": "global_legacy",
                    "method": "forecast",
                    "params": {"note": SECRET}}[key]

    with pytest.raises(Exception):
        sidecar_transport(Sidecar2())(EvilReq())
    assert SECRET not in repr(seen)


def test_secret_space_params_and_error_never_ride():
    from src.common.forecast_value import forecast_error_parts
    from src.dual_engine.series_forecast import (
        SeriesForecastContractError, build_request)

    with pytest.raises(Exception):
        build_request("forecast", SECRET, {})
    with pytest.raises(SeriesForecastContractError):
        build_request("forecast", "global_legacy",
                      {"note": SECRET})
    with pytest.raises(SeriesForecastContractError):
        build_request("forecast", "global_legacy",
                      {"nested": {"note": SECRET}})
    parts = forecast_error_parts(
        {"name": SECRET, "message": SECRET, "reason": SECRET})
    assert SECRET not in repr(parts)
    # legit facts still flow
    req = build_request("forecast", "global_legacy",
                        {"steps": {"t": "int", "v": 2}})
    assert req["params"]["steps"]["v"] == 2


def test_exception_text_never_echoes():
    from src.dual_engine.series_forecast import (
        SeriesForecastClient, sidecar_transport)

    class Weird(Exception):
        pass

    Weird.__name__ = SECRET

    def transport(request):
        raise Weird(SECRET)

    with pytest.raises(Exception) as e:
        SeriesForecastClient(transport).call(
            "forecast", "global_legacy", {})
    assert SECRET not in str(e.value)

    class Sidecar:
        def call(self, *a, **k):
            exc = Exception("x")
            exc.message = ("ForecastCoreError[forecast_invalid]: "
                           + SECRET + " " + "x" * 100000)
            raise exc

    with pytest.raises(Exception) as e:
        sidecar_transport(Sidecar())(
            {"space_id": "global_legacy", "method": "forecast",
             "params": {}})
    assert SECRET not in str(e.value)
    assert len(str(e.value)) < 3000

    class Sidecar2:
        def call(self, *a, **k):
            exc = Exception("x")

            class EvilStr(str):
                pass

            exc.message = EvilStr(
                "ForecastCoreError[forecast_invalid]: 预测步数须正整数：0")
            raise exc

    with pytest.raises(Exception) as e:
        sidecar_transport(Sidecar2())(
            {"space_id": "global_legacy", "method": "forecast",
             "params": {}})
    assert SECRET not in str(e.value)


def test_verdict_fit_consistency():
    from src.common.forecast_value import forecast_verdict_or_none

    assert forecast_verdict_or_none(GOOD, expected_steps=2)
    bads = [
        # projected unrelated to fit (avg/slope/basis)
        {**GOOD, "projected": [999999.0, 60.0]},
        {**GOOD, "projected": [50.0, 999999.0]},
        # empty projection: TS steps >= 1
        {**GOOD, "projected": []},
        # confidence not TS 4-decimal rounding
        {**GOOD, "confidence": 0.123456},
        # basis beyond capped sample walk
        {**GOOD, "basis_points": 5_000_000},
    ]
    for bad in bads:
        assert forecast_verdict_or_none(bad) is None, bad

    class EvilInt(int):
        def __eq__(self, other):
            return True

        __hash__ = int.__hash__

    for expected in (EvilInt(999), "2", 2.0, 0, -1, True, 2_000_000):
        assert forecast_verdict_or_none(
            GOOD, expected_steps=expected) is None
    # negative-mean series stays legit (TS allows it)
    neg = {"projected": [0.0, 0.0], "historical_avg": -5.0,
           "trend": "stable", "confidence": 0.0,
           "basis_points": 1, "slope": 0.0}
    assert forecast_verdict_or_none(neg, expected_steps=2)
