"""twin-check 20261226 guards: TS facts, contract, verdict consistency."""
import enum

import pytest
from fastapi import HTTPException

from src.ai import decision_twin as dt
from src.dual_engine.decision_twin import (
    DecisionTwinContractError, build_request, envelope_space_id,
    oneshot_client, unwrap_response,
)
from src.gateway.simulation_api import twin as twin_route


class _E:
    def __init__(self, v):
        self.value = v


class _K:
    def __init__(self, rows=None):
        self.rows = rows
        self.deleted = False

    def recall(self, k, tier_filter=None, space_id=None):
        return _E(self.rows) if self.rows is not None else None

    def store(self, k, v, tier=None, tags=None, space_id=None):
        self.rows = v

    def delete_by_key(self, k, space_id=None):
        self.deleted = True
        self.rows = None


ROWS = [{"id": "a1", "kind": "boundary", "text": "x"},
        {"id": "b2", "kind": "relationship", "text": "y"}]


def test_ts_facts_must_be_integers_and_rows_arrays():
    c = oneshot_client()
    bad = [
        ("add", {"consent_is_true": True,
                 "kind": {"kind": "text", "text": "boundary"},
                 "clean_length": -5}),
        ("add", {"consent_is_true": True,
                 "kind": {"kind": "text", "text": "boundary"},
                 "clean_length": 0.5}),
        ("clear", {"row_count": -3}),
        ("clear", {"row_count": 2.5}),
        ("summary", {"rows": "garbage"}),
        ("delete", {"rows": "garbage"}),
        ("add", {"consent_is_true": True,
                 "kind": {"kind": "text", "text": "boundary"},
                 "clean_length": 3, "space_id": ["other"]}),
        ("add", {"consent_is_true": True,
                 "kind": {"kind": "text", "text": "boundary"},
                 "clean_length": 3, "approval_id": "evil"}),
    ]
    for method, params in bad:
        with pytest.raises(Exception):
            c.call(method, "s1", params)
    out = c.call("summary", "s1", {"rows": [
        {"kind": {"kind": "text", "text": "constructor"}},
        {"kind": {"kind": "text", "text": "boundary"}}]})
    assert out["counts"] == {"decision_style": 0, "relationship": 0,
                             "boundary": 1}
    assert out["total"] == 2


def test_contract_shapes_fail_closed():
    assert envelope_space_id(None) == "global_legacy"
    assert envelope_space_id(" s1 ") == "s1"
    for bad in (["evil"], 123, "bad space", "x" * 200):
        with pytest.raises(DecisionTwinContractError):
            envelope_space_id(bad)
    with pytest.raises(DecisionTwinContractError):
        build_request("add", "s1", "ab")
    with pytest.raises(DecisionTwinContractError):
        unwrap_response([])
    with pytest.raises(DecisionTwinContractError):
        unwrap_response({"ok": False, "error": "boom"})
    with pytest.raises(DecisionTwinContractError):
        unwrap_response({"ok": False,
                         "error": {"name": 123, "message": ["x"]}})


def test_delete_verdict_must_match_rows(monkeypatch):
    for verdict in (
            {"deleted": True, "kept_indices": [0, 1],
             "clear_key": False},
            {"deleted": True, "kept_indices": [1], "clear_key": True},
            {"deleted": True, "kept_indices": [], "clear_key": False},
            {"deleted": False, "kept_indices": [0, 1],
             "clear_key": False}):
        k = _K([dict(r) for r in ROWS])
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError):
            dt.delete_entry("a1", kernel=k)
        assert k.rows == ROWS and not k.deleted


def test_clear_and_summary_verdicts_must_match_rows(monkeypatch):
    for verdict in ({"count": 0, "clear_key": False},
                    {"count": 1, "clear_key": True}):
        k = _K([dict(r) for r in ROWS])
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError):
            dt.clear_entries(kernel=k)
        assert k.rows == ROWS
    for verdict in (
            {"total": 999, "consent_required": True,
             "counts": {"relationship": 1, "boundary": 1}},
            {"total": 2, "consent_required": False,
             "counts": {"relationship": 1, "boundary": 1}},
            {"total": 2, "consent_required": True,
             "counts": {"relationship": 1, "boundary": 0}}):
        k = _K([dict(r) for r in ROWS])
        monkeypatch.setattr(dt, "_judge", lambda m, sp, p: verdict)
        with pytest.raises(dt.DecisionTwinError):
            dt.summary(kernel=k)


def test_add_normalizes_kind_and_copies_row(monkeypatch):
    class K(enum.Enum):
        DS = "decision_style"

    monkeypatch.setattr(dt, "_judge",
                        lambda m, sp, p: {"ok": True, "reason": None})
    k = _K()
    row = dt.add_entry(K.DS, "hello", consent=True, kernel=k)
    assert row["kind"] == "decision_style"
    row["text"] = "MUTATED"
    assert k.rows[0]["text"] == "hello"
    k2 = _K()
    with pytest.raises(dt.DecisionTwinError):
        dt.add_entry("bogus", "hello", consent=True, kernel=k2)
    assert k2.rows is None


def test_gateway_bad_space_is_422_not_500():
    with pytest.raises(HTTPException) as exc:
        twin_route(space_id="bad space\n")
    assert exc.value.status_code == 422
