"""fleet-check guard: fleet residual identity/count/verdict shapes.

Probe-proven 2026-12-28: routines section read ``id`` while the
real store writes ``routine_id`` (every routine id blank),
shadow duplicate routines double-counted, container/secret/
shadow text rode, inf/far-future timestamps rode; circuits
section echoed raw snapshot rows (secret hints/reason, huge/
negative counts, ``"false"`` cooling) and one garbage row
crashed the whole section; ledger shadow status COMPLETED
counted active beside terminal completed, secret status and
negative/string counts rode aggregate params, pump/queue
string counts coerced by int(); a tampered core verdict
(negative/huge/string headline, count fabrication) rode or
crashed; section errors echoed exception text; generated_at
NaN rode; TS aggregate accepted negative/huge counts,
duplicate ledger status rows and colliding probation codes
(triple-counted); ops fleet_view double-counted case-shadow
bots, secret names/current-item rode, verdict count 999 rode.
"""
import sys
import types

import pytest

TOK = "sk-" + "A" * 32


def test_routines_judged_identity_timestamps_dedupe():
    from src.ai.fleet_status import _routines_section

    class Store:
        def list_routines(self, *, limit=200):
            return [
                {"routine_id": "r1", "name": "晨间简报",
                 "enabled": True, "auto_paused": False,
                 "first_run_pending": False,
                 "trigger_type": "schedule",
                 "action_kind": "agent_goal", "agent_bot": "alice",
                 "next_run_at": 123.0, "last_run_at": 100.0},
                {"routine_id": "R1", "name": TOK, "enabled": True,
                 "trigger_type": "../x", "action_kind": "(agent_goal)",
                 "agent_bot": "%61lice",
                 "next_run_at": float("inf"),
                 "last_run_at": 99999999999.0},
                {"id": ["x"], "name": {"a": 1}, "enabled": "false",
                 "trigger_type": 123, "next_run_at": "tomorrow"},
                "garbage",
                {"routine_id": "r2", "id": "other", "name": "双身份",
                 "enabled": True},
            ] + [{"routine_id": f"g{i}", "name": "g",
                  "enabled": False} for i in range(300)]

    rows = _routines_section(Store())["routines"]
    assert TOK not in repr(rows)
    ids = [r["id"] for r in rows]
    assert ids[0] == "r1" and ids.count("r1") == 1
    assert "R1" not in ids and "r2" not in ids
    first = rows[0]
    assert first["enabled"] is True
    assert first["next_run_at"] == 123.0
    for row in rows:
        assert type(row["name"]) is str and "{" not in row["name"]
        for key in ("next_run_at", "last_run_at"):
            value = row[key]
            assert value is None or 0 <= value <= 4102444800
    assert len(rows) <= 200


def test_circuits_judged_rows_garbage_no_crash(monkeypatch):
    import src.ai.providers as prov
    from src.ai.fleet_status import _circuits_section

    class Reg:
        def snapshot(self):
            return [
                {"key": "openai", "cooling_down": "false",
                 "consecutive_failures": -3,
                 "circuit_opens": 10 ** 30, "last_reason": TOK,
                 "last_hints": {"api_key": TOK, "retry": "later"},
                 "cooldown_remaining_seconds": float("inf")},
                {"key": "OPENAI", "cooling_down": True,
                 "consecutive_failures": 2, "circuit_opens": 1,
                 "last_reason": "rate_limited", "last_hints": {},
                 "cooldown_remaining_seconds": 30.0},
                "garbage-row",
                {"key": "anthropic", "cooling_down": True,
                 "consecutive_failures": 5, "circuit_opens": 2,
                 "last_reason": "timeout", "last_hints": {},
                 "cooldown_remaining_seconds": 12.5},
            ]

    monkeypatch.setattr(prov, "get_provider_health_registry",
                        lambda: Reg())
    rows = _circuits_section()["circuits"]
    assert TOK not in repr(rows)
    keys = [r["key"] for r in rows]
    assert keys == ["openai", "anthropic"]
    assert rows[0]["cooling_down"] is False
    assert rows[0]["consecutive_failures"] == 0
    assert rows[0]["circuit_opens"] == 10 ** 12
    assert rows[0]["cooldown_remaining_seconds"] == 0.0
    assert rows[1]["cooling_down"] is True


