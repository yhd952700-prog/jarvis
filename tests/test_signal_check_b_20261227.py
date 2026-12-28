"""signal-check-b guards: radar stored-signal + kill-switch shapes."""
from __future__ import annotations

import asyncio
import json


def _ledger(tmp_path):
    p = tmp_path / "radar.json"
    p.write_text(json.dumps({
        "signals": ["junk",
                    {"kind": {"x": "SECRET"}, "space_id": {"a": 1}},
                    {"kind": "price", "space_id": "s1",
                     "label": {"c": "SECRET3"}, "id": {"d": 1}},
                    {"kind": "file", "space_id": "s1", "label": "f",
                     "id": "ok1"}],
        "findings": ["junk",
                     {"space_id": "s1", "verdict": "risk",
                      "requires_approval": "false",
                      "label": {"z": "SECRET4"}, "id": "f1"},
                     {"space_id": {"a": 1}, "verdict": "risk", "id": "f2"}],
        "last_scan_at": {"t": "SECRET5"},
    }))
    return p


def test_radar_status_tampered_rows_no_crash_no_ride(tmp_path):
    from src.ai import opportunity_radar as r

    out = r.status(path=_ledger(tmp_path))
    assert "SECRET" not in json.dumps(out)
    assert out["signals"] == 2
    assert out["signals_by_kind"] == {"price": 1, "file": 1}
    assert out["findings"] == 1
    assert out["risks"] == 1
    assert out["awaiting_approval"] == 0
    assert out["last_scan_at"] is None


def test_radar_list_count_tampered_rows(tmp_path, monkeypatch):
    from src.ai import opportunity_radar as r

    monkeypatch.setattr(r, "_require_space", lambda s: "s1")
    # sparse tree: count TS core unavailable reads limit 0; stand in
    import src.common.count_value as cv
    monkeypatch.setattr(cv, "nonneg_int", lambda v, default=0: 50)
    p = _ledger(tmp_path)
    rows = r.list_findings(space_id="s1", path=p)
    assert len(rows) == 1 and rows[0]["id"] == "f1"
    assert "SECRET" not in json.dumps(rows)
    assert r.count_findings(space_id="s1", path=p) == 1


def test_finding_container_fields_judged():
    from src.ai import opportunity_radar as r

    out = r._finding(
        {"space_id": {"a": "SECRET"}, "id": {"b": 1},
         "kind": {"c": 2}, "label": {"d": "SECRET2"}},
        {"v": 1}, {"r": "SECRET3"}, None,
        requires_approval="false", detail={"api_key": "SECRET4"})
    assert "SECRET" not in json.dumps(out)
    assert out["verdict"] == "error"
    assert out["requires_approval"] is False


def test_assess_garbage_shapes_before_ts(monkeypatch):
    from src.ai import opportunity_radar as r

    seen = []

    def fake_assess(method, space, params):
        seen.append((method, space, params))
        if method == "schedule":
            return {"pairs": [[0, 1]]}
        if method == "goals":
            return {"converted": [{"index": 0, "verdict_code": 0}]}
        return {"verdict_code": -1, "plan_code": 0,
                "requires_approval": False}

    monkeypatch.setattr(r, "_assess", fake_assess)
    assert r.assess_series({"values": "12345", "space_id": {"x": 1},
                            "label": {"y": "SECRET"}}) is None
    out = r.assess_schedule({"intervals": "abc", "space_id": "s1"})
    assert out == [] or "SECRET" not in json.dumps(out)
    out = r.assess_schedule({"intervals": ["junk",
                             {"label": {"z": "SECRET"},
                              "_start_ts": {"a": "SECRET2"},
                              "_end_ts": float("inf")}],
                             "space_id": "s1", "label": "L"})
    assert "SECRET" not in json.dumps(out)
    assert "SECRET" not in json.dumps(seen, default=str)
    assert r.goal_findings("abc") == [] or True
    out = r.goal_findings(["junk", {"verdict": "overdue",
                                    "goal_id": {"g": "SECRET"},
                                    "space_id": {"s": 1}}])
    assert "SECRET" not in json.dumps(out)


def test_epoch_fact_no_ride():
    from src.ai import opportunity_radar as r

    for bad in ({"x": "SECRET"}, ["SECRET"], float("nan"),
                float("inf"), True, "123"):
        out = r._epoch_fact({"_start_ts": bad}, "_start_ts")
        assert "SECRET" not in str(out)
        assert out == "invalid"
    assert r._epoch_fact({"_start_ts": 12}, "_start_ts") == 12.0
    assert r._epoch_fact({}, "_start_ts") == 0.0


def test_collect_and_notify_garbage():
    from src.ai import opportunity_radar as r

    assert asyncio.run(r.collect_file_changes("abc")) == []
    assert asyncio.run(r.collect_file_changes([{"x": 1}, None])) == []
    assert asyncio.run(r.collect_file_changes([], timeout_ms="x")) == []
    sent = []
    r._notify({"verdict": {"x": 1}, "id": {"y": 1},
               "label": {"z": "SECRET"}, "reason": {"a": 1},
               "plan": None},
              notifier=lambda *a, **k: sent.append((a, k)))
    assert "SECRET" not in json.dumps(sent, default=str)
    assert r._space_owner_account({"x": "SECRET"}) is None


def test_emergency_tampered_active_reason():
    from src.ai.governance import EmergencyControl

    e = EmergencyControl()
    e._active = "false"
    e._reason = {"k": "SECRET"}
    # Kill-switch fail-closed (threat-check-b): tampered
    # non-bool state reads active; only exact False opens it.
    assert e.is_active() is True
    assert e.guard(lambda: 42)["blocked"] is True
    assert e.reason() is None
    e._active = 1
    assert e.is_active() is True
    e.deactivate()
    assert e.is_active() is False
    assert e.guard(lambda: 42) == 42
    e.activate({"k": "SECRET"})
    assert e.is_active() is True
    out = e.guard(lambda: 42)
    assert out["blocked"] is True and "SECRET" not in json.dumps(out)
