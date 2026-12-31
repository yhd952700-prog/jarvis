"""retention-check-h: space-token second identities, leet shadow
extra keys, params sensitive/shadow keys, labelled segments."""
from src.common.retention_value import (
    archive_segment_or_none, extra_copy_or_none,
    hold_scope_or_none, judged_retention_params,
    record_id_or_none, text_or_none, warnings_or_none,
    anchor_record_or_none)


def test_space_token_text_id_scope_refused():
    for bad in ("teacher account:alice", "team nu11",
                "lead human密alice"):
        assert text_or_none(bad) is None
        assert record_id_or_none(bad) is None
        assert hold_scope_or_none(bad) is None
        assert warnings_or_none([bad]) is None
    assert text_or_none("token count 5") == "token count 5"
    assert text_or_none("bank account explained")
    assert text_or_none("password manager notes")
    assert record_id_or_none("alice-1") == "alice-1"
    assert hold_scope_or_none("global") == "global"


def test_extra_leet_shadow_and_space_values_refused():
    assert extra_copy_or_none(
        {"author": "a", "4uthor": "b"}) is None
    assert extra_copy_or_none(
        {"note": "teacher account:alice"}) is None
    assert extra_copy_or_none({"team nu11": "x"}) is None
    # token_count/author/country_code are clean facts, not secrets.
    assert extra_copy_or_none(
        {"author": "a", "token_count": 5,
         "country_code": "US"}) == {
        "author": "a", "token_count": 5, "country_code": "US"}


def test_params_sensitive_shadow_space_dropped():
    judged = judged_retention_params({
        "bank_account": "1", "pin_code": "2",
        "author": "a", "4uthor": "b",
        "note": "teacher account:alice",
        "token_count": 5})
    assert judged == {"author": "a", "token_count": 5}


def test_segment_space_and_labelled_refused():
    assert archive_segment_or_none("team nu11.txt") is None
    assert archive_segment_or_none(
        "magiclinkabc123xyz.txt") is None
    assert archive_segment_or_none("guide.txt") == "guide.txt"
    assert archive_segment_or_none(
        "password-manager.txt") == "password-manager.txt"


def test_anchor_kind_space_refused():
    assert anchor_record_or_none({
        "kind": "teacher account:alice",
        "pruned_through_seq": 1, "tail_seq": 2}) is None
    assert anchor_record_or_none({
        "kind": "audit-anchor",
        "pruned_through_seq": 1, "tail_seq": 2})["kind"] \
        == "audit-anchor"
