"""Dual-engine decision twin core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.decision_twin import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.decision_twin as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


class _Entry:
    def __init__(self, value):
        self.value = value


class _Kernel:
    def __init__(self):
        self.rows = {}
        self.deleted = []

    def recall(self, key, tier_filter=None, space_id=None):
        rows = self.rows.get(space_id)
        return None if rows is None else _Entry(rows)

    def store(self, key, rows, tier=None, tags=None, space_id=None):
        self.rows[space_id] = rows

    def delete_by_key(self, key, space_id=None):
        self.deleted.append(space_id)
        self.rows.pop(space_id, None)


def test_add_delete_summary_through_ts_core(ts_core):
    from src.ai import decision_twin

    kernel = _Kernel()
    with pytest.raises(decision_twin.DecisionTwinError):
        decision_twin.add_entry("decision_style", "x", kernel=kernel)
    row = decision_twin.add_entry(
        "decision_style", "  先看风险  ", consent=True,
        space_id="s1", kernel=kernel)
    assert row["text"] == "先看风险"
    decision_twin.add_entry(
        "boundary", "不碰", consent=True, space_id="s1", kernel=kernel)
    assert decision_twin.summary(space_id="s1", kernel=kernel) == {
        "total": 2,
        "counts": {"decision_style": 1, "relationship": 0, "boundary": 1},
        "consent_required": True,
    }
    assert decision_twin.delete_entry(row["id"], space_id="s1", kernel=kernel)
    assert decision_twin.clear_entries(space_id="s1", kernel=kernel) == 1
    assert kernel.deleted == ["s1"]


def test_core_unavailable_fails_closed_records_nothing(monkeypatch):
    import src.dual_engine.decision_twin as contract
    from src.ai import decision_twin
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    kernel = _Kernel()
    kernel.rows["s1"] = [{"id": "a", "kind": "boundary", "text": "t"}]
    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        decision_twin.add_entry(
            "boundary", "t", consent=True, space_id="s1", kernel=kernel)
    with pytest.raises(SidecarUnavailableError):
        decision_twin.delete_entry("a", space_id="s1", kernel=kernel)
    with pytest.raises(SidecarUnavailableError):
        decision_twin.summary(space_id="s1", kernel=kernel)
    assert kernel.rows["s1"] == [{"id": "a", "kind": "boundary", "text": "t"}]
    assert kernel.deleted == []


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.decision_twin import DecisionTwinRefusalError

    with pytest.raises(DecisionTwinRefusalError):
        ts_core.call("clear", "s1", {
            "decision_twin_space_id": "other-space",
            "row_count": 0,
        })
