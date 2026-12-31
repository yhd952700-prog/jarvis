"""usage-check-b: usage_report judge refill/input judgement."""
import pytest

import src.dual_engine.usage_report as ur

EV = [{"created_at": "2026-12-27T00:00:00", "bot_id": "b1",
       "model": "m1", "tokens_in": 5, "tokens_out": 5}]


def _agg(**kw):
    d = {"calls": 1, "total_tokens": "10", "cost": "1.0",
         "cost_known_part": "1.0", "cost_complete": True,
         "pricing_status": "priced", "unknown_models": []}
    d.update(kw)
    return d


def _verdict(**kw):
    v = {"error": None, "message": None, "current": _agg(),
         "previous": _agg(), "daily": [], "monthly": [],
         "allocation_by_bot": [], "allocation_by_model": [],
         "tip_unknown": False, "tip_top_model": None,
         "tip_top_share_pct": None, "tip_empty": False,
         "forecast_trend": "stable", "forecast_confidence": 0.5,
         "forecast_daily_avg": "1.0", "forecast_next_30d": "30.0",
         "active_days": 1,
         "compare": {"calls_delta": 0, "tokens_delta": "0",
                     "cost_known_delta": "0.0"}}
    v.update(kw)
    return v


class _Client:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, *args):
        return self.verdict


def _run(monkeypatch, verdict, events=None, days=30,
         since="2026-11-27"):
    monkeypatch.setattr(ur, "default_client",
                        lambda: _Client(verdict))
    return ur.judge_report(
        EV if events is None else events, [],
        since=since, days=days)


def test_true_shape_refills(monkeypatch):
    report = _run(monkeypatch, _verdict(
        daily=[{"day_code": 0, **_agg()}],
        allocation_by_model=[{"model": 0,
                              "cost_known_part": "1.0",
                              "share_pct": "100.0"}],
        tip_top_model=0, tip_top_share_pct="100.0"))
    assert report["current"]["calls"] == 1
    assert report["daily"][0]["date"] == "2026-12-27"
    assert "100.0%" in report["saving_tips"][0]


@pytest.mark.parametrize("verdict", [
    "garbage",
    _verdict(current=_agg(calls={"api_key": "SECRET"})),
    _verdict(current=_agg(cost_complete="false",
                          pricing_status="unknown_price",
                          cost=None, unknown_models=[0])),
    _verdict(current=_agg(cost=float("nan"))),
    _verdict(current=_agg(calls=-5)),
    _verdict(current=_agg(total_tokens=True)),
    _verdict(current=_agg(unknown_models=[-1]), tip_unknown=True),
    _verdict(daily=[{"day_code": -1, **_agg()}]),
    _verdict(daily={"x": 1}),
    _verdict(allocation_by_bot=[{"bot": 0,
                                 "cost_known_part": "1.0",
                                 "share_pct": "9999"}]),
    _verdict(tip_top_model=-1, tip_top_share_pct="nan"),
    _verdict(forecast_trend={"api_key": "SECRET"}),
    _verdict(forecast_confidence=99),
    _verdict(compare={"calls_delta": {"s": 1},
                      "tokens_delta": "5",
                      "cost_known_delta": "nan"}),
    _verdict(error={"api_key": "SECRET"}, message="x"),
    _verdict(error="WeirdError", message="SECRET-xyz"),
])
def test_tampered_verdict_fails_closed(monkeypatch, verdict):
    with pytest.raises(ur.UsageReportContractError) as caught:
        _run(monkeypatch, verdict)
    assert "SECRET" not in str(caught.value)


def test_known_error_class_kept_neutral(monkeypatch):
    with pytest.raises(ValueError) as caught:
        _run(monkeypatch, _verdict(
            error="ValueError",
            message="invalid literal for int() with base 10: 'x'"))
    assert "invalid literal" in str(caught.value)


@pytest.mark.parametrize("kwargs", [
    {"events": "abc"},
    {"events": [{"created_at": {"api_key": "SECRET"}}]},
    {"days": {"api_key": "SECRET"}},
    {"days": "30"},
    {"since": {"api_key": "SECRET"}},
])
def test_garbage_inputs_fail_closed(monkeypatch, kwargs):
    with pytest.raises((ValueError,
                        ur.UsageReportContractError)) as caught:
        _run(monkeypatch, _verdict(), **kwargs)
    assert "SECRET" not in str(caught.value)
