"""Dual-engine ops fleet core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.ops_fleet import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.ops_fleet as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Store:
    def __init__(self, paused=(), taken=()):
        self._paused = set(paused)
        self._taken = set(taken)

    def is_paused(self, bot_id):
        return bot_id in self._paused

    def takeover_of(self, bot_id):
        return {"bot_id": bot_id} if bot_id in self._taken else None


def test_fleet_view_through_ts_core(ts_core, monkeypatch):
    import src.ai.probation as probation
    from src.ai import ops_console as ops

    monkeypatch.setattr(
        probation, "probation_state",
        lambda bot: {"state": "probation", "level": 1,
                     "pending_approvals": 2})
    view = ops.fleet_view(
        bots=[{"bot_id": "bot-a", "name": "A"},
              {"name": "only-name"},
              {}],
        pump_status={"pumps": {"bot-a": {"state": "running",
                                         "current_item_id": "t1"}}},
        store=_Store(paused={"only-name"}, taken={""}))
    assert view["count"] == 3
    first, second, third = view["bots"]
    assert first == {
        "bot_id": "bot-a", "name": "A", "state": "running",
        "probation_state": "probation", "probation_level": 1,
        "pending_approvals": 2, "paused": False, "taken_over": False,
        "current_item_id": "t1",
    }
    assert second["bot_id"] == "only-name"
    assert second["name"] == "only-name"
    assert second["state"] == "paused"
    assert second["paused"] is True
    assert third["bot_id"] == ""
    assert third["name"] == ""
    assert third["state"] == "idle"
    assert third["taken_over"] is True


def test_fleet_probation_failure_promoted(ts_core, monkeypatch):
    import src.ai.probation as probation
    from src.ai import ops_console as ops

    def boom(bot):
        raise RuntimeError("probation down")

    monkeypatch.setattr(probation, "probation_state", boom)
    view = ops.fleet_view(
        bots=[{"bot_id": "bot-a", "name": "A"}],
        pump_status={"pumps": {}}, store=_Store())
    row = view["bots"][0]
    assert row["probation_state"] == "promoted"
    assert row["probation_level"] is None
    assert row["pending_approvals"] == 0


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.ops_fleet import OpsFleetRefusalError

    with pytest.raises(OpsFleetRefusalError):
        ts_core.call("fleet_ids", "global_legacy",
                     {"space_id": "other-space", "bots": [],
                      "empty_code": 0})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.ops_fleet as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ops.fleet_view(bots=[{"bot_id": "bot-a"}],
                       pump_status={"pumps": {}}, store=_Store())
