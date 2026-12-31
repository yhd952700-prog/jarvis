"""Real-job wiring146: email-check entry via email-validator single exit.

email-validator (Unlicense) was a direct dependency used only inside
input_sanitizer with no daily entry. Paste a buyer email, get syntax
verdict + normalised form + local/domain; no DNS/deliverability check,
never sends mail. Empty/malformed/extra-options fails closed 400;
missing library is honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_email_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "email-check" in tools
    tool = tools["email-check"]
    assert tool["library"] == "email-validator"
    assert tool["licence"] == "Unlicense"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 92
    assert tool["frontend_entry"]["example_text"]


def test_email_check_runs_blind_and_fails_closed():
    pytest.importorskip("email_validator")
    from email_validator import validate_email

    from src.common.email_check import check_email

    ok = run_tool("email-check", TextToolRunRequest(
        text="Info@LiuHaoGlobal.com", options={}))
    assert ok["result"]["valid"] is True
    assert ok["result"]["normalized"] == "info@liuhaoglobal.com"
    assert ok["result"]["local_part"] == "info"
    assert ok["result"]["domain"] == "liuhaoglobal.com"

    rng = random.Random(146)
    locals_ = ["sales", "a.b", "buyer+tag", "x_y-z", "INFO", "o'hara"]
    domains = ["example.com", "sub.example.co.uk", "liuhaoglobal.com",
               "EXAMPLE.org", "mail.example.net"]
    bad = ["not-an-email", "a@@b.com", "@example.com", "a@",
           "a b@example.com", "a@example", "..a@example.com", ""]
    for _ in range(50):
        text = rng.choice(locals_) + "@" + rng.choice(domains)
        got = run_tool("email-check", TextToolRunRequest(
            text=text, options={}))["result"]
        want = validate_email(text, check_deliverability=False)
        assert got == check_email(text)
        assert got["normalized"] == want.normalized
        assert got["domain"] == want.domain
    for text in bad:
        if not text:
            continue
        with pytest.raises(HTTPException) as exc:
            run_tool("email-check", TextToolRunRequest(
                text=text, options={}))
        assert exc.value.status_code == 400
    for bad_text, bad_options in [("", {}), ("   ", {}),
                                  ("a@example.com", {"x": 1})]:
        with pytest.raises(HTTPException) as exc:
            run_tool("email-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
