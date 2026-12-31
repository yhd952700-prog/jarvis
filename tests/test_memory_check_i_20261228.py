"""memory-check-i: synonym/leet sensitive keys, overlay identity,
shadow wrapped keys, wrapped/leet enum, fullwidth numeric,
list garbage prefix, variant tag fold."""
from enum import Enum

import pytest

from src.common.memory_value import (
    clean_context, judged_duration_ms, judged_enum, judged_identity,
    judged_recall_enum, judged_score, judged_str_list,
    judged_text_or_none, recall_fold,
)


class Outcome(Enum):
    SUCCESS = "success"
    FAILURE = "failure"


def test_synonym_leet_sensitive_context_keys_dropped():
    ctx = {k: "x" for k in (
        "magic_link", "invite_code", "reset_code",
        "verification_code", "p@ssword", "passw0rd", "t0ken",
        "s3cret", "api-k3y")}
    ctx["author"] = "alice"
    ctx["country_code"] = "CN"
    assert clean_context(ctx) == {"author": "alice", "country_code": "CN"}


def test_overlay_identity_text_and_key_refused():
    assert judged_identity("a\u0336lice") is None
    assert judged_identity("alice") == "alice"
    assert judged_text_or_none("a\u0336lice note") is None
    assert judged_text_or_none("cafe\u0301 note") is not None
    assert clean_context(
        {"a\u0336uthor": "mallory", "author": "alice"}) == {
        "author": "alice"}
    assert judged_str_list(["a\u0336lice", "alice"]) == ["alice"]


def test_shadow_wrapped_context_keys_one_identity():
    assert clean_context(
        {"author": "alice", "[author]": "mallory",
         "author\u3002": "mallory2"}) == {"author": "alice"}
    assert clean_context({"my-key": 1, "my_key": 2}) == {
        "my-key": 1, "my_key": 2}


def test_wrapped_leet_enum_reads_true_member():
    for spelling in ("[success]", "success\u3002", "succ355",
                     "\u00absuccess\u00bb"):
        assert judged_enum(spelling, Outcome, "outcome") \
            is Outcome.SUCCESS
        assert judged_recall_enum(spelling, Outcome) \
            is Outcome.SUCCESS
    with pytest.raises(ValueError):
        judged_enum("garbage", Outcome, "outcome")
    assert judged_recall_enum("garbage", Outcome) is None


def test_fullwidth_numeric_score_and_duration():
    assert judged_score("\uff10.\uff19") == 0.9
    assert judged_score("0\uff0e9") == 0.9
    assert judged_duration_ms("\uff19") == 9.0
    assert judged_score("garbage") == 0.5


def test_context_list_garbage_prefix_hides_no_real_row():
    assert clean_context(
        {"items": ["bad\u200b"] * 100 + ["real"]}) == {
        "items": ["real"]}
    assert clean_context({"items": [None, "x", None, "y"]}) == {
        "items": [None, "x", None, "y"]}


def test_variant_tag_one_identity():
    assert recall_fold("alice\u2022bob") == recall_fold("alice.bob")
    assert judged_str_list(
        ["alice.bob", "alice\u2022bob", "alice\u2044bob"]) == [
        "alice.bob"]
