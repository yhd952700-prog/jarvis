"""Session check f: exact shapes, params copy/budget, auth metadata
nested secrets, chat-session stored rows/list/title/delete faces."""
import sqlite3
import threading

from src.common.session_value import (
    principal_kind_or_unknown, secret_names_or_none,
    session_command_or_none, session_epoch_or_none,
    session_id_or_none, session_label_or_none,
    session_lookup_key_or_none, session_params_or_none,
    session_preview_or_none, session_text_clean,
    session_timeout_or_none, session_token_set_clean,
    session_token_set_or_none, stored_config_principal)
from src.common.auth_value import auth_metadata_or_none

SECRET = "SECRET_HOOK"


class EvilStr(str):
    def strip(self, *a, **k):
        raise RuntimeError(SECRET)
    def lower(self, *a, **k):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)
    def get(self, *a, **k):
        raise RuntimeError(SECRET)
    def __len__(self):
        raise RuntimeError(SECRET)


class EvilList(list):
    def __iter__(self):
        raise RuntimeError(SECRET)
    def __len__(self):
        raise RuntimeError(SECRET)


class EvilInt(int):
    def __float__(self):
        raise RuntimeError(SECRET)


def test_exact_shapes_hooks_never_run():
    assert session_id_or_none(EvilStr("abc")) is None
    assert session_id_or_none("abc", "5") is None
    assert session_id_or_none("abcdef", 10 ** 9) is None
    assert session_id_or_none("abc", True) is None
    assert principal_kind_or_unknown(EvilStr("admin")) == "unknown"
    assert session_label_or_none(EvilStr("hi"), 100) is None
    assert session_label_or_none("hi", "100") is None
    assert session_preview_or_none(EvilStr("hi")) is None
    assert session_text_clean(EvilStr("hi"), 100) == ""
    assert session_text_clean("hi", "100") == ""
    assert session_lookup_key_or_none(EvilStr("abc")) is None
    assert session_timeout_or_none(
        EvilInt(5), default=30, low=1, high=300) is None
    assert session_timeout_or_none(
        5, default="x", low=1, high=300) is None
    assert session_timeout_or_none(
        None, default=float("nan"), low=1, high=300) is None
    assert session_epoch_or_none(EvilInt(5)) is None
    assert secret_names_or_none(EvilList(["API_KEY"])) is None
    assert secret_names_or_none([EvilStr("API_KEY")]) is None
    assert session_token_set_or_none(EvilList(["prompt"])) is None
    assert session_token_set_clean(EvilList(["prompt"])) == frozenset()
    assert session_command_or_none(EvilList(["python"])) is None
    assert session_command_or_none([EvilStr("python")]) is None
    assert stored_config_principal(EvilDict(principal="alice")) is None
    # legit shapes still pass, plain types out
    assert session_id_or_none(" abc ") == "abc"
    assert type(session_id_or_none("abc")) is str


def test_params_deep_copy_and_total_budget():
    src = {"nested": {"x": 1}, "items": [{"y": 2}]}
    out = session_params_or_none(src)
    assert out == src
    out["nested"]["x"] = 99
    out["items"][0]["y"] = 99
    assert src == {"nested": {"x": 1}, "items": [{"y": 2}]}
    assert session_params_or_none(EvilDict(a=1)) is None
    assert session_params_or_none({"a": EvilDict(b=1)}) is None
    assert session_params_or_none({"a": EvilList([1])}) is None
    assert session_params_or_none({"a": EvilStr("x")}) is None
    assert session_params_or_none({"a": EvilInt(1)}) is None
    assert session_params_or_none({"a": ["x" * 100000] * 1000}) is None
    assert session_params_or_none({"a": [[1] * 1000] * 1000}) is None
    cyclic = {}
    cyclic["self"] = cyclic
    assert session_params_or_none(cyclic) is None


def test_auth_metadata_nested_secret_dropped():
    out = auth_metadata_or_none(
        {"note": "ok", "nested": {"api_key": "S", "x": 1},
         "items": [{"token": "S", "y": 2}], "password": "S"})
    assert out == {"note": "ok", "nested": {"x": 1},
                   "items": [{"y": 2}]}


