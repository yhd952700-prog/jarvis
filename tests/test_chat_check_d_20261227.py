"""Chat check d: exact/stored/summary residual shapes fail closed."""
import os
import sqlite3

from src.ai.conversation_store import ConversationStore
from src.common.chat_value import (
    chat_attachments_or_none, chat_principal_or_none, chat_snippet_width,
    stored_attachments, stored_content, stored_role)

SECRET = "sk-" + "A" * 32


class EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError(SECRET)


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([{"path": "a/b.txt"}] * 5000)


class EvilStr(str):
    def strip(self, *args):
        raise RuntimeError(SECRET)


def test_attachments_exact_and_logical_path():
    assert chat_attachments_or_none([EvilDict(path="a/b.txt")]) is None
    assert chat_attachments_or_none(EvilList()) is None
    assert chat_attachments_or_none(
        [{"path": "../../etc/passwd"}]) is None
    assert chat_attachments_or_none(
        [{"path": "a\\..\\..\\etc\\passwd"}]) is None
    assert chat_attachments_or_none(
        [{"path": "C:/windows/win.ini"}]) is None
    assert chat_attachments_or_none(
        [{"path": "a/b.txt", "name": "../x"}]) is None
    assert chat_attachments_or_none(
        [{"path": "accounts/alice/a.txt", "name": "a.txt",
          "size": 3}]) == [{"path": "accounts/alice/a.txt",
                             "name": "a.txt", "size": 3}]
    assert stored_attachments(
        '[{"path":"ok.txt","path":"../../etc/passwd"}]') == []
    assert stored_attachments(
        '[{"path":"a.txt","size":NaN}]') == []
    assert stored_attachments("[" + " " * 70000 + "]") == []


def test_stored_text_and_exact_scalars():
    assert stored_role("system\n" + SECRET) == ""
    assert stored_role("system") == "system"
    cleaned = stored_content("x" * 300000 + "\u202e" + SECRET)
    assert len(cleaned) <= 100000 and "\u202e" not in cleaned
    assert stored_content(b"blob") == ""
    assert chat_snippet_width(True) == 60
    assert chat_principal_or_none(EvilStr("alice")) is None


def test_store_summary_and_garbage_faces(tmp_path):
    path = os.path.join(str(tmp_path), "c.db")
    store = ConversationStore(path)
    store.append("jarvis-s1", 1, "user", "hi")
    conn = sqlite3.connect(path)
    conn.execute(
        "INSERT INTO conversation_turns"
        "(principal_id,turn,role,content,created_at,status)"
        " VALUES(?,?,?,?,?,?)",
        ("jarvis-s1", 2, "user", "x" * 300000 + "\u202e",
         0, "completed"))
    conn.execute(
        "INSERT INTO conversation_summaries"
        "(principal_id,summary,last_seq,updated_at) VALUES(?,?,?,?)",
        ("jarvis-s1", sqlite3.Binary(SECRET.encode()), "garbage", 0))
    conn.commit()
    conn.close()
    loaded = store.load("jarvis-s1")
    assert all(len(r["content"]) <= 100000 for r in loaded)
    assert all("\u202e" not in r["content"] for r in loaded)
    assert store.get_summary("jarvis-s1") == ""
    assert store.summarize_overflow("jarvis-s1", "x") == 0
    assert store.summarize_overflow("jarvis-s1", True) == 0
    assert store.get_last_turn({"x": SECRET}) == 0
    assert store.find_presaved_turn("jarvis-s1", EvilStr("k")) is None
    assert store.load({"x": SECRET}) == []
