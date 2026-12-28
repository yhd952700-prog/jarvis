"""forecast-check-b 20261227: residual forecast shapes judged.

Steps int path had no cap (sidecar allocated a billion-step
projection and timed out), ForecastResult accepted garbage
direct construction, the values fact walk was unbounded and
propagated evil-iterable secret text, huge-int samples crashed
raw, and presentation kept a duplicate steps fact.
"""

import pytest

SECRET = "SECRETXYZ"


def test_steps_capped_before_sidecar():
    from src.common.forecast import _steps_fact
    from src.dual_engine.forecast_presentation import _steps_fact as pres

    assert _steps_fact(30) == {"t": "int", "v": 30}
    assert _steps_fact(1_000_000) == {"t": "int", "v": 1_000_000}
    for huge in (1_000_001, 2_000_000_000, 10 ** 30):
        fact = _steps_fact(huge)
        assert fact.get("v") is None and SECRET not in repr(fact)
        assert pres(huge) == fact
    assert pres(7) == {"t": "int", "v": 7}
    assert pres(True) == {"t": "bool", "repr": "True"}
    assert SECRET not in repr(pres({"api_key": SECRET}))


def test_huge_steps_refused_not_allocated(monkeypatch):
    import src.dual_engine.series_forecast as sf
    from src.common.forecast import ForecastError, forecast_series

    seen = {}

    class Fake:
        def call(self, method, space, params):
            seen.update(params)
            # emulate TS judgeSteps refusal for non-int fact
            raise sf.SeriesForecastRefusalError(
                "forecast_invalid", "预测步数须正整数：int")

    monkeypatch.setattr(sf, "default_client", lambda: Fake())
    with pytest.raises(ForecastError):
        forecast_series([1.0, 2.0], steps=2_000_000_000)
    assert seen["steps"].get("v") is None


def test_result_direct_construction_judged():
    from src.common.forecast import ForecastError, ForecastResult

    good = ForecastResult(
        projected=[50.0, 60.0], historical_avg=25.0,
        trend="increasing", confidence=0.4, basis_points=4,
        slope=10.0)
    assert good.projected == [50.0, 60.0]
    bads = [
        dict(projected="12", historical_avg=25.0,
             trend="increasing", confidence=0.4,
             basis_points=4, slope=10.0),
        dict(projected=[50.0], historical_avg={"k": SECRET},
             trend="stable", confidence=0.0, basis_points=0,
             slope=0.0),
        dict(projected=[50.0], historical_avg=25.0,
             trend={"k": SECRET}, confidence=0.4,
             basis_points=4, slope=10.0),
        dict(projected=[50.0], historical_avg=25.0,
             trend="increasing", confidence=float("nan"),
             basis_points=4, slope=10.0),
        dict(projected=[-1.0], historical_avg=25.0,
             trend="increasing", confidence=0.4,
             basis_points=4, slope=10.0),
        dict(projected=[50.0], historical_avg=25.0,
             trend="increasing", confidence=0.4,
             basis_points=True, slope=10.0),
        dict(projected=[50.0], historical_avg=25.0,
             trend="increasing", confidence=0.4,
             basis_points=4, slope=float("inf")),
        # basis 0 fabricates nothing
        dict(projected=[5.0], historical_avg=9.0,
             trend="increasing", confidence=0.9,
             basis_points=0, slope=3.0),
    ]
    for bad in bads:
        with pytest.raises(ForecastError) as e:
            ForecastResult(**bad)
        assert SECRET not in str(e.value)


def _fake(monkeypatch, result=None):
    import src.dual_engine.series_forecast as sf

    class Fake:
        def call(self, method, space, params):
            self.params = params
            return result or {
                "projected": [3.0], "historical_avg": 1.5,
                "trend": "increasing", "confidence": 0.2,
                "basis_points": 2, "slope": 1.0}

    fake = Fake()
    monkeypatch.setattr(sf, "default_client", lambda: fake)
    return fake


def test_values_walk_bounded_and_neutral(monkeypatch):
    from src.common.forecast import ForecastError, forecast_series

    fake = _fake(monkeypatch)

    def evil():
        yield 1.0
        raise RuntimeError(SECRET)

    with pytest.raises(ForecastError) as e:
        forecast_series(evil(), steps=1)
    assert SECRET not in str(e.value)

    # unbounded generator stops at the cap, neutral refusal
    import itertools

    with pytest.raises(ForecastError):
        forecast_series(itertools.repeat(1.0), steps=1)

    # huge-int sample: bounded fact, no raw crash
    forecast_series([10 ** 100000, 2.0], steps=1)
    assert len(repr(fake.params)) < 2000

    # evil numeric subclass hooks never ride
    class EvilInt(int):
        def __repr__(self):
            return SECRET

    forecast_series([EvilInt(5), 2.0], steps=1)
    assert SECRET not in repr(fake.params)

    # legit sequence still flows
    r = forecast_series([1.0, 2.0], steps=1)
    assert r.projected == [3.0]
    assert fake.params["values_kind"] == "sequence"


def test_presentation_series_walk_bounded():
    import itertools

    from src.dual_engine.forecast_presentation import _series_facts

    facts, series = _series_facts(itertools.repeat(1.0))
    assert len(facts) <= 1_000_001
    assert facts[-1]["t"] == "error"
    facts, series = _series_facts([1.0, 2.0])
    assert series == [1.0, 2.0] and len(facts) == 2
