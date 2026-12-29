"""score-check-d: namespace/leet-reserved/labelled identity,
labelled critique text, PII/leet metadata keys (20261228)."""
import time

from src.common.score_value import (
    critique_text_or_none, entry_fields_judged, feedback_id_or_none)


def test_namespace_and_leet_reserved_identity_refused():
    for bad in ("human密alice", "role\U0001f600alice",
                "subject:alice", "login:alice", "nu11", "n0ne",
                "undef1ned", "gl0bal_legacy", "alice•", "«alice»"):
        assert feedback_id_or_none(bad) is None, bad
    for good in ("alice", "alice@example.com", "café",
                 "llama3:8b", "read:docs", "AT&T", "alice密bob",
                 "mary-ann", "token_count"):
        assert feedback_id_or_none(good) == good, good


def test_labelled_identity_refused():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc12345", "passw0rd"):
        assert feedback_id_or_none(bad) is None, bad


def test_labelled_critique_text_refused_prose_keeps():
    for bad in ("magic_link-abc12345", "invite_code-xyz987",
                "bank_account-6222021234567890", "pin code 1234",
                "passw0rd"):
        assert critique_text_or_none(bad) is None, bad
    for good in ("good work", "password manager notes",
                 "token count 5", "credit score explained"):
        assert critique_text_or_none(good) == good, good


def test_metadata_pii_leet_keys_and_shadow_duplicate_refused():
    now = time.time()
    for meta in ({"voter_id": "x"}, {"credit_score": 750},
                 {"身份证号": "x"}, {"alarm_code": "1"},
                 {"passw0rd": "x"},
                 {"4uthor": "b", "author": "a"}):
        assert entry_fields_judged(
            "e1", 1, "critique", "ok", meta, now,
            {"critique"}) is None, meta
    judged = entry_fields_judged(
        "e1", 1, "critique", "ok",
        {"author": "a", "token_count": 3}, now, {"critique"})
    assert judged["metadata"] == {"author": "a", "token_count": 3}


def test_entry_id_namespace_refused():
    now = time.time()
    for bad in ("human密alice", "nu11", "alice•"):
        assert entry_fields_judged(
            bad, 1, "critique", "ok", {}, now,
            {"critique"}) is None, bad
