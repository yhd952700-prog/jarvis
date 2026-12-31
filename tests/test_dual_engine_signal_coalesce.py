"""Signal coalesce judgement sole authority is the
TS core (dual281 A): signal_kind/coalesce_signals
judge through
sidecar/src/signal-coalesce-judgement.ts via the
resident test transport injected in conftest; only
typed facts cross IPC (event type / head / space
id / seq never cross) and a core outage fails
closed."""
from __future__ import annotations

import pytest

import src.dual_engine.signal_coalesce_judgement as contract
from src.gateway.events import coalesce_signals, signal_kind


class _Event:
    def __init__(self, type_, space_id, seq):
        self.type = type_
        self.space_id = space_id
        self.seq = seq


def test_signal_kind_mapped_prefixes():
    assert signal_kind("approval.requested") == "approvals"
    assert signal_kind("push.approval.x") == "approvals"
    assert signal_kind("push.sent") == "notifications"
    assert signal_kind("task.done") == "tasks"
    assert signal_kind("settings.changed") == "preferences"


def test_signal_kind_fallback_head():
    assert signal_kind("weird-thing.happened") == "weird-thing"
    assert signal_kind("custom") == "custom"
    assert signal_kind("") == "events"
    assert signal_kind(None) == "events"
    assert signal_kind("a b.c") == "events"
    assert signal_kind(".hidden") == "events"


def test_coalesce_consecutive_only():
    out = coalesce_signals([
        _Event("task.a", "s1", 1),
        _Event("task.b", "s1", 2),
        _Event("chat.a", "s1", 3),
        _Event("task.c", "s1", 4),
        _Event("task.d", "s2", 5),
    ])
    assert out == [
        {"kind": "tasks", "space_id": "s1", "seq": 2,
         "count": 2},
        {"kind": "chat", "space_id": "s1", "seq": 3,
         "count": 1},
        {"kind": "tasks", "space_id": "s1", "seq": 4,
         "count": 1},
        {"kind": "tasks", "space_id": "s2", "seq": 5,
         "count": 1},
    ]
    assert coalesce_signals([]) == []


def test_space_claim_refused():
    with pytest.raises(contract.SignalCoalesceRefusalError):
        contract.judge(
            "kind", contract.GLOBAL_SPACE,
            {"phase": "prefix", "matched_index": 0,
             "space_id": "other"})


def test_bad_facts_refused():
    with pytest.raises(contract.SignalCoalesceRefusalError):
        contract.judge(
            "kind", contract.GLOBAL_SPACE,
            {"phase": "prefix", "matched_index": 99})
    with pytest.raises(contract.SignalCoalesceRefusalError):
        contract.judge(
            "merge", contract.GLOBAL_SPACE,
            {"phase": "space", "space_eq": "yes"})


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SignalCoalesceContractError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SignalCoalesceContractError):
        signal_kind("task.done")
    with pytest.raises(contract.SignalCoalesceContractError):
        coalesce_signals([_Event("task.a", "s1", 1)])
