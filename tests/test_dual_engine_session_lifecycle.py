"""Session lifecycle judgement sole authority is TS core (187A)."""
from __future__ import annotations

import pytest

from src.dual_engine import session_lifecycle_judgement as contract
from src.integrations.hermes.session_lifecycle import (
    auto_title_allowed,
    clean_activity_label,
    clean_end_reason,
    next_title_in_lineage,
    safe_session_filename_component,
    session_lifecycle_enabled,
    validate_auto_title_source,
    validate_title_source,
)


def test_enabled_flag(monkeypatch):
    monkeypatch.delenv(
        "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raising=False)
    assert session_lifecycle_enabled() is True
    for raw in ("0", " false ", "NO", "off"):
        monkeypatch.setenv(
            "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raw)
        assert session_lifecycle_enabled() is False
    monkeypatch.setenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", "yes")
    assert session_lifecycle_enabled() is True


def test_title_sources():
    assert validate_title_source("user") == "user"
    assert validate_auto_title_source("llm") == "llm"
    with pytest.raises(ValueError, match="invalid title source"):
        validate_title_source("bogus")
    with pytest.raises(ValueError, match="invalid automatic title source"):
        validate_auto_title_source("user")


def test_auto_title_allowed():
    assert auto_title_allowed("Mine", "user") is False
    assert auto_title_allowed("  ", "user") is True
    assert auto_title_allowed("Mine", "llm") is True
    assert auto_title_allowed(None, None) is True


def test_next_title():
    assert next_title_in_lineage("Base", []) == "Base"
    assert next_title_in_lineage(
        "Base", ["Base", "Base (2)", "Base (4)"]) == "Base (3)"
    with pytest.raises(ValueError, match="must not be empty"):
        next_title_in_lineage("  ", ["Base"])


def test_clean_label_and_reason():
    assert clean_activity_label("  a \n\t b  ") == "a b"
    assert clean_activity_label(None) == ""
    assert len(clean_activity_label("x" * 200)) == 120
    assert clean_end_reason("  ") == "ended"
    assert clean_end_reason(" done  now ") == "done now"


def test_safe_component():
    assert safe_session_filename_component("abc-1_2") == "abc-1_2"
    changed = safe_session_filename_component("a/b")
    assert changed.startswith("a_b_")
    assert len(changed) == 3 + 1 + 12
    assert safe_session_filename_component("").startswith("session_")


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        session_lifecycle_enabled()
    with pytest.raises(RuntimeError, match="core down"):
        validate_title_source("user")
    with pytest.raises(RuntimeError, match="core down"):
        clean_activity_label("x")
    with pytest.raises(RuntimeError, match="core down"):
        next_title_in_lineage("Base", [])
