"""mascot-check-g: non-ASCII separator namespace/split-secret/PII,
activity shadow keys/type, detail shadow duplicate keys and
shadow-known past unknown cap, persist wrapped segment.
Probe-proven 2026-12-28."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, mascot_id_or_none, payload_or_none,
    persist_path_or_none, seen_ids_or_empty)

TOK = "abcdefghijklmnop123456"


def test_nonascii_namespace_identity_refused():
    for bad in ("human\u5bc6alice", "subject\u5bc6alice",
                "role\U0001f600alice", "agent\u20acalice"):
        assert mascot_id_or_none(bad) is None, bad
    assert collaborators_or_empty(
        ["human\u5bc6alice"] * 10001 + ["alice"]) == ["alice"]
    assert seen_ids_or_empty(
        ["human\u5bc6alice"] * 200001 + ["alice"]) == ["alice"]
    for keep in ("alice\u5bc6bob", "caf\u00e9", "alice.bob",
                 "\u8d22\u52a1\u90e8"):
        assert mascot_id_or_none(keep) == keep


def test_nonascii_split_secret_and_pii_refused():
    for bad in (f"sk-\u5bc6{TOK}", f"magic\u5bc6link {TOK}",
                f"password\u5bc6{TOK}",
                f"invite\U0001f600code {TOK}",
                "\u8eab\u4efd\u8bc1\u53f7\u5bc6"
                "110101199001011234"):
        assert detail_text(bad) == "", bad
        assert payload_or_none({"note": bad}) is None, bad
    assert detail_text("password manager notes") == \
        "password manager notes"
    assert detail_text("\u4f1a\u8bae\u8bb0\u5f552026") == \
        "\u4f1a\u8bae\u8bb0\u5f552026"
    out = payload_or_none({"magic\u5bc6link": "plain",
                           "author": "alice"})
    assert out == {"author": "alice"}
    assert detail_or_empty({"magic\u5bc6link": "plain",
                            "author": "alice"}) == \
        {"author": "alice"}


def test_activity_shadow_keys_and_type_read_true():
    for key in ("[type]", "typ3"):
        out = activity_or_none(
            {key: "collaborating", "collaborators": ["alice"]})
        assert out is not None and out["collaborators"] == \
            ["alice"], key
    for value in ("[collaborating]", "coll4borating",
                  "collaborating\u3002"):
        out = activity_or_none(
            {"type": value, "[collaborators]": ["alice"],
             "[task_id]": "task-1", "st3p": "working"})
        assert out == {"type": "collaborating",
                       "collaborators": ["alice"],
                       "task_id": "task-1",
                       "step": "working"}, value
    assert activity_or_none(
        {"type": "collaborating", "[type]": "collaborating",
         "collaborators": ["alice"]}) is None
    assert activity_or_none(
        {"type": "garbage", "collaborators": ["alice"]}) is None


def test_detail_shadow_duplicate_and_cap():
    assert detail_or_empty({"author": "a", "4uthor": "b"}) == \
        {"author": "a"}
    assert detail_or_empty({"[author]": "a"}) == {"author": "a"}
    detail = {f"k{i}": i for i in range(991)}
    detail["[prompt]"] = "hello"
    assert detail_or_empty(detail)["prompt"] == "hello"
    detail = {f"k{i}": i for i in range(991)}
    detail["pr0mpt"] = "hello"
    assert detail_or_empty(detail)["prompt"] == "hello"


def test_persist_wrapped_segment_refused():
    for bad in ("alice].db", "alice).db", "alice}.db",
                "alice\u00bb.db", "(alice.db"):
        assert persist_path_or_none(bad) is None, bad
    assert persist_path_or_none("my avatar.db") == "my avatar.db"
    assert persist_path_or_none("caf\u00e9.db") == "caf\u00e9.db"
