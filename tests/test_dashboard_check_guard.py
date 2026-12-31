"""Dashboard-check guard (2026-12-27).

Probe-proven before the fix: provider status containers/secrets
rode into the summary, ``is_root="false"`` read as a root view,
bare-string principals split into characters (scope widened to
single-letter accounts), garbage limits/rows crashed or rode
raw, garbage event timestamps crashed the timeseries, and
tampered TS verdicts (days 99999/-3, garbage buckets, negative
excluded, astronomical totals, container item types) were
trusted verbatim.  Judgement sole authority:
``src/common/dashboard_value.py``.
"""
from __future__ import annotations

import sys
import types

import pytest

import src.dual_engine.dashboard_analytics as da
import src.gateway.dashboard as dash

SECRET = "sk-secretvalue123456"


class _Ctx:
    is_root = "false"
    principal = "alice"


def test_provider_info_allowlisted(monkeypatch):
    fake = types.ModuleType("src.ai.providers")
    fake.ai_provider_status = lambda: {
        "type": {"api_key": SECRET}, "mode": "real",
        "simulated": "false", "extra": {"api_key": SECRET},
        "source": "model_config",
    }

    class _P:
        model = {"api_key": SECRET}
        name = ["x", SECRET]

    fake.get_provider = lambda: _P()
    monkeypatch.setitem(sys.modules, "src.ai.providers", fake)
    info = dash._provider_info()
    assert SECRET not in repr(info)
    assert info["type"] == "unknown"
    assert info["simulated"] is False
    assert info["model"] is None and info["name"] is None
    assert "extra" not in info


def test_read_scope_no_fake_root_no_char_split():
    scope = dash._read_scope(_Ctx(), "alice", "subtree")
    assert scope == {"mode": "subtree", "principals": ["alice"],
                     "root_view": False}
    scope = dash._read_scope(_Ctx(), [{"api_key": SECRET}],
                             {"x": SECRET})
    assert SECRET not in repr(scope)
    assert scope["principals"] == []
    assert scope["root_view"] is False


def test_recent_activity_judged(monkeypatch):
    import src.kernels.audit as ka

    rows = [
        {"event_type": "login", "outcome": {"api_key": SECRET},
         "principal_id": ["bob", SECRET], "timestamp": "garbage",
         "correlation_id": "c" * 5000},
        "notdict",
        {"event_type": ["unhashable"], "outcome": "ok",
         "principal_id": "bob", "timestamp": 10,
         "correlation_id": "x"},
        {"event_type": "state_change", "outcome": "ok",
         "principal_id": "bob", "timestamp": 10,
         "correlation_id": "y"},
    ]
    seen = {}

    def fake_query(reverse=True, limit=0):
        seen["limit"] = limit
        return rows

    monkeypatch.setattr(ka, "audit_query", fake_query)
    items = dash.recent_activity(limit="8")
    assert seen["limit"] <= 5000
    assert SECRET not in repr(items)
    assert len(items) == 2
    assert items[0]["outcome"] is None
    assert items[0]["timestamp"] is None
    assert dash.recent_activity(limit=-5)
    dash.recent_activity(limit=10 ** 9)
    assert seen["limit"] <= 5000

    import src.gateway.audit as ga

    def fake_read(principals, limit, reverse):
        seen["principals"] = principals
        return rows

    monkeypatch.setattr(ga, "_read_events", fake_read)
    dash.recent_activity(limit=8, principals="alice")
    assert seen["principals"] == ["alice"]


def test_session_details_judged():
    assert dash._session_details("abc") == [{"id": "abc", "turns": 0}]
    out = dash._session_details([{"api_key": SECRET}, "s1", "s1"])
    assert out == [{"id": "s1", "turns": 0}]


