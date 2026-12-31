"""ci-check-cluster-a38: required bound/default params judged first.

a31-a37 judged defaulted NaN/kwonly/central/standalone/bound-named
and per-integration limits; required (no-default) cap/max_len/min_len
and numeric ``default`` params still compared/sliced/float()-ed
first, so a garbage bound crashed the judgement face with
TypeError/InvalidOperation instead of reading its garbage form.
Sibling non-bound params on the same faces (leet table, source
default, redact callable, installed-version module) crashed the
same way and are judged too.
"""
from decimal import Decimal

from src.common import (catalog_value, computer_value, context_value,
                        crypto_value, deliverable_value, drift_value,
                        evidence_value, kernel_value, log_value,
                        mail_value, member_value, notify_value,
                        policy_value, purge_value, research_value,
                        restart_value, rule_value, squad_value,
                        terminal_value, totp_value)

GARBAGE = ["x", None, complex(1, 2), b"x", [1], {"a": 1}, True,
           Decimal("NaN"), float("inf"), float("nan")]


def test_garbage_required_bounds_read_garbage_form():
    for g in GARBAGE:
        assert deliverable_value.bounded_text_or_none("hello", g) is None
        assert kernel_value.enforcement_text_echo("hello", g, "fb") == "fb"
        assert mail_value.mail_exact_text("hello", g) == ""
        assert member_value.member_optional_text("hello", g) is None
        assert notify_value.subscription_key_or_none(
            "abc123", min_len=g, max_len=64) is None
        assert notify_value.subscription_key_or_none(
            "abc123", min_len=1, max_len=g) is None
        assert evidence_value.text_or_empty("hello", g) == ""
        assert research_value.text_or_empty("hello", g) == ""
        assert rule_value.rule_text_or_none("hello", max_len=g) is None
        assert rule_value.stored_text_or_empty("hello", max_len=g) == ""
        assert squad_value.squad_text_or_none("hello", g) is None
        assert totp_value.digit_code_or_none(
            "123456", min_len=g, max_len=8) is None
        assert totp_value.digit_code_or_none(
            "123456", min_len=4, max_len=g) is None
        assert crypto_value.judged_passphrase_text(
            "hello", min_len=g) is None
        assert drift_value.text_or_empty("hello", g) == ""
        assert drift_value.clean_text_list(["hello"], cap=g) == []
        assert drift_value.clean_text_list(
            ["hello"], item_cap=g) == []
        assert computer_value.finite_seconds_or_default(
            "x", g) == 0.0
        assert purge_value.judged_retention_number("x", g) == 0.0
        assert restart_value.judged_max_restarts("x", g) == 0
        assert terminal_value.grace_seconds("x", g) == 2.0


def test_garbage_sibling_params_and_benign_unchanged():
    for g in GARBAGE:
        assert context_value.judged_source("garbage", g) == "explicit"
        assert log_value.judged_jsonable("hello", redact=g) is None
        assert catalog_value.decoded_squashed_key(
            "api_key", g) == "apikey"
    assert policy_value.installed_version_or_none("x", "a.b.c") is None
    assert policy_value.installed_version_or_none(None) is None
    assert policy_value.installed_version_or_none("x", 123) is None
    # benign bounds/defaults unchanged
    assert deliverable_value.bounded_text_or_none("hello", 3) == "hel"
    assert kernel_value.enforcement_text_echo("hello", 3, "fb") == "hel"
    assert mail_value.mail_exact_text("hello", 3) == "hel"
    assert notify_value.subscription_key_or_none(
        "abc123", min_len=1, max_len=64) == "abc123"
    assert evidence_value.text_or_empty("hello", 3) == "hel"
    assert rule_value.rule_text_or_none("hello", max_len=64) == "hello"
    assert squad_value.squad_text_or_none("hello", 64) == "hello"
    assert totp_value.digit_code_or_none(
        "123456", min_len=4, max_len=8) == "123456"
    assert crypto_value.judged_passphrase_text("hello", min_len=1) == "hello"
    assert drift_value.clean_text_list(["hello"]) == ["hello"]
    assert computer_value.finite_seconds_or_default("x", 5.0) == 5.0
    assert purge_value.judged_retention_number("x", 5.0) == 5.0
    assert restart_value.judged_max_restarts("x", 5) == 5
    assert terminal_value.grace_seconds("x", 5.0) == 5.0
    assert terminal_value.grace_seconds(5.0) == 5.0
    assert context_value.judged_source("garbage") == "explicit"
    assert log_value.judged_jsonable("hello") == "hello"
    assert catalog_value.decoded_squashed_key(
        "un@ssigned", {64: "a"}) == "unassigned"
