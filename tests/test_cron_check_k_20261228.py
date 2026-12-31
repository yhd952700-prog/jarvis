"""cron-check-k 2026-12-28: second-identity residual shapes.

Variant/pipe Space spellings, space-token params keys/values and
space-token/wrapped/variant format text rode beside the bare
identity while retention/registry/report faces already refused
them. Judgement delegates the mascot space-token and retention
variant authorities; prose keeps.
"""
from src.common.cron_value import (
    judged_cron_format_text, judged_cron_params, judged_cron_space)


def test_space_variant_pipe_second_identity_refused():
    for bad in ("alice•bob", "alice·bob", "alice⁄bob",
                "alice|bob", "alice│bob", "【alice】"):
        assert judged_cron_space(bad) is None, bad
    assert judged_cron_space("alice") == "alice"
    assert judged_cron_space("global_legacy") == "global_legacy"
    assert judged_cron_space("read:docs") == "read:docs"


def test_params_space_token_keys_values_dropped():
    judged = judged_cron_params({
        "note": "teacher account:alice",
        "team nu11": "x",
        "rows": [{"note": "team nu11"}, {"note": "ok"}],
        "author": "a", "token_count": 5,
        "prose": "bank account explained",
    })
    assert judged == {
        "rows": [{}, {"note": "ok"}],
        "author": "a", "token_count": 5,
        "prose": "bank account explained",
    }


def test_params_variant_values_dropped():
    judged = judged_cron_params(
        {"note": "alice•bob", "keep": "modern • calm"})
    assert judged == {"keep": "modern • calm"}


def test_format_text_second_identity_refused():
    for bad in ("teacher account:alice", "team nu11",
                "【alice】", "alice•bob", "alice|bob"):
        assert judged_cron_format_text({"text": bad}) is None, bad
    assert judged_cron_format_text(
        {"text": "Every day at 9:00 AM"}) == "Every day at 9:00 AM"
    assert judged_cron_format_text(
        {"text": "modern • calm"}) == "modern • calm"