def test_timeseries_garbage_rows(monkeypatch):
    import src.kernels.audit as ka

    monkeypatch.setattr(ka, "audit_query", lambda start_time=0, limit=0: [
        {"timestamp": {"api_key": SECRET}, "event_type": "login",
         "outcome": {"api_key": SECRET}},
        {"timestamp": float("nan"), "event_type": "login",
         "outcome": "allowed"},
        {"timestamp": float("inf"), "event_type": "login",
         "outcome": "allowed"},
        "notdict",
    ])
    monkeypatch.setattr(ka, "audit_count",
                        lambda start_time=0, **k: 999)
    captured = {}

    def fake_ts(bucket_count, facts, sampled, actual):
        captured["facts"] = facts
        return {"buckets": [{"total": 0, "allowed": 0, "denied": 0,
                             "noise": 0}] * bucket_count,
                "sampled_events": sampled, "actual_events": actual,
                "truncated": sampled < actual}

    monkeypatch.setattr(da, "judge_clamp_days", lambda days: 14)
    monkeypatch.setattr(da, "judge_timeseries", fake_ts)
    out = dash.event_timeseries(days=14)
    assert out["available"] is True
    assert SECRET not in repr(captured["facts"])
    assert all(f["bucket"] == -1 for f in captured["facts"])


class _FakeClient:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, method, space_id, params):
        return self.verdict


def test_verdict_refill_judged(monkeypatch):
    for verdict in ("garbage", {"days": {"x": SECRET}},
                    {"days": 99999}, {"days": -3},
                    {"error": {"x": SECRET},
                     "message": {"x": SECRET}}):
        monkeypatch.setattr(da, "default_client",
                            lambda fake=_FakeClient(verdict): fake)
        with pytest.raises((ValueError, TypeError, OverflowError)):
            da.judge_clamp_days(14)
    monkeypatch.setattr(da, "default_client", lambda fake=_FakeClient(
        {"buckets": "garbage", "sampled_events": "x",
         "actual_events": None, "sampled_lt_actual": "false"}): fake)
    with pytest.raises(ValueError):
        da.judge_timeseries(2, [], 1, 2)
    monkeypatch.setattr(da, "default_client", lambda fake=_FakeClient(
        {"buckets": [{"total": -1, "allowed": 999, "denied": 0,
                      "noise": 0, "api_key": SECRET}],
         "sampled_events": 1, "actual_events": 2,
         "sampled_lt_actual": True}): fake)
    with pytest.raises(ValueError):
        da.judge_timeseries(1, [], 1, 2)
    monkeypatch.setattr(da, "default_client", lambda fake=_FakeClient(
        {"items": [{"type": {"x": SECRET}, "outcome": "ok",
                    "count": "999"}],
         "excluded_noise_events": "-5",
         "total_events": str(10 ** 30)}): fake)
    with pytest.raises(ValueError):
        da.judge_breakdown([("login:ok", 1)], 1)
    monkeypatch.setattr(da, "default_client", lambda fake=_FakeClient(
        {"items": "garbage", "excluded_noise_events": "0",
         "total_events": "0"}): fake)
    with pytest.raises(ValueError):
        da.judge_breakdown([], 0)


def test_envelope_unwrap_fact_judged():
    assert da.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    with pytest.raises(da.DashboardAnalyticsContractError):
        da.unwrap_response("garbage")
    with pytest.raises(da.DashboardAnalyticsContractError) as exc:
        da.unwrap_response({"ok": False, "error": {
            "name": {"x": SECRET}, "message": {"x": SECRET}}})
    assert SECRET not in str(exc.value)
    with pytest.raises(da.DashboardAnalyticsContractError):
        da.build_request({"x": SECRET}, "s1")

    class Evil:
        def __bool__(self):
            raise RuntimeError(SECRET)

        def __str__(self):
            return SECRET

    fact = da._fact(Evil())
    assert SECRET not in repr(fact)
    assert len(repr(da._fact("x" * 200000))) < 1000

    def boom(request):
        raise RuntimeError(SECRET)

    client = da.DashboardAnalyticsClient(boom)
    with pytest.raises(da.SidecarUnavailableError) as exc:
        client.call("clamp_days", "s1", {})
    assert SECRET not in str(exc.value)

    class _SC:
        def call(self, *a, **k):
            return {"no_outcome": SECRET}

    with pytest.raises(da.SidecarUnavailableError):
        da.sidecar_transport(_SC())(
            {"method": "clamp_days", "space_id": "s1", "params": {}})
