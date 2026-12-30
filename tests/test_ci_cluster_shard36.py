"""ci-cluster shard36 guard: garbage principal never merges anonymous.

CI 52734254767 test_session_key_no_injection went red because a NUL
session id now raises (fail-closed) instead of minting a distinct key;
probing the same face showed the worse half: a present-but-garbage
principal (NUL / non-str) silently fell back to the bare anonymous
key, merging that session into the global one.
"""
import pytest


def test_garbage_principal_refused_not_anonymous():
    from src.gateway.chat import _session_key
    for principal in ("alice\x00bob", [], 123, True):
        with pytest.raises(ValueError):
            _session_key(principal, "x")


def test_nul_session_refused_and_legit_keys_distinct():
    from src.gateway.chat import _session_key
    for session_id in ("alice\x00x", "bob\x00x"):
        with pytest.raises(ValueError):
            _session_key("alice", session_id)
    assert _session_key("alice", "x") != _session_key("bob", "x")
    assert _session_key("alice", "x") != _session_key(None, "x")
    # Absent spellings keep the bare-key compat path.
    assert _session_key(None, "x") == _session_key("", "x") == "x"
    assert _session_key("human:alice", "x") == _session_key("alice", "x")