def _fake_client(monkeypatch, verdict):
    import src.dual_engine.fleet_status as contract

    captured = {}

    class Fake:
        def call(self, method, space, params):
            captured.update(params)
            return verdict

    monkeypatch.setattr(contract, "default_client", lambda: Fake())
    return captured


def _build(monkeypatch, verdict, **over):
    import src.ai.fleet_status as fs

    captured = _fake_client(monkeypatch, verdict)
    monkeypatch.setattr(fs, "_pumps_section", lambda: {
        "resident": True, "counts": {"running": "2",
                                     "suspended": -1, "stopped": 1},
        "pumps": {"alice": {"bot_id": "alice", "state": "running",
                            "resident": True,
                            "current_item_id": TOK,
                            "last_error": TOK,
                            "monthly_tokens_used": "9"},
                  "ALICE": {"bot_id": "ALICE", "state": "paused"}},
        "api_key": TOK})

    class ES:
        def export_employees(self):
            return []

    class Q:
        def status(self):
            return {"queued": "3", "running": 1, "overflow": -2,
                    "max_concurrency": 3, "max_queue": 50,
                    "running_ids": ["a", "A", TOK, 5],
                    "message": "ok", "api_key": TOK}

    class L:
        def summary(self):
            return {"db_path": "/home/x/" + TOK,
                    "schema_version": 3,
                    "counts": {"tasks": "9", "steps": 7, "runs": -1},
                    "by_status": {"completed": "2", "executing": 1,
                                  "COMPLETED": 5, TOK: 7,
                                  "failed": -4},
                    "by_priority": {"high": 2, "HIGH": 1},
                    "recent_migrations": [
                        {"migration_id": "m1", "source_path": TOK,
                         "error": TOK, "entries_scanned": "5"}]}

    class RS:
        def list_routines(self, *, limit=200):
            return []

    kw = {"employee_store": ES(), "queue": Q(), "ledger": L(),
          "routine_store": RS(), "now": 4242.0}
    kw.update(over)
    return fs.build_fleet_status(**kw), captured


_GOOD = {"bots": {"total": 0, "on_probation": 0, "supervised": 0,
                  "promoted": 0},
         "routines": {"total": 0, "enabled": 0, "auto_paused": 0,
                      "first_run_pending": 0},
         "circuits": {"cooling_down": 0},
         "headline": {"running_bots": 1, "active_tasks": 1,
                      "queued_tasks": 0,
                      "circuits_cooling_down": 0}}


def test_aggregate_params_and_sections_judged(monkeypatch):
    view, params = _build(monkeypatch, dict(_GOOD))
    assert TOK not in repr(view)
    # shadow COMPLETED folds into terminal completed; secret
    # status dropped; string/negative counts judged
    ledger = {row["status"]: row["count"]
              for row in params["ledger"]}
    assert sorted(ledger.values()) == [0, 1, 5]
    assert params["pump_running"] == 1
    assert params["queue_queued"] == 0
    assert view["queue"]["queued"] == 0
    assert view["queue"]["running_ids"] == ["a"]
    assert view["ledger"]["by_status"] == {
        "completed": 5, "executing": 1, "failed": 0}
    assert view["ledger"]["counts"] == {
        "tasks": 6, "steps": 7, "runs": 0}
    assert "db_path" not in view["ledger"]
    assert list(view["pumps"]["pumps"]) == ["alice"]
    assert view["pumps"]["counts"]["running"] == 1
    assert view["generated_at"] == 4242.0


