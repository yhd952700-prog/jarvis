"""startup-check-b 20261228 guards: residual new shapes fail-closed.

Scope: startup_value sole authority residual shapes only; desktop gate /
profile / lifecycle / sweep judged surfaces (20261226/27) not redone.
Probes in temp proved: giant-int crash, shadow sensitive keys riding,
split/encoded secret riding, garbage-prefix hiding true rows, evil
getattr crash, plugin count inconsistency, directory strip-merge.
"""
from src.common.startup_value import (
    clean_errors, clean_plugins, clean_stage_extra, clean_status_payload,
    clean_text, judged_age_limit, judged_directory, judged_epoch,
    millis_or_zero, sanitize_payload, seconds_or, status_callable_or_none,
)

SECRET = "sk-" + "a" * 32
SPLIT = "s,k-" + "a" * 32
ENCODED = "&#115;k-" + "a" * 32


class EvilStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_giant_int_never_crashes_judgement():
    assert seconds_or(10**400, 2.0) == 86400.0
    assert seconds_or(-(10**400), 2.0) == 2.0
    assert millis_or_zero(10**400) == 86_400_000.0
    assert judged_epoch(10**400) is None
    assert judged_age_limit(10**400, 30.0) == 10 * 365 * 24 * 3600.0
    assert seconds_or(EvilStr("5"), 2.0) == 2.0
    assert millis_or_zero(-0.0) == 0.0
    assert str(millis_or_zero(-0.0)) == "0.0"


def test_clean_text_secret_split_encoded_evil_invisible():
    for bad in (f"failed {SECRET}", SPLIT, ENCODED, "%73k-" + "a" * 32,
                "a\ue000b", "a\ufe0fb", "bad \u202eevil", EvilStr("hello")):
        assert clean_text(bad) is None, bad
    assert clean_text("100% coverage") == "100% coverage"
    assert clean_text("fish & chips") == "fish & chips"
    assert clean_text("预热完成") == "预热完成"


def test_garbage_prefix_never_hides_true_rows():
    errors = clean_errors([123] * 60 + [{"step": "real", "error": "boom"}])
    assert errors == [{"step": "real", "error": "boom"}]
    plugins = clean_plugins({
        "status": "done", "total": 1, "activated": 1,
        "failures": [123] * 60 + [{"plugin_id": "p1", "error": "x"}],
    })
    assert plugins["failures"] == [{"plugin_id": "p1", "error": "x"}]
    extra = clean_stage_extra(
        {**{f"k{i}": [1] for i in range(30)}, "real": "yes"})
    assert extra == {"real": "yes"}
    variants = {}
    for i in range(250):
        variants[" " * (i % 7) + "token" + " " * (i // 7)] = "x"
    payload = sanitize_payload({**variants, "real": "yes"}, lambda s: s)
    # sensitive shadow keys never consume the judged-entry cap
    assert payload.get("real") == "yes"


def test_shadow_sensitive_and_reserved_keys_never_ride():
    extra = clean_stage_extra({
        "apiKey": "x", "ＴＯＫＥＮ": "y", " token ": "z",
        "ＥＬＡＰＳＥＤ_ＭＳ": 999, "note": SPLIT, "big": 10**400,
        "negzero": -0.0, "count": 3,
    })
    assert extra == {"negzero": 0.0, "count": 3}
    assert str(extra["negzero"]) == "0.0"
    payload = sanitize_payload({
        "apiKey": "x", "ＴＯＫＥＮ": "y", " token ": "z",
        "nested": {"csrf_token": "c", "jwt": "j", "ok": 1},
        "big": 10**400, "negzero": -0.0, "ＨＯＳＴ": "evil.example",
        "host": "ｅｖｉｌ.example", "detail": ENCODED,
    }, lambda s: s)
    text = repr(payload)
    for leaked in ("apiKey", "ＴＯＫＥＮ", "csrf_token", "jwt",
                   "evil.example", "ｅｖｉｌ", ENCODED):
        assert leaked not in text, leaked
    assert payload["nested"] == {"ok": 1}
    assert payload["host"] == "<本机地址>"
    assert payload["big"] is None
    status = clean_status_payload(
        {"status": "ok", "detail": SPLIT, "apiKey": "x"})
    assert SPLIT not in repr(status) and "apiKey" not in status


def test_plugin_counts_reconcile_upward():
    plugins = clean_plugins({
        "status": "done", "total": 1, "activated": 5, "failed": 3,
        "pending": 2,
        "discover": {"discovered": 1, "skipped": 2, "failed": 1,
                     "failures": [{"plugin": "p", "stage": "load",
                                   "error": "x"}]},
    })
    assert plugins["total"] == 10
    assert plugins["discover"]["discovered"] == 3
    plugins = clean_plugins({
        "status": "failed", "total": 2, "failed": 0,
        "failures": [{"plugin_id": "a", "error": "x"},
                     {"plugin_id": "b", "error": "y"}],
    })
    assert plugins["failed"] == 2 and plugins["total"] == 2


def test_directory_and_callable_evil_fail_closed():
    assert judged_directory("/tmp/a\nb") is None
    assert judged_directory("/tmp/\u202eevil") is None
    assert judged_directory(" /tmp/x") is None
    assert judged_directory("/tmp/my dir") == "/tmp/my dir"
    assert judged_directory(EvilStr("/tmp/x")) is None

    class Boom:
        @property
        def health(self):
            raise RuntimeError(SECRET)

    assert status_callable_or_none(Boom(), "health") is None
