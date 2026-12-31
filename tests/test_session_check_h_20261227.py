"""Session check h guards (2026-12-27): residual exact/secret/unbounded.

Probe-proven before fix: giant-int epoch/timeout crashed
OverflowError (SessionManager giant ttl likewise), secret-shaped
scan of many-word text was quadratic (1M words ~20s), huge
whitespace-padded ids/labels/names were strip-scanned unbounded,
allowed token entries were unjudged (case/whitespace mismatch,
huge entries), lifecycle raise source could be secret-shaped,
and SessionManager read faces trusted tampered rows (evil-eq
user_id ended another user's sessions, evil Session subclass
property crashed get, future last_activity bypassed idle,
NaN-tampered idle timeout bypassed idle, non-dict registry
crashed create).
"""
import time

import pytest

from src.common.session_value import (
    lifecycle_verdict_or_none, principal_kind_or_unknown,
    secret_names_or_none, secret_shaped_text, session_epoch_or_none,
    session_id_or_none, session_label_or_none, session_text_clean,
    session_timeout_or_none, session_token_set_or_none,
)

SECRET = "sk-" + "a" * 40


def test_giant_int_epoch_and_timeout_refused_not_crash():
    assert session_epoch_or_none(10 ** 400) is None
    assert session_epoch_or_none(-(10 ** 400)) is None
    assert session_timeout_or_none(
        10 ** 400, default=1, low=0, high=10) == 10
    assert session_timeout_or_none(
        -(10 ** 400), default=1, low=0, high=10) == 0
    assert session_timeout_or_none(
        1, default=10 ** 400, low=0, high=10) == 1
    assert session_timeout_or_none(
        None, default=10 ** 400, low=0, high=10) == 10
    assert session_timeout_or_none(
        1, default=1, low=0, high=10 ** 400) is None
    assert session_epoch_or_none(1700000000) == 1700000000.0


def test_secret_shaped_many_words_bounded_and_still_detects():
    start = time.monotonic()
    assert secret_shaped_text("word " * 400_000) is False
    assert time.monotonic() - start < 5
    # Secret after many benign words, and a two-token shape
    # straddling a chunk boundary, still detected.
    assert secret_shaped_text("word " * 5000 + SECRET) is True
    assert secret_shaped_text(
        "word " * 900 + "Bearer " + "b" * 40 + " word" * 900) is True


def test_huge_padded_identity_refused_raw_length_first():
    pad = " " * 100_000
    assert session_id_or_none(pad + "abc") is None
    assert session_id_or_none(" abc ") == "abc"
    assert principal_kind_or_unknown(pad + "human") == "unknown"
    assert session_label_or_none(pad + "hi", 128) is None
    assert secret_names_or_none(pad + "API_KEY") is None
    assert session_text_clean("a" * 100_000, 128) == ""
    assert session_text_clean("hello", 128) == "hello"


def test_allowed_entries_judged_and_normalized():
    assert session_token_set_or_none(
        ["prompt"], allowed={"Prompt"}) == frozenset({"prompt"})
    assert session_token_set_or_none(
        ["prompt"], allowed={" prompt "}) == frozenset({"prompt"})
    assert session_token_set_or_none(
        ["prompt"], allowed={"x" * 100_000}) is None
    assert session_token_set_or_none(
        ["prompt"], allowed={SECRET}) is None
    assert session_token_set_or_none(
        ["prompt"], allowed={"prompt", 123}) is None


def test_lifecycle_raise_source_not_secret_shaped():
    assert lifecycle_verdict_or_none(
        "enabled", {"action": "raise", "source": "secret_" + "a" * 40}
    ) is None
    assert lifecycle_verdict_or_none(
        "enabled", {"action": "raise", "source": "core_refused"}
    ) == {"action": "raise", "source": "core_refused"}


def _manager():
    from src.security.authentication import SessionManager
    return SessionManager()


def test_manager_giant_ttl_clamped_not_crash():
    from src.security.authentication import SessionManager
    sess = SessionManager(session_ttl=10 ** 400).create_session("alice")
    assert sess.expires_at - sess.created_at <= 30 * 86400


def test_manager_tampered_rows_fail_closed():
    from src.security.authentication import Session
    mgr = _manager()
    sess = mgr.create_session("alice")

    class EvilEq(str):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return hash("alice")

    sess.user_id = EvilEq("mallory")
    assert mgr.end_all_user_sessions("bob") == 0
    assert mgr.list_user_sessions("bob") == []
    sess.user_id = "alice"

    class Evil(Session):
        @property
        def expires_at(self):
            raise RuntimeError("boom")

    evil = Evil.__new__(Evil)
    evil.__dict__.update(sess.__dict__)
    mgr._sessions[sess.session_id] = evil
    assert mgr.get_session(sess.session_id) is None
    assert mgr.end_session(sess.session_id) is False
    mgr._sessions[sess.session_id] = sess
    assert mgr.get_session(sess.session_id) is sess


def test_manager_future_activity_and_tampered_idle_fail_closed():
    mgr = _manager()
    sess = mgr.create_session("alice")
    sess.last_activity_at = time.time() + 10 ** 7
    assert mgr.get_session(sess.session_id) is None

    mgr2 = _manager()
    sess2 = mgr2.create_session("alice")
    sess2.last_activity_at = time.time() - 10 ** 6
    mgr2._idle_timeout = float("nan")
    assert mgr2.get_session(sess2.session_id) is None


def test_manager_tampered_registry_fail_closed():
    mgr = _manager()
    sess = mgr.create_session("alice")
    mgr._sessions = []
    assert mgr.get_session(sess.session_id) is None
    assert mgr.end_all_user_sessions("alice") == 0
    assert mgr.list_user_sessions("alice") == []
    assert mgr.cleanup_expired() == 0
    with pytest.raises((ValueError, RuntimeError)):
        mgr.create_session("alice")
