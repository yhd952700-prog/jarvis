"""Dual-engine 117A: inbox triage judgement TS sole authority."""
from __future__ import annotations

import pytest


def test_classify_branches_through_ts_core():
    from src.ai.inbox_triage import classify_message

    inquiry = classify_message(
        sender="buyer@acme.com", title="RFQ quotation request",
        text="Please send best price and MOQ. Urgent deadline.",
        channel="email")
    assert inquiry["category"] == "inquiry"
    assert inquiry["priority"] == "high"
    assert inquiry["draft_reply"]
    assert inquiry["todo"]
    spam = classify_message(
        sender="promo@deals.example", title="WINNER free prize",
        text="Click here to claim, unsubscribe", channel="email")
    assert spam["category"] == "spam"
    assert spam["priority"] == "low"
    assert spam["draft_reply"] == ""
    assert spam["todo"] == ""
    other = classify_message(
        sender="friend@example.com", title="Weekend plans",
        text="Shall we meet on Saturday?", channel="email")
    assert other["category"] == "other"
    assert other["priority"] == "normal"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.inbox_triage as contract
    from src.ai.inbox_triage import classify_message

    def _down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(RuntimeError, match="core down"):
        classify_message(sender="a@b.example", title="RFQ",
                         text="best price", channel="email")
