"""Greeting check 2026-12-26: greeting surfaces beyond welcome.

登记: docs/GREETING-CHECK-20261226.md
"""
from __future__ import annotations


def test_greeting_quote_single_line_bounded():
    from src.common.welcome_value import greeting_quote_or_empty

    assert greeting_quote_or_empty("RFQ: 500 pcs", 80) == "RFQ: 500 pcs"
    assert greeting_quote_or_empty(
        "RFQ\nBcc: evil@example.com", 80) == "RFQ Bcc: evil@example.com"
    assert greeting_quote_or_empty("a\t b\r\nc", 80) == "a b c"
    assert greeting_quote_or_empty("x" * 200, 80) == "x" * 80
    for bad in (None, 123, True, ["RFQ"], {"t": "RFQ"}, "", "   ",
                "RFQ\x00red", "RFQ\x1b[31mred", "RFQ\u202ered",
                "RFQ\ud800red"):
        assert greeting_quote_or_empty(bad, 80) == "", repr(bad)
    assert greeting_quote_or_empty("RFQ", 0) == ""
    assert greeting_quote_or_empty("RFQ", -1) == ""
    assert greeting_quote_or_empty("RFQ", True) == ""


def test_inbox_draft_greeting_no_title_injection():
    from src.ai.inbox_triage import _draft, _todo

    draft = _draft("inquiry", "RFQ\nBcc: evil@example.com", 80)
    assert "\nBcc:" not in draft
    assert 'regarding "RFQ Bcc: evil@example.com"' in draft
    # credential-shaped title text never rides the outbound greeting
    draft = _draft("inquiry", "api_key=sk-1234567890abcdef", 80)
    assert "sk-1234567890abcdef" not in draft
    # non-string / control titles read as no reference, honest greeting
    for bad in (123, ["RFQ"], "RFQ\x00red"):
        draft = _draft("inquiry", bad, 80)
        assert draft.startswith("Hello, thank you for your inquiry.")
        assert "regarding" not in draft
    todo = _todo("inquiry", "RFQ\nsecond line", 80)
    assert "\n" not in todo


def test_greeting_name_punctuation_and_surrogate():
    from src.common.welcome_value import (
        contact_name_or_empty, greeting_first_name)

    assert greeting_first_name("Alice, Smith") == "Alice"
    assert greeting_first_name("Alice: Smith") == "Alice"
    assert greeting_first_name('"Alice" Smith') == "Alice"
    assert greeting_first_name("Alice。 Smith") == "Alice"
    for bad in ("Alice\ud800 Smith", ", Smith", ": Smith"):
        assert greeting_first_name(bad) == "", repr(bad)
    assert contact_name_or_empty("Alice\ud800Smith") == ""


def test_cost_greeting_whole_word_only():
    from src.ai.cost_routing import looks_light

    assert looks_light("hi") is True
    assert looks_light("hi there") is True
    assert looks_light("hello!") is True
    assert looks_light("你好") is True
    # greeting substrings inside other words are not greetings:
    # a short hard instruction must not downgrade to light
    assert looks_light("ship it") is False
    assert looks_light("this one") is False
    assert looks_light("thanksx") is False


def test_support_template_quote_single_line_scrubbed(tmp_path):
    from src.ai.support_draft import create_draft

    draft = create_draft(
        space_id="s1", channel="email", customer="Alice",
        message="price?\nBcc: evil@example.com api_key=sk-1234567890abcdef",
        path=tmp_path / "drafts.json")
    assert draft["tier"] == "template"
    assert draft["draft"].startswith("您好，")
    assert "\nBcc:" not in draft["draft"]
    assert "sk-1234567890abcdef" not in draft["draft"]
