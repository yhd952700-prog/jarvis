"""Thread check c 2026-12-27: shadow/consistency residual.

Probes (temp dirs only) proved: combining-mark split secret and
pure-mark/punctuation titles rode labels; fullwidth reserved
spellings posed as bot/owner; NBSP/multi-space principal could
not see its own canonical-owner thread (list/get both miss);
stored kind/role shadow spellings read as message/empty and a
ghost non-participant bot message rode; future created_at rows
(up to 2100) crowded the list LIMIT ahead of real rows though
the view reads them 0; updated_at before created_at presented
inconsistent; handoff from a ghost active_bot fabricated an
event from an empty bot.
"""
import os
import time

import pytest

from src.ai.conversation_store import ConversationStore
from src.common.chat_value import (
    chat_label_or_none, shared_bot_name_or_none,
    shared_owner_or_none, stored_shared_message)

SECRET = "sk-" + "A" * 32


@pytest.fixture()
def store(tmp_path):
    return ConversationStore(os.path.join(str(tmp_path), "c.db"))


def test_label_combining_secret_and_no_substance():
    assert chat_label_or_none("x sk-\u0301" + "A" * 32, 200) is None
    assert chat_label_or_none("\u0301\u0302", 200) is None
    assert chat_label_or_none("!!!", 200) is None
    assert chat_label_or_none("café 话题", 200) == "café 话题"
    assert chat_label_or_none("★ plan", 200) == "★ plan"
    assert chat_label_or_none("", 200) == ""


def test_fullwidth_reserved_bot_owner():
    for name in ("ｒｏｌｅ：admin", "ｐｒｉｎｃｉｐａｌ：alice",
                 "＿＿unassigned＿＿", "ｇｌｏｂａｌ＿ｌｅｇａｃｙ"):
        assert shared_bot_name_or_none(name) is None, name
        assert shared_owner_or_none(name) is None, name
    assert shared_bot_name_or_none("Ａｌｉｃｅ") == "Ａｌｉｃｅ"


def test_nbsp_principal_sees_canonical_owner_thread(store):
    thread = store.create_shared_thread(
        "t", ["BotA"], owner="alice\u00a0smith")
    assert thread["owner"] == "alice smith"
    for principal in ("alice smith", "alice\u00a0smith",
                      "alice  smith", "human:alice\u00a0smith"):
        assert [t["thread_id"] for t in
                store.list_shared_threads([principal])] == [
                    thread["thread_id"]], principal
        assert store.get_shared_thread(
            thread["thread_id"], [principal])["thread_id"] == \
            thread["thread_id"]


def test_stored_message_shadow_kind_role_and_ghost_bot(store):
    row = (1, "alice", "bot\u200b", "event\u200b", "hi", 1700000000)
    msg = stored_shared_message(row)
    assert (msg["kind"], msg["role"]) == ("event", "bot")
    row = (2, "alice", "BOT", "EVENT", "hi", 1700000000)
    msg = stored_shared_message(row)
    assert (msg["kind"], msg["role"]) == ("event", "bot")
    thread = store.create_shared_thread("t", ["alice"], owner="alice")
    store._conn.execute(
        "INSERT INTO shared_thread_messages "
        "(thread_id,bot_name,role,kind,content,created_at) "
        "VALUES (?,?,?,?,?,?)",
        (thread["thread_id"], "mallory", "bot", "message",
         "ghost", 1700000000))
    store._conn.commit()
    got = store.get_shared_thread(thread["thread_id"], ["alice"])
    assert got["messages"][0]["bot_name"] == ""
    assert got["messages"][0]["content"] == "ghost"


def test_future_rows_do_not_crowd_list_and_updated_consistent(store):
    now = time.time()
    rows = [(f"shared-future{i:04d}", "f", '["BotA"]', "BotA",
             "alice", now + 86400, now) for i in range(1005)]
    rows.append(("shared-real00000001", "real", '["BotA"]', "BotA",
                 "alice", now - 10, now - 9999))
    store._conn.executemany(
        "INSERT INTO shared_threads (thread_id,title,participants,"
        "active_bot,owner,created_at,updated_at) "
        "VALUES (?,?,?,?,?,?,?)", rows)
    store._conn.commit()
    listed = store.list_shared_threads(["alice"])
    ids = [t["thread_id"] for t in listed]
    assert "shared-real00000001" in ids
    real = [t for t in listed
            if t["thread_id"] == "shared-real00000001"][0]
    assert real["updated_at"] >= real["created_at"] > 0


def test_handoff_ghost_active_no_empty_from(store):
    thread = store.create_shared_thread(
        "t", ["alice", "bob"], owner="alice")
    store._conn.execute(
        "UPDATE shared_threads SET active_bot='mallory' "
        "WHERE thread_id=?", (thread["thread_id"],))
    store._conn.commit()
    updated = store.handoff_shared_thread(
        thread["thread_id"], "bob", ["alice"])
    assert updated["handoff"]["from_bot"] == ""
    assert "「」" not in updated["handoff"]["event"]
    assert "bob" in updated["handoff"]["event"]
    assert SECRET not in str(updated)
