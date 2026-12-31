"""Usage-check c guard: usage_summary presentation adapter shapes.

Probe-proven 2026-12-27: window days bool/float/negative/huge/
container crashed or read as a real window; a tampered events
page (bare-string events, has_more="false") looped forever
extending characters; summary base garbage rode secret /
"false" read cost_complete / bare unknown_models split per
character / non-dict crashed 500; analytics/spend-gate/llm-eval
side views rode secret keys, NaN and raw exception text.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.gateway.usage_summary as u

SECRET = "SECRETKEY123"


def test_window_days_judged():
    assert u._window_since(None) is None
    assert u._window_since(30)
    for bad in (True, 1.9, -5, 0, 366, 10 ** 9, "30",
                {"api_key": SECRET}):
        with pytest.raises(ValueError) as exc:
            u._window_since(bad)
        assert SECRET not in str(exc.value)


def test_iter_events_page_judged(monkeypatch):
    pages = [
        {"events": [{"id": 1}], "has_more": True},
        {"events": [{"id": 2}], "has_more": False},
    ]
    monkeypatch.setattr(u, "usage_events",
                        lambda *a, **k: pages.pop(0))
    rows = u._iter_window_events(
        "p", include_callers=True, owners=None, since=None)
    assert [r["id"] for r in rows] == [1, 2]
    for bad in (
            {"events": "abc", "has_more": "false"},
            {"events": [], "has_more": True},
            {"events": [{"id": 1}, "x"], "has_more": False},
            ["x"],
            {"events": [{"id": 1}]},
    ):
        calls = {"n": 0}

        def page(*a, **k):
            calls["n"] += 1
            if calls["n"] > 3:
                raise RuntimeError("loop")
            return bad

        monkeypatch.setattr(u, "usage_events", page)
        with pytest.raises(ValueError):
            u._iter_window_events(
                "p", include_callers=True, owners=None, since=None)


def _client(monkeypatch, base):
    monkeypatch.setattr(u, "usage_summary", lambda *a, **k: base)
    monkeypatch.setattr(
        u, "usage_events",
        lambda *a, **k: {"events": [], "has_more": False,
                         "by_model": [], "total": 0,
                         "cost": 0, "cost_complete": True,
                         "unknown_models": [],
                         "cost_message": "", "budget_note": ""})
    monkeypatch.setattr(u, "_group_tasks", lambda e, s=None: [])
    monkeypatch.setattr(u, "_group_bots", lambda e, s=None: [])
    monkeypatch.setattr(u, "_llm_eval_view", lambda s, v: {})
    monkeypatch.setattr(u, "_analytics_view", lambda e, s: {})
    monkeypatch.setattr(u, "_spend_gate_view", lambda: {})
    import src.dual_engine.usage_grouping as ug
    monkeypatch.setattr(ug, "judge_model_calls",
                        lambda e, space_id=None: {})
    app = FastAPI()
    app.include_router(u.build_router(lambda: None))
    return TestClient(app, raise_server_exceptions=False)


def test_summary_base_judged(monkeypatch):
    good = {"calls": 2, "tokens_in": 10, "tokens_out": 5,
            "cost": 1.5, "cost_complete": False,
            "unknown_models": ["mystery"],
            "cost_message": "存在未定价模型",
            "budget_note": "note",
            "by_model": [{"model": "m1", "tokens_in": 10,
                          "tokens_out": 5,
                          "tokens_cache_read": 0,
                          "tokens_cache_write": 0,
                          "total_tokens": 15, "cost": 1.5,
                          "pricing_status": "priced",
                          "message": ""}]}
    resp = _client(monkeypatch, good).get("/v1/usage/summary")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["calls"] == 2 and body["cost_complete"] is False
    assert body["unknown_models"] == ["mystery"]
    assert body["by_model"][0]["calls"] == 0
    for bad in (
            {**good, "cost_complete": "false"},
            {**good, "cost": float("nan")},
            {**good, "cost": -1},
            {**good, "calls": {"api_key": SECRET}},
            {**good, "calls": -5},
            {**good, "tokens_in": True},
            {**good, "unknown_models": "alice"},
            {**good, "unknown_models": [{"api_key": SECRET}]},
            {**good, "cost_message": {"api_key": SECRET}},
            {**good, "by_model": "abc"},
            {**good, "by_model": ["x"]},
            {**good, "by_model": [{"model": {"api_key": SECRET}}]},
            ["SECRET"],
    ):
        resp = _client(monkeypatch, bad).get("/v1/usage/summary")
        assert resp.status_code == 502, (bad, resp.text)
        assert SECRET not in resp.text


def test_side_views_judged(monkeypatch):
    import src.common.analytics_query as aq
    monkeypatch.setattr(aq, "usage_analytics",
                        lambda e: ["SECRET"])
    view = u._analytics_view([], "s1")
    assert view["available"] is False and SECRET not in str(view)
    monkeypatch.setattr(
        aq, "usage_analytics",
        lambda e: {"engine": "duckdb", "available": True,
                   "calls": 1, "total_tokens": 3,
                   "daily_by_model": [
                       {"date": "2026-01-01", "model": "m",
                        "calls": 1, "tokens_in": 1,
                        "tokens_out": 2, "total_tokens": 3,
                        "cost_known_part": 0.5,
                        "cost_complete": True}],
                   "p95_total_tokens": 3.0,
                   "cost_known_part": 0.5,
                   "cost_complete": True,
                   "api_key": SECRET, "n": float("nan")})
    view = u._analytics_view([], "s1")
    assert view["calls"] == 1 and view["space_id"] == "s1"
    assert SECRET not in str(view)

    import src.ai.budget as bud

    def boom():
        raise RuntimeError("boom " + SECRET)

    monkeypatch.setattr(bud, "spend_gate_summary", boom)
    view = u._spend_gate_view()
    assert view["employees"] == [] and SECRET not in str(view)
    monkeypatch.setattr(
        bud, "spend_gate_summary",
        lambda: {"employees": "alice", "api_key": SECRET})
    view = u._spend_gate_view()
    assert SECRET not in str(view)
    monkeypatch.setattr(
        bud, "spend_gate_summary",
        lambda: {"employees": [], "tasks": [],
                  "truncated": False,
                  "suggested_limits": {"task_cost_limit": 1.0},
                  "default_limits": {"task_cost_limit": 1.0},
                  "api_key": SECRET})
    view = u._spend_gate_view()
    assert view["employees"] == [] and SECRET not in str(view)

    import src.evaluation.llm_eval as le
    monkeypatch.setattr(
        le, "eval_summary",
        lambda **k: {"api_key": SECRET, "total": "false"})
    view = u._llm_eval_view("s1", None)
    assert view["total"] == 0 and SECRET not in str(view)
    monkeypatch.setattr(
        le, "eval_summary",
        lambda **k: {"engine": "opik-local", "total": 2,
                     "by_metric": [{"metric": "m", "count": 2,
                                    "avg": 0.5, "min": 0.0,
                                    "max": 1.0}],
                     "space_id": "s1", "api_key": SECRET})
    view = u._llm_eval_view("s1", None)
    assert view["total"] == 2 and SECRET not in str(view)
