"""triage-check 20261227 guards: classify input/verdict, envelope,
gateway receipt/calendar/body shapes fail closed. Temp only."""
from __future__ import annotations

import pytest

SECRET = "SECRET-VALUE"


def _verdict(**over):
    base = {"category": "other", "priority": "normal",
            "reason_kind": "other", "reason_needle_indices": [],
            "instruction_reason": False,
            "needs_owner_attention": False,
            "point_sentence_count": 1, "point_fallback_title": False,
            "point_max_len": 160, "draft_variant": "other",
            "todo_variant": "other", "subject_max": 80}
    base.update(over)
    return base


def test_container_input_never_repr(monkeypatch):
    import src.dual_engine.inbox_triage as contract
    from src.ai.inbox_triage import classify_message

    monkeypatch.setattr(contract, "judge",
                        lambda *a, **k: _verdict(point_sentence_count=0,
                                                 point_fallback_title=False))
    result = classify_message(sender={"api_key": SECRET},
                              title={"x": SECRET}, text=[SECRET],
                              channel={"c": SECRET})
    assert SECRET not in str(result)


def test_tampered_verdict_rejected(monkeypatch):
    import src.dual_engine.inbox_triage as contract
    from src.ai.inbox_triage import classify_message

    bad = _verdict(category="spam", priority="low",
                   reason_kind="hits", reason_needle_indices=[-1],
                   instruction_reason="false",
                   needs_owner_attention="false",
                   point_sentence_count=999, point_max_len=99999,
                   draft_variant="inquiry", todo_variant="inquiry",
                   subject_max=99999, api_key=SECRET)
    monkeypatch.setattr(contract, "judge", lambda *a, **k: dict(bad))
    with pytest.raises(ValueError) as exc:
        classify_message(sender="a@b.c", title="hi",
                         text="one. two.", channel="email")
    assert SECRET not in str(exc.value)


def test_envelope_garbage_fail_closed():
    from src.dual_engine import inbox_triage as contract

    assert contract.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert contract.envelope_space_id("x" * 5000) == "global_legacy"
    with pytest.raises(contract.InboxTriageContractError):
        contract.build_request([], "global_legacy", {})
    with pytest.raises(contract.InboxTriageContractError):
        contract.build_request("classify", "global_legacy", "bare")
    req = contract.build_request("classify", "global_legacy",
                                 {"api_key": SECRET, "ok": 1})
    assert SECRET not in str(req)
    with pytest.raises(contract.InboxTriageContractError) as exc:
        contract.unwrap_response([])
    assert SECRET not in str(exc.value)
    with pytest.raises(contract.InboxTriageContractError) as exc:
        contract.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET}, "message": {"x": SECRET}}})
    assert SECRET not in str(exc.value)


def test_sidecar_garbage_outcome_and_echo():
    from src.dual_engine import inbox_triage as contract

    class BadOutcome:
        def call(self, *a, **k):
            return {"nope": SECRET}

    transport = contract.sidecar_transport(BadOutcome())
    with pytest.raises(contract.SidecarUnavailableError) as exc:
        transport({"space_id": "global_legacy", "method": "classify",
                   "params": {}})
    assert SECRET not in str(exc.value)

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError(f"boom {SECRET}")

    transport = contract.sidecar_transport(Boom())
    with pytest.raises(contract.SidecarUnavailableError) as exc:
        transport({"space_id": "global_legacy", "method": "classify",
                   "params": {}})
    assert SECRET not in str(exc.value)


def test_transport_echo_neutral():
    from src.dual_engine import inbox_triage as contract

    def boom(request):
        raise RuntimeError(f"boom {SECRET}")

    client = contract.InboxTriageClient(boom)
    with pytest.raises(contract.SidecarUnavailableError) as exc:
        client.call("classify", "global_legacy", {})
    assert SECRET not in str(exc.value)


def test_gateway_receipt_and_calendar_judged():
    from src.common.triage_value import (clean_calendar_event,
                                         judged_receipt)

    assert judged_receipt({"api_key": SECRET, "id": "m1"}) is None
    assert judged_receipt({"id": "m1"}) == {"id": "m1"}
    assert clean_calendar_event({"garbage": 1}) is None
    from datetime import datetime, timezone
    from types import SimpleNamespace
    event = SimpleNamespace(
        id={"api_key": SECRET}, title="x" * 5000,
        start=datetime(2026, 1, 1, tzinfo=timezone.utc),
        end=datetime(2026, 1, 1, 1, tzinfo=timezone.utc))
    assert clean_calendar_event(event) is None
    event.id = "e1"
    cleaned = clean_calendar_event(event)
    assert cleaned is not None and len(cleaned["title"]) <= 998
