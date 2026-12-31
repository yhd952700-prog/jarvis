"""Welcome check 2026-12-26: greeting + first-run welcome judgement.

登记: docs/WELCOME-CHECK-20261226.md
"""
from __future__ import annotations

import pytest

from src.ai.external_requests import _draft_body
from src.common.welcome_value import (
    contact_name_or_empty,
    greeting_first_name,
    model_item_enabled,
    wizard_base_url_or_none,
    wizard_text_or_none,
)


def test_greeting_name_judgement():
    assert greeting_first_name("  Alice Smith ") == "Alice"
    assert greeting_first_name("Alice\nBcc: evil@example.com") == "Alice"
    assert greeting_first_name("Alice\tSmith") == "Alice"
    for bad in (None, 123, True, ["Alice"], {"name": "Alice"},
                "", "   ", "\nBcc: evil@example.com",
                "x" * 65, "Al\x00ice", "Al\u202eice"):
        assert greeting_first_name(bad) == ""
    assert contact_name_or_empty(" Alice\nSmith ") == "Alice Smith"
    assert contact_name_or_empty("x" * 129) == ""
    assert contact_name_or_empty(["Alice"]) == ""


def test_draft_greeting_no_injection_no_crash():
    profile = {"draft_template": "{greeting} [{name}] {lines}"}
    body = _draft_body(profile, {"name": "Alice\nBcc: evil@example.com"},
                       [{"name": "Widget", "unit_price": "1.00",
                         "unit": "pc", "qty": 1}])
    assert body.startswith("Dear Alice, [Alice Bcc: evil@example.com]")
    assert "\nBcc:" not in body
    # stored ledger contact name may be non-string: honest Hello, no crash
    body = _draft_body({}, {"name": 123}, [])
    assert body.startswith("Hello,")


def test_model_enabled_strict():
    assert model_item_enabled({"enabled": True}) is True
    assert model_item_enabled({"enabled": "true"}) is True
    for bad in ({"enabled": "false"}, {"enabled": "no"},
                {"enabled": 0}, {"enabled": None}, {}, None,
                "enabled", ["enabled"]):
        assert model_item_enabled(bad) is False


def test_wizard_inputs_bounded():
    assert wizard_text_or_none("  llama3  ", 128) == "llama3"
    for bad in ("", "   ", None, 123, True, "a\nb", "x" * 129):
        assert wizard_text_or_none(bad, 128) is None
    assert wizard_base_url_or_none(
        " http://localhost:11434 ") == "http://localhost:11434"
    assert wizard_base_url_or_none(
        "https://api.example.com/v1") == "https://api.example.com/v1"
    for bad in ("", None, "localhost:11434", "ftp://x", "http://",
                "http://exa mple.com", "http://x\n.evil", 123):
        assert wizard_base_url_or_none(bad) is None


def test_wizard_configure_rejects_garbage():
    import scripts.first_run_wizard as wiz

    with pytest.raises(ValueError):
        wiz.configure_ollama("  ")
    with pytest.raises(ValueError):
        wiz.configure_ollama("llama3", base_url="not-a-url")
    with pytest.raises(ValueError):
        wiz.configure_openai_compatible(
            "https://api.example.com", "model", "  ")
    with pytest.raises(ValueError):
        wiz.configure_openai_compatible(
            "https://api.example.com", "mo\ndel", "key")
