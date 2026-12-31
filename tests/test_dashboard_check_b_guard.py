"""Dashboard-check-b guard (2026-12-27).

Probe-proven before the fix (temp-dir probe): secret-shaped
tokens (provider type/source, activity principal/correlation,
session ids, envelope Space, unwrap name/reason) and surrogate
text rode verbatim; garbage activity limits crashed; an evil
event_type subclass hid rows as noise; out-of-range/evil
bucket indexes rode toward IPC; breakdown verdicts carried
secret/surrogate type/outcome and totals smaller than
items+excluded; timeseries verdicts accepted actual<sampled;
adapter facts carried secret strings/bytes, judge inputs rode
unjudged to IPC, sidecar transport ran exc.message property
hooks and echoed secret-shaped exception class names, and
build_request params nested secret/unbounded shapes rode raw.
Judgement sole authority: ``src/common/dashboard_value.py``.
"""
from __future__ import annotations

import pytest

import src.dual_engine.dashboard_analytics as da
from src.common import dashboard_value as dv

SECRET = "sk-" + "A" * 40


class _EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def test_secret_and_surrogate_tokens_refused():
    assert dv.token_or_none(SECRET) is None
    assert dv.token_or_none("abc\ud800def") is None
    assert dv.text_or_none("a\ud800b") is None
    info = dv.provider_presentation(
        {"type": SECRET, "source": SECRET}, None, None)
    assert info["type"] == "unknown" and info["source"] == "none"
    rows = dv.activity_rows(
        [{"event_type": "x", "outcome": "ok",
          "principal_id": SECRET, "timestamp": 1,
          "correlation_id": SECRET}], 8)
    assert rows[0]["principal"] is None
    assert rows[0]["correlation_id"] is None
    assert dv.session_ids([SECRET, "s1"]) == ["s1"]
    assert dv.owners_or_empty({SECRET: SECRET}) == {}
    assert da.envelope_space_id(SECRET) == "global_legacy"
    with pytest.raises(da.DashboardAnalyticsContractError) as exc:
        da.unwrap_response({"ok": False, "error": {
            "name": SECRET, "reason": SECRET, "message": "hi"}})
    assert SECRET not in str(exc.value)


def test_activity_limit_and_evil_event_type():
    for limit in ("8", None, 10 ** 30, -5):
        rows = dv.activity_rows([{"event_type": "x"}] * 5, limit)
        assert 1 <= len(rows) <= 5
    rows = dv.activity_rows(
        [{"event_type": _EvilStr("zzz"), "outcome": "ok"}], 8)
    assert len(rows) == 1 and rows[0]["type"] is None
    assert dv.activity_rows(
        [{"event_type": "state_change"}], 8) == []


def test_event_facts_bucket_judged():
    row = {"timestamp": 1700000000, "event_type": "x",
           "outcome": "ok"}
    facts = dv.event_facts([row], {"2023-11-14": 9999},
                           lambda e: "2023-11-14")
    assert facts[0]["bucket"] == -1

    class _EvilDict(dict):
        def get(self, key, default=None):
            return 5

    facts = dv.event_facts([row], _EvilDict(), lambda e: "x")
    assert facts[0]["bucket"] == -1
    facts = dv.event_facts([row], {"2023-11-14": 0},
                           lambda e: "2023-11-14")
    assert facts[0]["bucket"] == 0


def test_verdict_reconciliation():
    with pytest.raises(ValueError):
        dv.breakdown_verdict(
            {"items": [{"type": SECRET, "outcome": "ok",
                        "count": 1}],
             "excluded_noise_events": 0, "total_events": 1}, 5)
    with pytest.raises(ValueError):
        dv.breakdown_verdict(
            {"items": [{"type": "a\ud800", "outcome": "ok",
                        "count": 1}],
             "excluded_noise_events": 0, "total_events": 1}, 5)
    with pytest.raises(ValueError):
        dv.breakdown_verdict(
            {"items": [{"type": "a", "outcome": "ok",
                        "count": 100}],
             "excluded_noise_events": 50, "total_events": 3}, 5)
    ok = dv.breakdown_verdict(
        {"items": [{"type": "a", "outcome": "ok", "count": 2}],
         "excluded_noise_events": 1, "total_events": 10}, 5)
    assert ok["total_events"] == 10
    with pytest.raises(ValueError):
        dv.timeseries_verdict(
            {"buckets": [{"total": 1, "allowed": 1, "denied": 0,
                          "noise": 0}],
             "sampled_events": 10, "actual_events": 2,
             "sampled_lt_actual": False}, 1, 10, 2)


def test_adapter_facts_and_judge_inputs_judged(monkeypatch):
    assert da._fact(SECRET)["kind"] == "other"
    assert da._fact(SECRET.encode())["kind"] == "other"
    sent = {}

    class _Fake:
        def call(self, method, space, params):
            sent.update(params)
            return {"buckets": [{"total": 0, "allowed": 0,
                                  "denied": 0, "noise": 0}],
                    "sampled_events": 1, "actual_events": 1,
                    "sampled_lt_actual": False}

    fake = _Fake()
    monkeypatch.setattr(da, "default_client", lambda: fake)
    da.judge_timeseries(
        1, [{"bucket": 9999, "event_type": SECRET,
             "outcome": {"x": SECRET}}], 1, 1)
    assert sent["events"] == [
        {"bucket": -1, "event_type": None, "outcome": ""}]
    with pytest.raises(ValueError):
        da.judge_timeseries(1, [], "1", 1)
    with pytest.raises(ValueError):
        da.judge_breakdown([(SECRET + ":ok", 1)], 1)
    assert SECRET not in str(sent)


def test_sidecar_transport_hooks_and_names():
    class _Boom(Exception):
        @property
        def message(self):
            raise RuntimeError(SECRET)

    class _Side:
        def call(self, *a, **k):
            raise _Boom()

    with pytest.raises(da.SidecarUnavailableError) as exc:
        da.sidecar_transport(_Side())(
            {"space_id": "s1", "method": "timeseries",
             "params": {}})
    assert SECRET not in str(exc.value)
    with pytest.raises(da.SidecarUnavailableError):
        da.sidecar_transport(_Side())({"space_id": "s1"})
    secret_cls = type(SECRET.replace("-", "_"), (Exception,), {})

    class _Side2:
        def call(self, *a, **k):
            raise secret_cls()

    with pytest.raises(da.SidecarUnavailableError) as exc:
        da.sidecar_transport(_Side2())(
            {"space_id": "s1", "method": "timeseries",
             "params": {}})
    assert SECRET.replace("-", "_") not in str(exc.value)


def test_build_request_params_judged():
    with pytest.raises(da.DashboardAnalyticsContractError):
        da.build_request("timeseries", "global_legacy",
                         {"x": {"y": SECRET}})
    with pytest.raises(da.DashboardAnalyticsContractError):
        da.build_request("timeseries", "global_legacy",
                         {"big": "A" * 100000})
    ok = da.build_request("clamp_days", "global_legacy",
                          {"days": {"kind": "int", "value": "14",
                                    "truthy": True}})
    assert ok["params"]["days"]["value"] == "14"
