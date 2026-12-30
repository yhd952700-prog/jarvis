"""Source-check-c guards: shadow/invisible/consistency residuals.

Probe-proven (temp dirs only): fullwidth/homoglyph/filler/pure-
punctuation source identities beside the canonical one, giant-int
float() crashes, shadow config/mapping/header keys hiding or
duplicating real fields, alias paths, unbounded node refs and
shared-DAG deep-copy expansion, RSS shadow space/text/ledger
shapes.  Judgement stays in pipeline_value / rss_value.
"""
import json
import math
import time

from src.common import rss_value as rv


class EvilStr(str):
    def __eq__(self, other):  # pragma: no cover - must not run
        raise AssertionError("evil eq hook ran")

    __hash__ = str.__hash__


class EvilInt(int):
    def __float__(self):  # pragma: no cover - must not run
        raise AssertionError("evil float hook ran")












def test_rss_shadow_space_text_display_validator_link():
    assert rv.rss_envelope_space("ａｌｉｃｅ") == "alice"
    assert rv.rss_envelope_space("аdmin") == "global_legacy"
    assert rv.rss_envelope_space("!!!") == "global_legacy"
    assert rv.rss_envelope_space("role:admin") == "global_legacy"
    assert rv.rss_text_or_none("a\ufdd0b") is None
    assert rv.rss_text_or_none("alice\u2800") is None
    assert rv.rss_text_or_none("!!!") is None
    assert rv.rss_text_or_none("café") == "café"
    assert "\u2800" not in rv.rss_display_text("a\u2800b\ufdd0c")
    assert "sk-" not in rv.rss_display_text(
        "key sk-|abcdefghijklmnop123456 end")
    assert rv.rss_validator_or_none("Ｗ/\"abc\"") == 'W/"abc"'
    assert rv.rss_link_or_empty(
        "https://ｅｘａｍｐｌｅ.com/x") == "https://example.com/x"
    assert rv.rss_interval_or_none(1e308) is None
    assert rv.rss_interval_or_none(3600.9) == 3600


def test_rss_ledger_and_fetch_shadow_shapes():
    shadow_section = json.dumps(
        {"ｓｕｂｓｃｒｉｐｔｉｏｎｓ": [{"id": "1"}],
         "entries": [], "seen_keys": []})
    assert rv.rss_ledger_or_none(shadow_section) is None
    dup = json.dumps(
        {"subscriptions": [
            {"id": "ａ", "space_id": "s", "created_at": -0.0},
            {"id": "a", "space_id": "s"}],
         "entries": [], "seen_keys": []})
    state = rv.rss_ledger_or_none(dup)
    assert state is not None
    assert len(state["subscriptions"]) == 1
    assert state["subscriptions"][0]["id"] == "a"
    assert math.copysign(
        1, state["subscriptions"][0]["created_at"]) > 0
    shadow_key = ('{"subscriptions":[{"id":"1","ｉｄ":"2"}],'
                  '"entries":[],"seen_keys":[]}')
    assert rv.rss_ledger_or_none(shadow_key) is None

    class Fetched:
        status = 200
        body = b"x"
        truncated = False
        headers = {"Ｅtag": "a", "ETag": "b"}

    shape = rv.rss_fetch_shape_or_none(Fetched())
    assert shape is not None
    assert shape["headers"] == {"etag": "b"} or \
        shape["headers"] == {"etag": "a"}
    assert len(shape["headers"]) == 1
    assert rv.rss_subscription_verdict_or_none(
        {EvilStr("action"): "ok"},
        {"phase": "space", "space_empty": False}) is None
