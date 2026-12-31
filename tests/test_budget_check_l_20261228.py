"""budget-check-l: wrapped/overlay/variant/non-ascii-namespace/
leet-reserved/labelled identities, bare-email keep, wrapped/leet
period reads true word, leet verdict key, shadow dup verdict keys."""
from src.common.budget_value import (
    budget_verdict_or_none, id_or_none, period_or_none,
    seq_tag_or_empty, task_id_or_none, text_or_empty,
    verdict_accepted)


def test_task_identity_second_spellings_refused():
    for bad in ("[alice]", "«alice»", "(alice)", "alice•",
                "alice。", "a\u0336l\u0336i\u0336c\u0336e\u0336",
                "alice•bob", "human密alice", "role😀alice",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy",
                "身份证号-110101199001011234",
                "magic_link-abc123xyz", "passw0rd"):
        assert task_id_or_none(bad) is None, bad
    for good in ("alice", "café", "task-1", "Alice Smith",
                 "Москва", "★"):
        assert task_id_or_none(good) == good, good


def test_bare_email_identity_kept():
    assert task_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert id_or_none("alice@example.com") == "alice@example.com"
    assert text_or_empty("alice@example.com") == \
        "alice@example.com"
    assert task_id_or_none("email:alice@example.com") is None


def test_period_wrapped_leet_reads_true_word():
    assert period_or_none("[month]") == "month"
    assert period_or_none("m0nth") == "month"
    assert period_or_none("w33k") == "week"
    assert period_or_none("day。") == "day"
    assert period_or_none("garbage") is None


def test_text_labelled_refused_topic_kept():
    assert text_or_empty("身份证号-110101199001011234") == ""
    assert text_or_empty("magic_link-abc123xyz") == ""
    assert text_or_empty("Weekly report") == "Weekly report"
    assert text_or_empty("magic_link") == "magic_link"
    assert text_or_empty("a\u0336lice") == ""


def test_verdict_shadow_key_and_seq():
    assert verdict_accepted({"[accepted]": True}) is True
    assert verdict_accepted({"4ccepted": True}) is True
    assert verdict_accepted(
        {"accepted": True, "[accepted]": False}) is False
    assert verdict_accepted({"accepted": "true"}) is False
    assert seq_tag_or_empty("[alice]") == ""
    assert seq_tag_or_empty("alice") == "[#alice] "


def test_verdict_snapshot_shadow_dup_and_labelled():
    assert budget_verdict_or_none(
        {"author": "a", "4uthor": "b"}) is None
    assert budget_verdict_or_none(
        {"note": "身份证号-110101199001011234"}) is None
    assert budget_verdict_or_none({"author": "alice"}) == \
        {"author": "alice"}
