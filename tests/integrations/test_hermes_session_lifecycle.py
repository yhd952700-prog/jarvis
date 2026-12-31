"""Hermes session lifecycle core fusion (batch3 shard D, 2026-12-19).

Precheck: jarvis-2.0-programme/PRECHECK-corefusion3-session-20261219.md.
Written before implementation: must fail on 351a257e baseline.
Upstream: hermes-agent f475d8c agent/runtime_session_lifecycle.py +
runtime_session_store.py + session_persistence.py (MIT) -- lifecycle
model ported; worker-RPC facade not ported (no worker/owner split).
"""
from __future__ import annotations

import sqlite3

import pytest


@pytest.fixture()
def store(tmp_path):
    from src.ai.conversation_store import ConversationStore

    return ConversationStore(str(tmp_path / "conversation_store.db"))


def test_flag_default_on_explicit_off(monkeypatch):
    from src.integrations.hermes.session_lifecycle import (
        session_lifecycle_enabled,
    )

    monkeypatch.delenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raising=False)
    assert session_lifecycle_enabled() is True
    monkeypatch.setenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", "0")
    assert session_lifecycle_enabled() is False


def test_create_session_lifecycle_defaults_and_idempotent(store):
    row = store.create_session(
        "s1", "gateway", owner_principal="alice", space_id="space-a",
        display_name="First",
    )
    assert row["lifecycle_status"] == "active"
    assert row["space_id"] == "space-a"
    assert row["title"] == "First"
    assert row["title_source"] == "user"
    assert row["source"] == "gateway"
    again = store.create_session(
        "s1", "gateway", owner_principal="alice", space_id="space-a")
    assert again["created_at"] == row["created_at"]
    assert again["title"] == "First"


def test_title_source_auto_never_overwrites_user(store):
    store.create_session("s1", "gateway", owner_principal="alice")
    store.set_auto_title("jarvis-alice-s1", "Derived name", source="derived")
    assert store.get_session_title("jarvis-alice-s1") == "Derived name"
    assert store.get_session_title_source("jarvis-alice-s1") == "derived"
    store.set_session_title("jarvis-alice-s1", "My name")
    assert store.get_session_title_source("jarvis-alice-s1") == "user"
    # Hermes invariant: auto title must not clobber a user title.
    result = store.set_auto_title("jarvis-alice-s1", "LLM name", source="llm")
    assert result == "My name"
    assert store.get_session_title("jarvis-alice-s1") == "My name"
    with pytest.raises(ValueError):
        store.set_auto_title("jarvis-alice-s1", "X", source="user")
    with pytest.raises(ValueError):
        store.set_session_title_source("jarvis-alice-s1", "bogus")


def test_title_single_authority_no_dual_write(store, tmp_path):
    store.create_session("s1", "gateway", owner_principal="alice")
    store.set_session_title("jarvis-alice-s1", "Only here")
    conn = sqlite3.connect(str(tmp_path / "conversation_store.db"))
    try:
        rows = conn.execute(
            "SELECT COUNT(*) FROM conversation_session_titles").fetchone()[0]
    finally:
        conn.close()
    assert rows == 0  # legacy table is import-only, never written again


def test_activity_touch_clear_and_bounds(store):
    store.create_session("s1", "gateway", owner_principal="alice")
    store.touch_session_activity(
        "jarvis-alice-s1", description="x" * 500, provenance="chat")
    row = store.get_chat_session("jarvis-alice-s1")
    assert len(row["activity_label"]) <= 120
    assert row["activity_at"] > 0
    store.clear_session_activity_labels("jarvis-alice-s1")
    assert store.get_chat_session("jarvis-alice-s1")["activity_label"] == ""


def test_end_session_terminal_and_idempotent(store):
    store.create_session("s1", "gateway", owner_principal="alice")
    ended = store.end_session("jarvis-alice-s1", "user_closed")
    assert ended["lifecycle_status"] == "ended"
    assert ended["end_reason"] == "user_closed"
    assert ended["ended_at"] > 0
    again = store.end_session("jarvis-alice-s1", "other")
    assert again["ended_at"] == ended["ended_at"]
    assert again["end_reason"] == "user_closed"
    with pytest.raises(Exception):
        store.touch_session_activity("jarvis-alice-s1", description="late")
    statuses = store.session_lifecycle_statuses(
        ["jarvis-alice-s1", "jarvis-alice-missing"])
    assert statuses["jarvis-alice-s1"] == "ended"
    assert "jarvis-alice-missing" not in statuses


