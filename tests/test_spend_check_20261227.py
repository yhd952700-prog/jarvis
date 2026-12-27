"""spend-check 2026-12-27 guards: usage-spend adapter shapes."""
from __future__ import annotations

import pytest

SECRET = "SECRETXYZ"
BUCKET = {"calls": 1, "tokens_in": "3", "tokens_out": "2",
          "cost_known_part": "1.5", "cost": "1.5",
          "cost_complete": True, "unpriced_rows": 0}


def _fake(monkeypatch, verdict):
    import src.dual_engine.usage_spend as u

    class Fake:
        def call(self, *a, **k):
            return verdict
    monkeypatch.setattr(u, "default_client", lambda: Fake())
    return u


def test_envelope_build_judged():
    from src.dual_engine import usage_spend as u
    assert u.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert u.envelope_space_id("x" * 100000) == "global_legacy"
    assert u.envelope_space_id("space-a") == "space-a"
    for method, space, params in [
            (["bucket"], "global_legacy", {}),
            ("nope-" + SECRET, "global_legacy", {}),
            ("bucket", "global_legacy", "abc"),
            ("bucket", {"api_key": SECRET}, {})]:
        with pytest.raises(Exception) as ei:
            u.build_request(method, space, params)
        assert SECRET not in str(ei.value)
    req = u.build_request("bucket", "global_legacy",
                          {"api_key": SECRET, "rows": []})
    assert SECRET not in repr(req)


def test_unwrap_client_sidecar_judged():
    from src.dual_engine import usage_spend as u
    for resp in ["junk", {"ok": False, "error": "junk-" + SECRET},
                 {"ok": False, "error": {"name": {"api_key": SECRET},
                                          "message": {"token": SECRET}}}]:
        with pytest.raises(Exception) as ei:
            u.unwrap_response(resp)
        assert SECRET not in str(ei.value)
    def boom(req):
        raise RuntimeError("boom " + SECRET)
    with pytest.raises(Exception) as ei:
        u.UsageSpendClient(boom).call("bucket", "global_legacy", {})
    assert SECRET not in str(ei.value)
    calls = []
    class SC:
        def call(self, *a, **k):
            calls.append(a)
            return {"outcome": {}}
    with pytest.raises(Exception):
        u.sidecar_transport(SC())(
            {"space_id": {"api_key": SECRET}, "method": "bucket",
             "params": {"api_key": SECRET}})
    assert calls == []
    class SC2:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(Exception):
        u.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": "bucket", "params": {}})
    class SC3:
        def call(self, *a, **k):
            raise RuntimeError("down " + SECRET)
    with pytest.raises(Exception) as ei:
        u.sidecar_transport(SC3())(
            {"space_id": "global_legacy", "method": "bucket", "params": {}})
    assert SECRET not in str(ei.value)


def test_verdict_bucket_judged(monkeypatch):
    u = _fake(monkeypatch, {"error": None, **BUCKET})
    assert u.judge_bucket([])["cost"] == 1.5
    for verdict in [
            "junk", {}, {"error": {"api_key": SECRET}},
            {"error": "EvilError", "message": "boom " + SECRET},
            {"error": None, **BUCKET, "calls": {"api_key": SECRET}},
            {"error": None, **BUCKET, "cost_complete": "false"},
            {"error": None, **BUCKET, "unpriced_rows": -3},
            {"error": None, **BUCKET, "cost_known_part": {"x": SECRET}},
            {"error": None, **BUCKET, "tokens_in": "5x"}]:
        _fake(monkeypatch, verdict)
        with pytest.raises(Exception) as ei:
            u.judge_bucket([])
        assert SECRET not in str(ei.value)


def test_verdict_grouped_and_model_judged(monkeypatch):
    spend = {"error": None, "daily": [{"index": 0, **BUCKET}],
             "weekly": [], "monthly": [], "rows_without_date": 0,
             "total": BUCKET}
    u = _fake(monkeypatch, spend)
    out = u.judge_spend([{"created_at": "2026-12-21", "cost": 1.5}])
    assert out["daily"][0]["date"] == "2026-12-21"
    bad = dict(spend, daily=[{"index": 99, **BUCKET}])
    _fake(monkeypatch, bad)
    with pytest.raises(Exception):
        u.judge_spend([{"created_at": "2026-12-21", "cost": 1.5}])
    model = {"error": None, "models": [
        {"index": 0, **BUCKET, "share_pct": "100",
         "pricing_status": "priced"}]}
    _fake(monkeypatch, model)
    out = u.judge_model_share([{"model": {"api_key": SECRET}, "cost": 1}])
    assert SECRET not in repr(out)
    bad_model = {"error": None, "models": [
        {"index": 0, **BUCKET, "share_pct": "100",
         "pricing_status": "evil-" + SECRET}]}
    _fake(monkeypatch, bad_model)
    with pytest.raises(Exception) as ei:
        u.judge_model_share([{"model": "m", "cost": 1}])
    assert SECRET not in str(ei.value)


def test_judge_inputs_and_employee_verdict(monkeypatch):
    u = _fake(monkeypatch, {"error": None, **BUCKET})
    for bad in ["abc", None, {"created_at": "2026-01-01"}]:
        with pytest.raises(ValueError):
            u.judge_bucket(bad)
        with pytest.raises(ValueError):
            u.judge_spend(bad)
    import src.dual_engine.usage_grouping as g
    monkeypatch.setattr(g, "judge_bot_ids",
                        lambda rows: ["bot-a"] * len(rows))
    row = {"index": 0, "open": 1, "running": 0, "completed": 0,
           "failed": 0, "total_tasks": 1, "usage_calls": 0,
           "usage_tokens": "0", "usage_cost_known_part": "0",
           "usage_unpriced_rows": 0}
    _fake(monkeypatch, {"error": None, "rows": [row]})
    out = u.judge_employee_load(
        [{"status": {"api_key": SECRET}}], [],
        lambda t: {"api_key": SECRET}, "completed", "failed", {"pending"})
    assert SECRET not in repr(out)
    _fake(monkeypatch, {"error": None, "rows": [dict(row, index=99)]})
    with pytest.raises(Exception):
        u.judge_employee_load(
            [{"status": "pending"}], [], lambda t: "bot-a",
            "completed", "failed", {"pending"})


def test_row_fact_error_message_no_value():
    from src.dual_engine import usage_spend as u
    fact = u._row_fact({"cost": SECRET, "tokens_in": SECRET})
    assert SECRET not in repr(fact)
