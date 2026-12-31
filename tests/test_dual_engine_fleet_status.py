"""Dual-engine fleet status core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.fleet_status import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    """Route fleet status adapter calls to the one-shot TS core."""
    import src.dual_engine.fleet_status as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Store:
    def export_employees(self):
        return [
            {"employee_id": "emp-secret-1", "name": "巡检 Bot",
             "owner_account_id": "root", "probation": None,
             "total_tasks_submitted": 5, "total_tasks_completed": 3,
             "total_tasks_failed": 1},
            {"employee_id": "emp-secret-2", "name": "老 Bot",
             "owner_account_id": "root", "probation": None,
             "total_tasks_submitted": 9, "total_tasks_completed": 9,
             "total_tasks_failed": 0},
        ]


class _Queue:
    def status(self):
        return {"queued": 7}


class _Ledger:
    def summary(self):
        return {"by_status": {"running": 3, "completed": 10,
                              "pending": 2}}


class _Routines:
    def list_routines(self, limit=200):
        return [
            {"id": "r1", "name": "晨报", "enabled": True,
             "auto_paused": False, "first_run_pending": True,
             "trigger_type": "cron", "action_kind": "chat",
             "agent_bot": "emp-secret-1"},
            {"id": "r2", "name": "巡检", "enabled": False,
             "auto_paused": True, "first_run_pending": False,
             "trigger_type": "cron", "action_kind": "chat",
             "agent_bot": "emp-secret-2"},
        ]


def _build(**over):
    from src.ai.fleet_status import build_fleet_status

    kw = dict(employee_store=_Store(), queue=_Queue(),
              ledger=_Ledger(), routine_store=_Routines(), now=123.0)
    kw.update(over)
    return build_fleet_status(**kw)


def test_aggregation_judgement(ts_core, monkeypatch):
    import src.ai.resident_pump as pump
    import src.ai.providers as providers

    monkeypatch.setattr(pump, "get_pump_status",
                        lambda: {"counts": {"running": 4}})
    monkeypatch.setattr(
        providers, "get_provider_health_registry",
        lambda: type("R", (), {"snapshot": lambda self: [
            {"provider": "p1", "cooling_down": True},
            {"provider": "p2", "cooling_down": False}]})())
    view = _build()
    assert view["bots"]["total"] == 2
    assert view["routines"] == {
        "routines": view["routines"]["routines"], "total": 2,
        "enabled": 1, "auto_paused": 1, "first_run_pending": 1}
    assert view["circuits"]["cooling_down"] == 1
    assert view["headline"] == {
        "running_bots": 4, "active_tasks": 5, "queued_tasks": 7,
        "circuits_cooling_down": 1}


def test_degraded_section_counts_zero(ts_core):
    class _Boom:
        def status(self):
            raise RuntimeError("queue down")

    view = _build(queue=_Boom())
    assert "error" in view["queue"]
    assert view["headline"]["queued_tasks"] == 0
    assert view["headline"]["active_tasks"] == 5


def test_identity_never_crosses_ipc(monkeypatch):
    import src.dual_engine.fleet_status as contract

    seen = {}

    class _Capture:
        def call(self, method, space_id, params):
            seen.update(params)
            return {"bots": {"total": 2, "on_probation": 0,
                             "supervised": 0, "promoted": 2},
                    "routines": {"total": 2, "enabled": 1,
                                 "auto_paused": 1,
                                 "first_run_pending": 1},
                    "circuits": {"cooling_down": 0},
                    "headline": {"running_bots": 0, "active_tasks": 5,
                                 "queued_tasks": 7,
                                 "circuits_cooling_down": 0}}

    monkeypatch.setattr(contract, "default_client", lambda: _Capture())
    _build()
    blob = repr(seen)
    for secret in ("emp-secret", "巡检", "晨报", "root"):
        assert secret not in blob


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.fleet_status as contract
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *args, **kwargs):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        _build()


def test_python_judgement_deleted():
    text = (ROOT / "src/ai/fleet_status.py").read_text(encoding="utf-8")
    assert "fleet-status.ts" in text
    for marker in ("sum(1 for b in bots", "sum(1 for r in items",
                   "TERMINAL_TASK_STATES\n    )"):
        assert marker not in text
    ts = (ROOT / "sidecar/src/fleet-status.ts").read_text(encoding="utf-8")
    assert "dispatchFleetStatus" in ts
