"""Event json-safe judgement sole authority is the
TS core (dual282 A): _json_safe/_event_summary_text
judge through
sidecar/src/event-json-safe-judgement.ts via the
resident test transport injected in conftest; only
typed boolean facts cross IPC (event payload /
keys / values never cross) and a core outage fails
closed."""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

import src.dual_engine.event_json_safe_judgement as contract
from src.gateway.events import _event_summary_text, _json_safe


class _Event:
    def __init__(self, data):
        self.data = data


def test_json_safe_scalars_and_datetime():
    assert _json_safe(None) is None
    assert _json_safe("x") == "x"
    assert _json_safe(3) == 3
    assert _json_safe(True) is True
    stamp = datetime(2026, 12, 24, 1, 2, 3,
                     tzinfo=UTC)
    assert _json_safe(stamp) == stamp.isoformat()


def test_json_safe_containers_rebuilt():
    # Bounded payload judgement first: non-string keys and
    # set shapes read placeholders, never repr (ci28).
    assert _json_safe({1: (2, 3), "a": {4}}) == {
        "[non-string key]": [2, 3], "a": "[unsupported]"}
    assert _json_safe([{"k": None}]) == [{"k": None}]


def test_json_safe_dumps_identity_and_repr_fallback():
    assert _json_safe(Decimal("1.5")) == "[unsupported]"
    assert _json_safe(b"bytes") == "[unsupported]"
    sentinel = object()
    assert _json_safe(sentinel) == "[unsupported]"


def test_event_summary_text_branches():
    assert _event_summary_text(
        _Event({"a": 1, "b": "x", "c": None, "d": 4})
    ) == "a=1; b=x; c=None"
    assert _event_summary_text(_Event("hello")) == "hello"
    assert _event_summary_text(_Event(None)) == ""
    assert _event_summary_text(_Event("")) == ""
    assert _event_summary_text(_Event({})) == "{}"
    assert _event_summary_text(_Event(0)) == "0"


def test_space_claim_and_bad_facts_refused():
    with pytest.raises(contract.EventJsonSafeRefusalError):
        contract.judge(
            "node", contract.GLOBAL_SPACE,
            {"phase": "none", "is_none": True,
             "space_id": "other"})
    with pytest.raises(contract.EventJsonSafeRefusalError):
        contract.judge(
            "node", contract.GLOBAL_SPACE,
            {"phase": "scalar", "is_none": False,
             "is_scalar": True, "is_datetime": "yes"})
    with pytest.raises(contract.EventJsonSafeRefusalError):
        contract.judge(
            "summary", contract.GLOBAL_SPACE,
            {"phase": "parts", "is_dict": True,
             "dict_truthy": False})


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.EventJsonSafeContractError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.EventJsonSafeContractError):
        _json_safe({"a": 1})
    with pytest.raises(contract.EventJsonSafeContractError):
        _event_summary_text(_Event("hello"))
