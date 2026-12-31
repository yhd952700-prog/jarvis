"""goal-check-h guards: residual new shapes.

Non-ASCII namespace / leet reserved goal ids, bare-email id
refused, wrapped/leet enum spellings reading the default
(terminal states revived), shadow duplicate metadata keys,
hyphen-labelled PII/secret values in metadata/title/error,
fullwidth verdict counts and wrapped Space ids all rode past
goal a-g judgement.
"""
from src.common.goal_value import (
    goal_count_text, goal_error_text, goal_id_or_none,
    goal_metadata, goal_priority, goal_result,
    goal_space_or_none, goal_status_name, goal_title,
    task_status_name)


def test_namespace_and_leet_reserved_ids_refused():
    for bad in ("human密alice", "role\U0001F600alice",
                "gl0bal_legacy", "nu11", "n0ne", "undef1ned"):
        assert goal_id_or_none(bad) is None, bad
    for good in ("alice密bob", "café", "llama3:8b",
                 "alice.bob", "mary-ann"):
        assert goal_id_or_none(good) == good, good


def test_bare_email_id_keeps():
    assert goal_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert goal_id_or_none("email: alice@example.com") is None


def test_wrapped_leet_enums_read_true_word():
    assert goal_status_name("[completed]") == "completed"
    assert goal_status_name("c0mpleted") == "completed"
    assert goal_status_name("completed。") == "completed"
    assert task_status_name("f41led") == "failed"
    assert task_status_name("r34dy") == "ready"
    assert goal_priority("[high]") == "high"
    assert goal_priority("h1gh") == "high"
    assert goal_status_name("garbage") == "pending"
    assert goal_priority("garbage") == "medium"


def test_shadow_duplicate_metadata_keys_first_wins():
    meta = goal_metadata(
        {"author": "a", "4uthor": "b", "token_count": 3})
    assert meta == {"author": "a", "token_count": 3}
    assert goal_result({"author": "a", "4uthor": "b"}) == \
        {"author": "a"}


def test_hyphen_labelled_values_refused():
    meta = goal_metadata({
        "note": "身份证号-110101199001011234",
        "link": "magic_link-abc123def456",
        "real": "ok", "topic": "magic_link",
        "prose": "password manager notes"})
    assert meta == {"real": "ok", "topic": "magic_link",
                    "prose": "password manager notes"}
    assert goal_title("身份证号-110101199001011234") == ""
    assert goal_title("magic_link-abc123def456") == ""
    assert goal_title("Weekly report") == "Weekly report"
    err = goal_error_text(
        ValueError("failed 身份证号-110101199001011234 end"))
    assert "110101199001011234" not in err
    err2 = goal_error_text(ValueError("magic_link-abc123def456"))
    assert "abc123def456" not in err2


def test_count_text_and_space_faces():
    assert goal_count_text("４００") == "400"
    assert goal_count_text("[400]") == "400"
    assert goal_count_text("400") == "400"
    assert goal_count_text("garbage") == "0"
    assert goal_space_or_none("[Acme]") is None
    assert goal_space_or_none("Acme•") is None
    assert goal_space_or_none("human密alice") is None
    assert goal_space_or_none("space-1") == "space-1"
    assert goal_space_or_none("global_legacy") == "global_legacy"
