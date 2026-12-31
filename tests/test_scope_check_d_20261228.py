"""scope-check-d: filler/varsel route, ideographic-stop identity,
refusal homoglyph/encoded/curly-negation, shadow-duplicate fresh
latch, garbage-prefix clean scan cost/cap."""
import time

from src.common.scope_value import (
    clean_latch_table, refusal_fields_match, route_key_or_none)


def test_filler_and_variation_selector_routes_refuse():
    assert route_key_or_none("alice\u3164route") is None
    assert route_key_or_none("\u2800alice") is None
    assert route_key_or_none("alice\ufffc") is None
    assert route_key_or_none("alice\ufe0f") is None
    assert route_key_or_none("http://127.0.0.1:19052/api#fp") is not None
    assert route_key_or_none("café route") is not None


def test_ideographic_full_stop_one_identity():
    assert route_key_or_none("http://127\u30020\u30020\u30021/api") == \
        route_key_or_none("http://127.0.0.1/api")


def test_refusal_encoded_homoglyph_filler_spellings():
    assert refusal_fields_match(403, "l\u0430cks the admin scope")
    assert refusal_fields_match(403, "l\u3164acks the admin scope")
    assert refusal_fields_match(403, "\\u006cacks the admin scope")
    assert refusal_fields_match(403, "lacks the admin scope")


def test_refusal_negation_spellings_never_latch():
    assert not refusal_fields_match(
        403, "it doesn\u2019t lacks the admin scope")
    assert not refusal_fields_match(
        403, "no longer in any way lacks the admin scope")
    assert not refusal_fields_match(
        403, "lacks the admin scope, no longer true")
    assert refusal_fields_match(
        403, "not authorized: lacks the admin scope")


def test_shadow_duplicate_fresh_latch_not_hidden_by_expired():
    out = clean_latch_table(
        {"alice route": 100.0, "alice\u00a0route": 2000.0}, now=1000.0)
    assert out == {"alice route": 2000.0}
    out = clean_latch_table(
        {"alice route": 2000.0, "alice\u00a0route": 3000.0}, now=1000.0)
    assert out == {"alice route": 2000.0}


def test_garbage_prefix_scan_cheap_and_wide():
    raw = {f"route{i}": "x" for i in range(70000)}
    raw["alice route"] = 2000.0
    start = time.monotonic()
    out = clean_latch_table(raw, now=1000.0)
    assert out == {"alice route": 2000.0}
    assert time.monotonic() - start < 5.0
