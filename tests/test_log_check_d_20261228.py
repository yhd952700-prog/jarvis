"""log-check-d guards: residual new shapes (2026-12-28).

Probe-proven before fix: bank_account/pin_code/magic_link/
credit_score/ssh_key keys rode judged_jsonable beside the
judged secret names; author/4uthor and enabled/en4bled shadow
duplicate keys both rode; labelled/space-token string values
rode extras (redact_text does not catch them); labelled text
rode message/ts; Space variant/wrapped/namespace spellings
rode beside the bare id; ERR0R/【ERROR】 level read INFO;
variant/wrapped path components rode log path/tail.
"""
import pytest

from src.common.log_value import (
    judged_jsonable, judged_level_name, judged_log_path,
    judged_message_or_none, judged_space_id_or_none,
    judged_ts_or_none, log_tail_parts_or_none)


def test_secret_synonym_keys_drop():
    out = judged_jsonable({
        "bank_account": "123", "pin_code": "1234",
        "magic_link": "x", "credit_score": 750,
        "ssh_key": "k", "bankaccount2": "9",
        "author": "a", "token_count": 5,
        "nested": {"bank_account": "1", "hint": "ok"}})
    assert out == {"author": "a", "token_count": 5,
                   "nested": {"hint": "ok"}}


def test_shadow_duplicate_keys_first_wins():
    out = judged_jsonable({
        "author": "a", "4uthor": "b", "Author": "c",
        "enabled": True, "en4bled": False, "name": "x"})
    assert out == {"author": "a", "enabled": True, "name": "x"}


def test_labelled_values_and_message_refuse():
    out = judged_jsonable({
        "note": "my pin is 1234",
        "hint": "teacher account:alice",
        "ok": "token count 5",
        "prose": "bank account explained"})
    assert out == {"note": None, "hint": None,
                   "ok": "token count 5",
                   "prose": "bank account explained"}
    assert judged_message_or_none("my pin is 1234") is None
    assert judged_message_or_none("teacher account:alice") is None
    assert judged_message_or_none("token count 5") == "token count 5"
    assert judged_message_or_none(
        "password manager notes") == "password manager notes"


def test_space_second_identity_refuses_sentinel_keeps():
    for bad in ("teacher account:alice", "alice•bob", "alice|bob",
                "【alice】", "nu11", "account:alice"):
        assert judged_space_id_or_none(bad) is None, bad
    assert judged_space_id_or_none("global_legacy") == "global_legacy"
    assert judged_space_id_or_none("alice") == "alice"


def test_ts_and_level_shadow():
    assert judged_ts_or_none("my pin is 1234") is None
    assert judged_ts_or_none("2026-12-29") == "2026-12-29"
    assert judged_level_name("ERR0R") == "ERROR"
    assert judged_level_name("【ERROR】") == "ERROR"
    assert judged_level_name("error") == "ERROR"
    assert judged_level_name("bogus") == "INFO"


def test_path_variant_components_refuse():
    for bad in ("alice•bob/app.log", "【alice】/app.log",
                "alice|bob.log"):
        with pytest.raises(ValueError):
            judged_log_path(bad)
    assert str(judged_log_path("logs/app.log")) == "logs/app.log"
    assert log_tail_parts_or_none(["alice•bob.log"]) is None
    assert log_tail_parts_or_none(["【alice】.log"]) is None
    assert log_tail_parts_or_none(["app.log"]) == ["app.log"]
