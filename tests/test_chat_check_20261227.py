"""Chat check 2026-12-27 (residual b): attachments/search/session rows.

登记: docs/CHAT-CHECK-20261227.md
"""
from __future__ import annotations

import json

import pytest


def _store(tmp_path):
    from src.ai.conversation_store import ConversationStore
    return ConversationStore(str(tmp_path / "chat.db"))


def test_attachment_authority():
    from src.common.chat_value import (
        chat_attachments_or_none, stored_attachments)

    assert chat_attachments_or_none(None) == []
    assert chat_attachments_or_none([]) == []
    good = [{"path": "accounts/owner/a.txt", "name": "a.txt", "size": 3}]
    assert chat_attachments_or_none(good) == good
    # Extra/secret keys never ride; only path/name/size survive.
    assert chat_attachments_or_none(
        [{"path": "x", "api_key": "SECRET", "blob": "A" * 5000}]
    ) == [{"path": "x"}]
    for bad in ("abc", {"path": "x"}, 123, True,
                [{"name": "no-path"}], [{"path": ""}],
                [{"path": ["x"]}], [{"path": "x", "size": -1}],
                [{"path": "x", "size": True}],
                [{"path": "x", "size": float("nan")}],
                [{"path": "x", "name": ["n"]}],
                [{"path": "x" * 2000}],
                [{"path": "x"}] * 11,
                [{"path": object()}],
                ["x"]):
        assert chat_attachments_or_none(bad) is None, repr(bad)[:60]
    # Stored read: clean, bounded, secret keys dropped, never crash.
    raw = json.dumps([{"path": "x", "api_key": "SECRET",
                       "n": {"k": "SECRET2"}}] + [{"path": "y"}] * 100)
    cleaned = stored_attachments(raw)
    assert cleaned and all(set(a) <= {"path", "name", "size"}
                           for a in cleaned)
    assert len(cleaned) <= 10
    assert "SECRET" not in json.dumps(cleaned)
    for bad_raw in (None, "", "not json", '{"path":"x"}', '"abc"',
                    b'[{"path":"x"}]', 123, [{"path": "x"}]):
        assert stored_attachments(bad_raw) == [], repr(bad_raw)[:40]


def test_append_attachments_judged(tmp_path):
    from src.ai.conversation_store import ConversationStoreError
    store = _store(tmp_path)
    store.append("p1", 1, "user", "hello",
                 attachments=[{"path": "x", "api_key": "SECRET"}])
    rows = store.load_turns("p1")
    assert rows[0]["attachments"] == [{"path": "x"}]
    for bad in ("abc", {"path": "x"}, [{"path": object()}],
                [{"path": "x", "size": float("inf")}],
                [{"path": "x"}] * 11):
        with pytest.raises(ConversationStoreError):
            store.append("p1", 2, "user", "x", attachments=bad)
        with pytest.raises(ConversationStoreError):
            store.append_turn("p1", 2, "q", "a", attachments=bad)
        with pytest.raises(ConversationStoreError):
            store.presave_user_turn("p1", "q", attachments=bad)
    assert len(store.load_turns("p1")) == 1
    # Stored bad attachment row reads cleaned, secret never returned.
    store._conn.execute(
        "INSERT INTO conversation_turns (principal_id, turn, role,"
        " content, owner_principal, status, attachments, created_at)"
        " VALUES ('p1', 9, 'user', 'old', '', 'completed', ?, 1)",
        (json.dumps([{"path": "x", "api_key": "SECRET"}]),))
    store._conn.commit()
    assert store.load_turns("p1")[-1]["attachments"] == [{"path": "x"}]


def test_snippet_and_session_dict_clean():
    from src.ai.conversation_store import _chat_session_dict, _snippet

    assert "SECRET" not in _snippet({"api_key": "SECRET"}, "SECRET")
    assert "SECRET" not in _snippet(b"hello\x00SECRET", "hello")
    assert _snippet("hello world", "hello", width="x")
    assert _snippet("hello world", "hello", width=-5)
    assert _snippet("hello world", "hello", width=True)
    assert len(_snippet("x" * 100000, "x", width=10 ** 9)) < 1000

    row = _chat_session_dict(
        ({"api_key": "SECRET"}, ["bot"], "owner", {"t": "SECRET"},
         "false", {"space": "SECRET"}, "notnum", float("inf"),
         {"x": 1}, ["active"], None, "junk", ["label"], "junk",
         {"p": 1}, ["src"]))
    assert "SECRET" not in json.dumps(row)
    assert row["archived"] is False
    assert row["created_at"] == 0.0 and row["updated_at"] == 0.0
    assert row["agent_id"] == "jarvis"
    good = _chat_session_dict(
        ("jarvis-owner-s1", "bot-1", "owner", "标题", 1, "space-1",
         10, 20, "auto", "active", "", 0, "工作中", 15, "", "web"))
    assert good["archived"] is True
    assert good["title"] == "标题" and good["space_id"] == "space-1"
    assert good["bare_session_id"] == "s1"


def test_search_stored_bad_rows(tmp_path, monkeypatch):
    import src.ai.conversation_store as cs
    # Local env may lack regex; tokenisation is search_tokens' own
    # authority, stub only the term splitter for this row-shape guard.
    monkeypatch.setattr(cs, "_query_terms",
                        lambda q: [q] if isinstance(q, str) and q else [])
    monkeypatch.setattr(cs, "_fts_query", lambda q: None)
    store = _store(tmp_path)
    store.append("jarvis-owner-s1", 1, "user", "hello world",
                 owner_principal="owner")
    store._conn.execute(
        "INSERT INTO conversation_turns (principal_id, owner_principal,"
        " turn, role, content, created_at, status, attachments)"
        " VALUES ('jarvis-owner-s1', 'owner', 'garbage', x'00ff',"
        " 'hello badrow', 'junk', 'completed', '[]')")
    store._conn.commit()
    result = store.search("owner", "hello")
    assert result["total"] == 2
    for hit in result["results"]:
        assert isinstance(hit["turn"], int)
        assert isinstance(hit["role"], str)
        assert "SECRET" not in hit["snippet"]