def _fake_store(rows):
    from src.ai.conversation_store import ConversationStore
    store = object.__new__(ConversationStore)
    store._lock = threading.RLock()
    store._conn = sqlite3.connect(":memory:")
    store._conn.execute(
        "CREATE TABLE conversation_turns (principal_id TEXT)")
    store._conn.executemany(
        "INSERT INTO conversation_turns VALUES (?)",
        [(r,) for r in rows])
    store._conn.execute(
        "CREATE TABLE chat_sessions (session_id TEXT PRIMARY KEY,"
        " agent_id TEXT, owner_principal TEXT, title TEXT,"
        " archived INTEGER, space_id TEXT, created_at REAL,"
        " updated_at REAL, title_source TEXT, lifecycle_status TEXT,"
        " end_reason TEXT, ended_at REAL, activity_label TEXT,"
        " activity_at REAL, parent_session_id TEXT, source TEXT,"
        " activity_label2 TEXT)")
    store._conn.commit()
    return store


def test_chat_stored_row_lifecycle_and_fields_judged():
    from src.ai.conversation_store import _chat_session_dict
    row = ("jarvis-alice-s1", {"api_key": "S"}, "alice", "hi", 0,
           ["S"], 1.0, 2.0, "x" * 5000, "ENDED", "r", 3.0, "act",
           4.0, "z" * 5000, "y" * 5000)
    got = _chat_session_dict(row)
    assert got["lifecycle_status"] == "ended"
    assert got["agent_id"] == "jarvis"
    assert got["space_id"] is None
    assert got["title_source"] is None
    assert got["source"] == ""
    assert got["parent_session_id"] == ""
    row2 = list(row)
    row2[9] = "garbage-status"
    assert _chat_session_dict(tuple(row2))["lifecycle_status"] == "active"


def test_list_session_ids_legacy_flag_and_garbage():
    store = _fake_store([
        "jarvis-legacy1", "jarvis-alice-chat1", "jarvis-bob-chat2",
        "jarvis-", "other", "jarvis-alice-" + "x" * 600,
        "jarvis-alice-bad\nname"])
    # "false" must not expose legacy rows to a member
    assert store.list_session_ids(
        "alice", known_principals=["bob"],
        allow_legacy="false") == ["chat1"]
    assert store.list_session_ids(
        "alice", known_principals="bob",
        allow_legacy=True) == ["chat1", "legacy1"]
    assert store.list_session_ids(
        ["alice"], allow_legacy=True) == []
    # garbage known set: legacy stays closed (cannot prove the
    # legacy rows are not another member's)
    assert store.list_session_ids(
        "alice", known_principals=EvilList(["bob"]),
        allow_legacy=True) == ["chat1"]


def test_title_and_delete_garbage_faces():
    store = _fake_store([])
    store._conn.execute(
        "INSERT INTO chat_sessions (session_id, agent_id,"
        " owner_principal, title, archived, space_id, created_at,"
        " updated_at, title_source, lifecycle_status, end_reason,"
        " ended_at, activity_label, activity_at, parent_session_id,"
        " source) VALUES ('jarvis-alice-s1','bot1','alice','hi',0,"
        " 'space1',1,2,'user','active','',0,'',0,'','')")
    store._conn.execute(
        "INSERT INTO chat_sessions (session_id, agent_id,"
        " owner_principal, title, archived, space_id, created_at,"
        " updated_at, title_source, lifecycle_status, end_reason,"
        " ended_at, activity_label, activity_at, parent_session_id,"
        " source) VALUES ('jarvis--s2','bot1','','hi2',0,"
        " NULL,1,2,'user','active','',0,'',0,'','')")
    store._conn.commit()
    # container title must not repr-store
    try:
        store.set_session_title("jarvis-alice-s1", {"api_key": "S"})
        raised = False
    except Exception:
        raised = True
    assert raised
    assert store.get_session_title("jarvis-alice-s1") == "hi"
    # garbage owner deletes nothing (not the '' owner rows)
    assert store.delete_chat_sessions_for_owner(["alice"]) == 0
    assert store.delete_chat_sessions_for_owner("") == 0
    assert store.delete_chat_sessions_for_owner(None) == 0
    assert store.delete_chat_sessions_for_owner(
        "alice", visible_space_ids=EvilList(["space1"])) == 0
    assert store.get_chat_session("jarvis-alice-s1") is not None
