"""Audit-monetise wiring62: payment-check (validators) entry.

validators (MIT) single exit src.common.payment_id was library-layer
only (patrol105); Hughes cannot click it. Priority useful batch from
the 155 countdown (given 3 / restricted 19 / pending 133): paste an
IBAN or card number, get a validity verdict for trade payments.
The value itself is never echoed back. Empty text, bad mode and
extra options fail closed 400; an invalid number is a verdict
(valid=False), not a fake success.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

VALID_IBAN = "DE89 3704 0044 0532 0130 00"
VALID_CARD = "4242 4242 4242 4242"


def test_payment_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "payment-check" in tools
    tool = tools["payment-check"]
    assert tool["library"] == "validators"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 77
    assert tool["frontend_entry"]["example_text"]


def test_payment_check_runs_blind_and_fails_closed():
    pytest.importorskip("validators")
    from src.common.payment_id import is_valid_card_number, is_valid_iban

    ok = run_tool("payment-check", TextToolRunRequest(text=VALID_IBAN))
    assert ok["result"] == {"kind": "iban", "valid": True}
    assert "DE89" not in str(ok["result"])

    card = run_tool("payment-check", TextToolRunRequest(text=VALID_CARD))
    assert card["result"] == {"kind": "card", "valid": True}
    assert "4242" not in str(card["result"])

    forced = run_tool("payment-check", TextToolRunRequest(
        text=VALID_CARD, options={"mode": "card"}))
    assert forced["result"] == {"kind": "card", "valid": True}

    bad = run_tool("payment-check", TextToolRunRequest(
        text="DE89 3704 0044 0532 0130 01"))
    assert bad["result"] == {"kind": "iban", "valid": False}

    rng = random.Random(62)
    for _ in range(50):
        digits = "".join(rng.choice("0123456789") for _ in range(16))
        got = run_tool("payment-check", TextToolRunRequest(text=digits))
        assert got["result"] == {
            "kind": "card", "valid": is_valid_card_number(digits)}
        iban = "DE" + "".join(
            rng.choice("0123456789") for _ in range(20))
        got = run_tool("payment-check", TextToolRunRequest(text=iban))
        assert got["result"] == {
            "kind": "iban", "valid": is_valid_iban(iban)}

    from fastapi import HTTPException
    for bad_text, bad_options in [
        ("", {}),
        ("   ", {}),
        (VALID_IBAN, {"mode": "swift"}),
        (VALID_IBAN, {"mode": 1}),
        (VALID_IBAN, {"extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("payment-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
