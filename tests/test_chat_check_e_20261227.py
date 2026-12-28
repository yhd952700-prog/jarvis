"""Chat check e guards: shadow identity / future epoch / evil keys."""
import time

from src.common.chat_value import (
    chat_attachments_or_none,
    chat_client_request_id_or_none,
    chat_content_or_none,
    chat_label_or_none,
    chat_limit_or_none,
    chat_nav_verdict_or_none,
    chat_principal_or_none,
    shared_participants_or_empty,
    shared_thread_id_or_none,
    stored_content,
    stored_epoch,
    stored_shared_message,
)

_SECRET = "sk-" + "A" * 40


class _Evil(str):
    __hash__ = str.__hash__
    armed = False

    def __eq__(self, other):
        if _Evil.armed:
            raise RuntimeError("evil eq")
        return str.__eq__(self, other)


def test_identity_canonical_reserved_split_secret():
    assert chat_principal_or_none("alice\u00a0smith") is None
    assert chat_principal_or_none(" alice ") == "alice"
    assert chat_principal_or_none("cafe\u0301") == "caf\u00e9"
    assert chat_principal_or_none("role :admin") is None
    assert chat_principal_or_none("principal:alice") is None
    assert chat_principal_or_none("global_legacy") is None
    assert chat_principal_or_none("__unassigned__") is None
    assert chat_principal_or_none("alice\ufffe") is None
    assert chat_principal_or_none("\u0301\u0301") is None
    assert chat_principal_or_none("!!!") is None
    assert chat_principal_or_none("sk- " + "A" * 40) is None
    assert chat_client_request_id_or_none("req\u00a01") == "req 1"
    assert chat_client_request_id_or_none("x" * 129) is None
    assert shared_thread_id_or_none("t\u00a01") is None
    assert shared_thread_id_or_none(" shared-abc ") == "shared-abc"
    assert shared_thread_id_or_none("__unassigned__") is None
    assert chat_label_or_none("sk- " + "A" * 40, 200) is None
    assert chat_label_or_none("a\u00a0b", 200) == "a b"
    assert chat_label_or_none("title\ufffe", 200) is None


def test_epoch_future_huge_and_limit_bound():
    assert stored_epoch(time.time() + 86400) == 0.0
    assert stored_epoch(10 ** 400) == 0.0
    assert stored_epoch(-0.0) == 0.0
    assert str(stored_epoch(-0.0)) == "0.0"
    assert chat_limit_or_none(10 ** 18) == 100_000


def test_participants_recursion_and_evil_keys():
    assert shared_participants_or_empty("[" * 30000 + "]" * 30000) == []
    evil_att = {_Evil("path"): "evil.txt", "path": "a.txt"}
    verdict = {_Evil("matched"): True, "matched": False,
               "page_id": None, "page_index": -1}
    _Evil.armed = True
    try:
        assert chat_attachments_or_none([evil_att]) is None
    finally:
        _Evil.armed = False
    _Evil.armed = True
    try:
        result = chat_nav_verdict_or_none(
            verdict,
            {"has_text": False, "open_hint": False,
             "page_hits": [False]}, ["home"])
    finally:
        _Evil.armed = False
    assert result is None


def test_attachment_ads_reserved_and_content_noncharacter():
    assert chat_attachments_or_none([{"path": "a.txt:stream"}]) is None
    assert chat_attachments_or_none([{"path": "CON.txt"}]) is None
    assert chat_attachments_or_none([{"path": "dir/CON"}]) is None
    assert chat_attachments_or_none([{"path": "ok.txt"}]) == [{"path": "ok.txt"}]
    assert chat_content_or_none("hi\ufffe") is None
    assert stored_content("hi\ufffe\ufdd0") == "hi"


def test_shared_message_bot_and_arity():
    row = stored_shared_message((1, "role:admin", "bot", "message", "hi", 0))
    assert row["bot_name"] == ""
    row = stored_shared_message(
        (1, "alice\u00a0smith", "bot", "message", "hi", 0))
    assert row["bot_name"] == "alice smith"
    assert stored_shared_message((1, 2))["content"] == ""
    assert stored_shared_message("garbage")["seq"] == 0


def test_store_principal_canonical_roundtrip(tmp_path):
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(str(tmp_path / "chat.db"))
    store.append(" p1 ", 1, "user", "hello")
    assert store.load("p1") == [
        {"role": "user", "content": "hello"}]
    assert store.message_count(" p1\u00a0") == 1
    # Idempotency key shadow spelling dedups presave.
    first = store.presave_user_turn(
        "p1", "again", client_request_id="req\u00a01")
    second = store.presave_user_turn(
        " p1 ", "again", client_request_id="req 1")
    assert first == second
    assert store.find_presaved_turn("p1", "req 1") == first