def test_cross_space_lifecycle_ops_rejected(store):
    from src.ai.conversation_store import ChatSessionSpaceMismatch

    store.create_session("s1", "gateway", owner_principal="alice",
                         space_id="space-a")
    with pytest.raises(ChatSessionSpaceMismatch):
        store.create_session("s1", "gateway", owner_principal="alice",
                             space_id="space-b")
    with pytest.raises(ChatSessionSpaceMismatch):
        store.touch_session_activity("jarvis-alice-s1", description="x",
                                     space_id="space-b")
    with pytest.raises(ChatSessionSpaceMismatch):
        store.end_session("jarvis-alice-s1", "x", space_id="space-b")
    # Same Space still works; other Space listing does not see it.
    store.touch_session_activity("jarvis-alice-s1", description="ok",
                                 space_id="space-a")
    assert store.list_chat_sessions(space_id="space-b") == []
    assert len(store.list_chat_sessions(space_id="space-a")) == 1


def test_next_title_in_lineage(store):
    store.create_session("s1", "gateway", owner_principal="alice",
                         display_name="Report")
    assert store.get_next_title_in_lineage("Report") == "Report (2)"
    store.create_session("s2", "gateway", owner_principal="alice",
                         display_name="Report (2)")
    assert store.get_next_title_in_lineage("Report") == "Report (3)"
    assert store.get_next_title_in_lineage("Fresh") == "Fresh"


def test_legacy_db_backfill_titles_and_columns(tmp_path):
    db = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(db)
    conn.executescript(
        """
        CREATE TABLE conversation_turns (
            seq INTEGER PRIMARY KEY AUTOINCREMENT, principal_id TEXT NOT NULL,
            turn INTEGER NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL,
            created_at REAL NOT NULL DEFAULT 0,
            client_request_id TEXT NOT NULL DEFAULT '');
        CREATE TABLE conversation_session_titles (
            principal_id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL DEFAULT 0);
        INSERT INTO conversation_turns (principal_id, turn, role, content, created_at)
            VALUES ('jarvis-alice-old', 1, 'user', 'hi', 100);
        INSERT INTO conversation_session_titles VALUES ('jarvis-alice-old', 'Old title', 100);
        """
    )
    conn.commit()
    conn.close()
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(db)
    assert store.get_session_title("jarvis-alice-old") == "Old title"
    assert store.get_session_title_source("jarvis-alice-old") == "user"
    row = store.get_chat_session("jarvis-alice-old")
    assert row["lifecycle_status"] == "active"


def test_safe_session_filename_component():
    from src.integrations.hermes.session_lifecycle import (
        safe_session_filename_component,
    )

    assert safe_session_filename_component("abc-123_X") == "abc-123_X"
    a = safe_session_filename_component("../../etc/passwd")
    b = safe_session_filename_component("../../etc/passwdd")
    assert "/" not in a and ".." not in a and a != b


def test_gateway_register_binds_space_and_ended_send_refused(store, monkeypatch):
    from fastapi import HTTPException

    from src.gateway import chat as chat_module

    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    monkeypatch.delenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raising=False)
    chat_module._register_chat_session("s1", "alice", space_id="space-a")
    row = store.get_chat_session("jarvis-alice-s1")
    assert row["space_id"] == "space-a"
    assert row["source"] == "gateway"
    assert row["activity_at"] > 0
    # Cross-Space registration is a neutral 404, not a silent rebind.
    with pytest.raises(HTTPException) as exc:
        chat_module._register_chat_session("s1", "alice", space_id="space-b")
    assert exc.value.status_code == 404
    assert store.get_chat_session("jarvis-alice-s1")["space_id"] == "space-a"
    # Ended session: send path refuses before generation/billing.
    store.end_session("jarvis-alice-s1", "user_closed", space_id="space-a")
    with pytest.raises(HTTPException) as exc2:
        chat_module._assert_session_active("alice", "s1")
    assert exc2.value.status_code == 409
    # Flag off rolls back the refusal (lifecycle wiring only).
    monkeypatch.setenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", "0")
    chat_module._assert_session_active("alice", "s1")
