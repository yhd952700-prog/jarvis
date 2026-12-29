"""memory-check-h residual: encoded context keys, garbage prefix,
blank glyphs, shadow enum, zero embedding, sensitive synonyms."""
from enum import Enum

import pytest

from src.common.memory_value import (
    clean_context, judged_embedding, judged_enum, judged_str_list,
    judged_text_or_none)


class Outcome(Enum):
    SUCCESS = "success"
    FAILURE = "failure"


def test_encoded_sensitive_and_duplicate_context_keys():
    assert clean_context({"%74oken": "x", "ok": 1}) == {"ok": 1}
    assert clean_context({"&#116;oken": "x", "ok": 1}) == {"ok": 1}
    assert clean_context({r"\u0074oken": "x", "ok": 1}) == {"ok": 1}
    assert clean_context({"x": {"%61pi_key": "v", "ok": 1}}) == {
        "x": {"ok": 1}}
    # Encoded duplicate is a second payload for the same key.
    assert clean_context({"a": 1, "%61": 2}) == {"a": 1}
    assert clean_context({"a": 1, "&#97;": 2}) == {"a": 1}
    # Lone encoded-looking benign key keeps its spelling.
    assert clean_context({"100% coverage": 1}) == {"100% coverage": 1}


def test_context_garbage_prefix_never_hides_real_keys():
    sensitive = {f"token_{i}": "x" for i in range(1000)}
    sensitive["real"] = "yes"
    assert clean_context(sensitive) == {"real": "yes"}
    garbage = {f"bad\nkey{i}": i for i in range(1000)}
    garbage["real"] = "yes"
    assert clean_context(garbage) == {"real": "yes"}


def test_blank_glyphs_never_ride_text():
    for ch in ("\u115f", "\u1160", "\u17b4", "\u17b5", "\u2800",
               "\u3164", "\uffa0"):
        assert judged_text_or_none(f"alice{ch}bob") is None
        assert judged_str_list([f"alice{ch}bob", "ok"]) == ["ok"]
        assert clean_context({"note": f"alice{ch}bob"}) == {}
    assert judged_text_or_none("alice bob") == "alice bob"
    assert judged_text_or_none("한국어 메모") == "한국어 메모"


def test_shadow_enum_spellings_one_member():
    assert judged_enum("SUCCESS", Outcome, "outcome") is Outcome.SUCCESS
    assert judged_enum("Success", Outcome, "outcome") is Outcome.SUCCESS
    assert judged_enum("ｓｕｃｃｅｓｓ", Outcome, "outcome") \
        is Outcome.SUCCESS
    assert judged_enum(" success ", Outcome, "outcome") is Outcome.SUCCESS
    with pytest.raises(ValueError):
        judged_enum("banana", Outcome, "outcome")

    class Ambiguous(Enum):
        A = "same"
        B = "SAME"

    with pytest.raises(ValueError):
        judged_enum("same", Ambiguous, "outcome")


def test_zero_embedding_is_no_embedding():
    assert judged_embedding([0, 0, 0]) is None
    assert judged_embedding([0.0]) is None
    assert judged_embedding([0, 0.5]) == [0.0, 0.5]


def test_sensitive_synonyms_never_ride_context():
    for key in ("jwt", "signature", "csrf", "dsn", "database_url",
                "connection_string", "db_dsn", "webhook_signature"):
        assert clean_context({key: "v", "ok": 1}) == {"ok": 1}, key
    assert clean_context({"note": "v"}) == {"note": "v"}
