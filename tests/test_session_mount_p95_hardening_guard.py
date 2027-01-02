"""Mount concurrency p95 margin hardening guard.

database-7cc438cf229b: 20-concurrent history mount p95 sat at
1387/1883ms against the 2000ms gate with a 2669ms fluctuation
(session-scale run 53244288898). Root cause was per-read
repeated deterministic judgement, not SQL: three TS-core IPC
calls per read (message-pages + lifecycle enabled flag +
activity label clean), the 201-row skeleton params judged
twice with per-key helper imports, and per-row stored_*
cleaning with no memo. The hardening memoises only pure
verdicts (exact input, client identity for IPC verdicts,
per-call caches for params) -- this guard pins verdict
equivalence so the caches cannot drift from the authorities.
"""
from __future__ import annotations

import pytest


def test_ascii_unsafe_fast_path_matches_authority():
    from src.common.audit_value import _unsafe
    from src.common.failure_value import (
        _BODY_UNSAFE_ASCII, _KEY_UNSAFE_ASCII)
    for code in range(128):
        char = chr(code)
        assert bool(_KEY_UNSAFE_ASCII.search(char)) is _unsafe(char)
        body = _unsafe(char, body=True) and char not in "\x0b\x0c"
        assert bool(_BODY_UNSAFE_ASCII.search(char)) is body


def test_params_judgement_repeated_skeleton_verdicts():
    from src.common.failure_value import failure_params_or_none
    rows = [{"seq": i, "id": None, "role": "user",
             "created_at": 1700000000.0} for i in range(201)]
    params = {"rows": rows, "thread_id": "session-0001",
              "page_size": 200, "before": None,
              "around_seq": None, "bot_id": None}
    judged = failure_params_or_none(params)
    assert judged == params
    assert failure_params_or_none(params) == params
    # Secret-named keys still drop on every occurrence, the
    # bool/str value-class split for *_token keys is preserved,
    # and strict mode still poisons on a repeated drop.
    dirty = {"rows": [{"api_key": "x", "seq": 1},
                      {"api_key": "y", "seq": 2}],
             "count_token": 3, "name_token": "secret-material",
             "flag_token": True}
    cleaned = failure_params_or_none(dirty)
    assert cleaned == {"rows": [{"seq": 1}, {"seq": 2}],
                       "count_token": 3, "flag_token": True}
    assert failure_params_or_none(dirty, strict=True) is None
    # Unsafe / split-secret strings still drop, repeated or not.
    evil = {"a": "sk- abcdefghijklmnop", "b": "sk- abcdefghijklmnop",
            "c": "clean text", "d": "clean text"}
    assert failure_params_or_none(evil) == {
        "c": "clean text", "d": "clean text"}


def test_stored_cleaning_memo_equivalence():
    from src.common.chat_value import (
        stored_attachments, stored_content, stored_role,
        stored_status)
    for _ in range(3):
        assert stored_role("user") == "user"
        assert stored_role("assistant") == "assistant"
        assert stored_role("system") == "system"  # label face; model-face filtering is load()
        assert stored_role(None) == ""
        assert stored_status("completed") == "completed"
        assert stored_status("bogus") == "completed"
        assert stored_attachments("[]") == []
        assert stored_attachments("") == []
        assert stored_attachments("not json") == []
    text = "季度复盘要点\n第二行\t制表\x00控制\u202e双向\ud800孤代理"
    assert stored_content(text) == "季度复盘要点\n第二行\t制表控制双向孤代理"
    assert stored_content(text) == stored_content(text)
    assert stored_content(None) == ""
    assert stored_content("a\r\nb\rc") == "a\nb\nc"


def test_lifecycle_verdict_memo_still_fails_closed(monkeypatch):
    from src.dual_engine import session_lifecycle_judgement as contract
    from src.integrations.hermes.session_lifecycle import (
        clean_activity_label, session_lifecycle_enabled)
    monkeypatch.delenv(
        "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", raising=False)
    assert session_lifecycle_enabled() is True
    assert session_lifecycle_enabled() is True
    assert clean_activity_label("chat") == "chat"
    assert clean_activity_label("chat") == "chat"
    monkeypatch.setenv(
        "JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED", "off")
    assert session_lifecycle_enabled() is False

    def _boom():
        raise RuntimeError("core down")

    # A warmed cache must not serve verdicts once the client
    # cannot be resolved: fail-closed is preserved.
    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError, match="core down"):
        session_lifecycle_enabled()
    with pytest.raises(RuntimeError, match="core down"):
        clean_activity_label("chat")


def test_read_history_helpers_skip_duplicate_resolution():
    from src.gateway.chat import _register_chat_session, session_title

    class StubStore:
        db_path = "/tmp/stub.db"

        def has_rows(self, principal_id):
            raise AssertionError("duplicate resolve round-trip")

        def get_session_title(self, principal_id):
            assert principal_id == "jarvis-owner-s1"
            return "人工标题"

        def register_chat_session(self, *args, **kwargs):
            raise AssertionError("memo should skip re-register")

    stub = StubStore()
    assert session_title(
        "s1", "owner", history_principal="jarvis-owner-s1",
        store=stub) == "人工标题"
    # First register touches lifecycle best-effort; a stub with
    # no touch method and a memoised second call must not
    # re-resolve or re-register.
    _register_chat_session(
        "s1", "owner", history_principal="jarvis-owner-s1",
        store=stub)


def test_activity_touch_throttled_per_session():
    from src.gateway.chat import _register_chat_session

    class StubStore:
        db_path = "/tmp/stub-touch.db"

        def __init__(self):
            self.registers = 0
            self.touches = 0

        def register_chat_session(self, *args, **kwargs):
            self.registers += 1
            return {}

        def touch_session_activity(self, *args, **kwargs):
            self.touches += 1
            return {}

    stub = StubStore()
    for _ in range(5):
        _register_chat_session(
            "s-touch", "owner",
            history_principal="jarvis-owner-s-touch", store=stub)
    # Register memo + 60s activity resolution: one register and
    # one FULL-commit touch per window, not one per read.
    assert stub.registers == 1
    assert stub.touches == 1


def test_judged_transport_skips_second_params_walk():
    from src.dual_engine import message_pages
    from src.dual_engine.contract import sidecar_transport

    class Sidecar:
        def __init__(self):
            self.calls = []

        def call(self, method, params, space_id=None):
            self.calls.append((method, params, space_id))
            return {"outcome": {"messages": []}}

    side = Sidecar()
    spec = message_pages._SPEC
    request = message_pages.build_request(
        "load_message_page", "global_legacy",
        {"rows": [{"seq": 1, "id": None, "role": "user",
                   "created_at": 1.0}],
         "thread_id": "s1", "page_size": 50, "before": None,
         "around_seq": None, "bot_id": None})
    out = sidecar_transport(spec, side, _judged=True)(request)
    assert out == {"ok": True, "result": {"messages": []}}
    assert side.calls[0][1]["payload"] == request["params"]
    # Unjudged garbage envelope still fails closed with zero
    # sidecar touch, and a judged flag cannot smuggle a
    # non-dict params or unknown method past the envelope.
    for bad in ({"method": "load_message_page",
                 "space_id": "global_legacy", "params": "nope"},
                {"method": "bogus", "space_id": "global_legacy",
                 "params": {}}):
        with pytest.raises(Exception):
            sidecar_transport(spec, side, _judged=True)(bad)
    assert len(side.calls) == 1
    assert message_pages._supervisor_transport \
        ._jarvis_judged_transport is True
