"""Dedup sweep: chat dedup judgement must distinguish requests that
would execute differently (bot card / sensitivity / metadata /
attachments / space), and an explicit idempotency key must not replay
a different request body."""
from src.gateway.chat import ChatRequest, _dedup_token


def _key(**kw):
    space = kw.pop("space_id", None)
    header = kw.pop("header", None)
    req = ChatRequest(message="same words", session_id="s1", **kw)
    try:
        return _dedup_token("alice", req, header, space_id=space)[0]
    except TypeError:
        return _dedup_token("alice", req, header)[0]


def test_fingerprint_distinguishes_execution_fields():
    base = _key()
    assert base
    assert _key() == base  # identical retry still dedupes
    assert _key(bot_card={"name": "Bot A"}) != base
    assert _key(bot_card={"name": "Bot B"}) != _key(bot_card={"name": "Bot A"})
    assert _key(sensitivity="sensitive") != base
    assert _key(metadata={"sensitivity": "sensitive"}) != base
    assert _key(attachments=[{"path": "uploads/a.txt"}]) != base
    assert _key(attachments=[{"path": "uploads/b.txt"}]) != _key(
        attachments=[{"path": "uploads/a.txt"}])
    assert _key(space_id="space-1") != base
    assert _key(space_id="space-2") != _key(space_id="space-1")


def test_explicit_key_does_not_replay_different_body():
    first = _key(client_request_id="req-1")
    assert _key(client_request_id="req-1") == first
    other = ChatRequest(message="different words", session_id="s1",
                        client_request_id="req-1")
    try:
        other_key = _dedup_token("alice", other, None, space_id=None)[0]
    except TypeError:
        other_key = _dedup_token("alice", other, None)[0]
    assert other_key != first
    # header key same rule
    assert _key(header="req-9") == _key(header="req-9")
    assert _key(header="req-9", bot_card={"name": "Bot A"}) != _key(header="req-9")
