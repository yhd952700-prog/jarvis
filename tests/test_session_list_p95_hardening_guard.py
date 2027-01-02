"""Session-list first-screen p95 margin hardening guard.

database-e86ada291c35: session list p95 sat at 1310/1371ms
against the 2000ms gate (1000 sessions / 500k rows). Root
cause was per-request re-judgement, not SQL: list_session_ids
judged all 1000 persisted-key rests through
chat_session_id_or_none (~49ms of its ~55ms locally), the
page keys were judged again by chat_principal_or_none in
has_rows resolve + titles bulk (~0.25ms each), and
chat_sessions resolved the same page twice (titles, then
lifecycle). The hardening memoises only pure verdicts
(exact str input, short bound, bounded cache) and reuses
one resolve -- this guard pins verdict equivalence so the
caches cannot drift from the authorities.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SAMPLES = [
    "owner-session-0000",
    "jarvis-owner-session-0000",
    "human:owner-session-0000",
    "agent:owner-session-0000",
    "",
    "  ",
    "session 1",
    "jarvis-['s1']",
    "role:admin",
    "human:",
    "x" * 300,
    "x" * 600,
    "a" * 256,
    "a" * 257,
]


def test_session_id_memo_equivalence():
    from src.common.session_value import (
        _chat_session_id_cached,
        _chat_session_id_or_none_uncached,
        chat_session_id_or_none,
    )
    for sample in SAMPLES:
        expected = _chat_session_id_or_none_uncached(sample)
        for _ in range(3):
            assert chat_session_id_or_none(sample) == expected
    # Shadow key claimed, other namespaces still refused.
    assert chat_session_id_or_none(
        "human:owner-session-0000") == "human:owner-session-0000"
    assert chat_session_id_or_none("agent:owner-session-0000") is None
    # Garbage and evil subclasses judge direct, never cached
    # into a verdict a plain string would not get.
    assert chat_session_id_or_none(None) is None
    assert chat_session_id_or_none(["s1"]) is None

    class Evil(str):
        def strip(self):  # noqa: D102 - hook must not ride cache
            raise RuntimeError("evil")

    assert chat_session_id_or_none(Evil("owner-session-0000")) is None
    assert chat_session_id_or_none("owner-session-0000") == \
        "owner-session-0000"
    # Bounded cache: attacker-distinct ids cannot grow it.
    info = _chat_session_id_cached.cache_info()
    assert info.maxsize == 8192
    assert info.currsize <= info.maxsize


def test_principal_memo_equivalence():
    from src.common.chat_value import (
        _chat_principal_cached,
        _chat_principal_or_none_uncached,
        chat_principal_or_none,
    )
    for sample in SAMPLES:
        expected = _chat_principal_or_none_uncached(sample)
        for _ in range(3):
            assert chat_principal_or_none(sample) == expected
    # human: folds, reserved/agent namespaces still refused.
    assert chat_principal_or_none(
        "human:owner-session-0000") == "owner-session-0000"
    assert chat_principal_or_none("agent:owner-session-0000") is None
    assert chat_principal_or_none("role:admin") is None
    assert chat_principal_or_none(None) is None
    assert chat_principal_or_none(123) is None
    info = _chat_principal_cached.cache_info()
    assert info.maxsize == 8192
    assert info.currsize <= info.maxsize


def test_list_resolve_once_pinned():
    chat = (ROOT / "src" / "gateway" / "chat.py").read_text(
        encoding="utf-8")
    # One resolve per page, shared by titles + lifecycle; the
    # second has_rows walk must not come back.
    assert chat.count("list(_title_keys.values())") == 2
    assert "database-e86ada291c35" in chat
    session_value = (
        ROOT / "src" / "common" / "session_value.py").read_text(
            encoding="utf-8")
    chat_value = (
        ROOT / "src" / "common" / "chat_value.py").read_text(
            encoding="utf-8")
    assert "_chat_session_id_cached" in session_value
    assert "_chat_principal_cached" in chat_value