def test_tampered_verdict_and_now_fail_closed(monkeypatch):
    bad = dict(_GOOD)
    bad["headline"] = {"running_bots": -5, "active_tasks": 10 ** 30,
                       "queued_tasks": "x",
                       "circuits_cooling_down": True}
    with pytest.raises(RuntimeError):
        _build(monkeypatch, bad)
    fabricated = dict(_GOOD)
    fabricated["bots"] = {"total": 999, "on_probation": 999,
                          "supervised": 0, "promoted": 0,
                          "bots": [{"name": TOK}]}
    with pytest.raises(RuntimeError):
        _build(monkeypatch, fabricated)
    view, _ = _build(monkeypatch, dict(_GOOD), now=float("nan"))
    assert view["generated_at"] > 0
    assert view["generated_at"] == view["generated_at"]


def test_section_error_no_echo():
    from src.ai.fleet_status import _section

    def boom():
        raise RuntimeError("failed with " + TOK)

    out = _section(boom)
    assert TOK not in repr(out)
    assert "RuntimeError" in out["error"]


def test_ts_aggregate_refuses_garbage_counts():
    from src.dual_engine.fleet_status import (
        GLOBAL_SPACE, FleetStatusRefusalError, oneshot_client)

    client = oneshot_client()
    base = {"bots": [], "probation_code": -1, "supervised_code": -1,
            "promoted_code": -1, "routines": [], "circuits": [],
            "ledger": [], "terminal_codes": [],
            "pump_running": 0, "queue_queued": 0}
    for patch in (
            {"pump_running": -3},
            {"queue_queued": 10 ** 15},
            {"ledger": [{"status": 0, "count": -5}]},
            {"ledger": [{"status": 1, "count": 7},
                        {"status": 1, "count": 7}]},
            {"bots": [{"state": 0}], "probation_code": 0,
             "supervised_code": 0, "promoted_code": 0},
    ):
        with pytest.raises(FleetStatusRefusalError):
            client.call("aggregate", GLOBAL_SPACE,
                        {**base, **patch})


def test_ops_fleet_view_judged_identity_verdict(monkeypatch):
    import src.dual_engine.ops_fleet as of
    from src.ai.ops_console import fleet_view

    class Fake:
        def call(self, method, space, params):
            if method == "fleet_ids":
                return {"bot_id_codes": [0, 1], "error": None}
            return {"rows": [
                {"name_code": 0, "state_code": 1,
                 "probation_state_code": 2,
                 "level_from_probation": True,
                 "pending_from_probation": True,
                 "paused": False, "taken_over": False},
                {"name_code": 1, "state_code": 1,
                 "probation_state_code": 2,
                 "level_from_probation": True,
                 "pending_from_probation": True,
                 "paused": False, "taken_over": False}],
                "count": 999, "error": None}

    monkeypatch.setattr(of, "default_client", lambda: Fake())
    fake = types.ModuleType("src.ai.probation")
    fake.probation_state = lambda bot: {
        "state": "probation", "level": "x",
        "pending_approvals": -1}
    old = sys.modules.get("src.ai.probation")
    sys.modules["src.ai.probation"] = fake

    class Store:
        def is_paused(self, bot_id):
            return False

        def takeover_of(self, bot_id):
            return None

    bots = [{"bot_id": "alice", "name": "Alice"},
            {"bot_id": "ALICE", "name": TOK},
            {"bot_id": ["x"], "name": {"y": 1}},
            {"bot_id": "bob", "name": TOK}]
    try:
        with pytest.raises(RuntimeError):
            fleet_view(
                bots=bots,
                pump_status={"pumps": {
                    "alice": {"state": "running",
                              "current_item_id": TOK}}},
                store=Store())
    finally:
        if old is None:
            sys.modules.pop("src.ai.probation", None)
        else:
            sys.modules["src.ai.probation"] = old
