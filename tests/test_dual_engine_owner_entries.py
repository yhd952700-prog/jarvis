"""Owner entries visibility judgement: TS sole authority (dual123 A).

The owner-view judgement of src/gateway/owner_entries.py (hide
internal entries and merged double doors from the owner view,
include_internal returns all, filtered counts) lives in
sidecar/src/owner-entries.ts; Python only extracts typed facts
(include_internal boolean, per-entry internal/merged booleans)
and refills entry dicts locally by index. Entry ids, labels,
targets and chat hints never cross IPC. Core unavailable fails
closed.
"""
from __future__ import annotations

import pytest

from src.dual_engine import owner_entries as contract
from src.gateway import owner_entries as entries_module


def test_contract_methods_and_envelope():
    assert "resolve" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_owner_visible_entries_through_ts_core():
    visible = entries_module.owner_visible_entries()
    labels = [e["label"] for e in visible]
    assert "首页" in labels
    assert "主机命令白名单" not in labels
    assert "记提醒" not in labels
    expected = [
        dict(e) for e in entries_module.ENTRIES
        if not e["internal"] and not e["merged_into"]
    ]
    assert visible == expected


def test_all_entries_and_route_counts_through_ts_core():
    assert entries_module.all_entries() == [
        dict(e) for e in entries_module.ENTRIES
    ]
    plan = entries_module.resolve_owner_entries(False)
    assert plan["total_registered"] == len(entries_module.ENTRIES)
    assert plan["count"] == len(entries_module.owner_visible_entries())
    assert plan["internal_filtered"] == sum(
        1 for e in entries_module.ENTRIES if e["internal"])
    assert plan["merged_filtered"] == sum(
        1 for e in entries_module.ENTRIES
        if e["merged_into"] and not e["internal"])
    plan_all = entries_module.resolve_owner_entries(True)
    assert plan_all["count"] == plan_all["total_registered"]
    assert plan_all["internal_filtered"] == plan["internal_filtered"]
    assert plan_all["merged_filtered"] == plan["merged_filtered"]


def test_core_unavailable_fails_closed(monkeypatch):
    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        entries_module.owner_visible_entries()
