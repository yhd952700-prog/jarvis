"""trace-check-c guards (2026-12-28): residual trace shapes.

Reserved/Windows/namespace trace ids, shadow-duplicate ids/attrs,
glued sensitive keys, split-secret text, evil-subclass hooks,
giant numbers, future epochs and shadow OTLP endpoints must
fail closed; legitimate ids/names/endpoints keep.
"""
import math
import time

from src.common import trace_value as tr
from src.common import tracing_value as tv

SECRET = "sk-" + "A" * 40
SPLIT = "s.k-" + "A" * 40


def test_trace_id_reserved_alias_namespace_secret():
    for bad in ("null", "none", "global_legacy", "CON", "con.txt",
                "alice.", "agent.alice", "human.alice", "alice..bob",
                SECRET, SPLIT):
        assert tv.trace_id_or_none(bad) is None, bad
    for ok in ("abc-123", "unknown", "svc.alice", "a" * 32,
               "trace_1.2-3"):
        assert tv.trace_id_or_none(ok) == ok, ok
    assert tr.judged_id_list(
        ["alice", "ALICE", "alice", "null", "CON", "agent.alice",
         SECRET, "bob"]) == ["alice", "bob"]


def test_attributes_glued_sensitive_shadow_split_secret():
    attrs = tv.attributes({
        "apikey": SECRET, "accessToken": SECRET, "clientSecret": SECRET,
        "csrf": SECRET, "jwt": SECRET, "note": SPLIT,
        "Token": "a", "token": "b", "TOKEN": "c",
        "x": -0.0, "y": 10 ** 400, "z": "pua",
        "w": "́lead", "v": "a‮b", "ok": "café", "n": 3})
    assert SECRET not in repr(attrs) and SPLIT not in repr(attrs)
    for key in ("apikey", "accessToken", "clientSecret", "csrf", "jwt"):
        assert attrs[key] == "REDACTED", key
    assert "note" not in attrs and "z" not in attrs
    assert "w" not in attrs and "v" not in attrs and "y" not in attrs
    assert list(attrs).count("Token") + list(attrs).count("token") \
        + list(attrs).count("TOKEN") == 1
    assert attrs["x"] == 0.0 and math.copysign(1, attrs["x"]) > 0
    assert attrs["ok"] == "café" and attrs["n"] == 3


def test_name_scrub_error_redact_shadow_secret():
    assert tv.name("svc") == "unknown"
    assert tv.name(SPLIT) == "unknown"
    assert tv.name("ｓｖｃ") == "svc"
    assert tv.name("café 服务") == "café 服务"
    scrubbed = tv.scrub_url(
        f"https://h/{SECRET}?ｔｏｋｅｎ={SECRET}&note={SPLIT}&ok=1")
    assert SECRET not in scrubbed and SPLIT not in scrubbed
    assert "ok=1" in scrubbed
    assert SECRET not in tv.error_text(RuntimeError(f"boom {SECRET}"))
    assert SPLIT not in tv.error_text(RuntimeError(f"boom {SPLIT}"))
    assert tv.error_text(RuntimeError("boom café")) == "boom café"
    redacted = tv.redact_for_repr(
        {"apikey": SECRET, "x": [SPLIT], "Token": "a", "token": "b"})
    assert SECRET not in repr(redacted) and SPLIT not in repr(redacted)
    assert len(redacted) == 3


def test_endpoint_shadow_encoded_noncanonical():
    for bad in ("https://%65xample.com", "https://example.com/%2e%2e",
                "https://ｈｏｓｔ.example", "http://127.1:4317",
                "http://999.1.1.1:4317", "https://example.com:08080",
                "http://010.0.0.1:4317"):
        assert tv.endpoint_or_none(bad) is None, bad
    for ok in ("http://localhost:4317", "https://example.com:4317",
               "127.0.0.1:4317", "https://collector.example/v1/traces"):
        assert tv.endpoint_or_none(ok) == ok, ok


def test_evil_hooks_giant_future_negative_zero():
    class EvilStr(str):
        def strip(self):
            raise RuntimeError("evil")

    class EvilDict(dict):
        def items(self):
            raise RuntimeError("evil")

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("evil")

    class EvilInt(int):
        def __float__(self):
            raise RuntimeError("evil")

    class EvilExc(Exception):
        def __str__(self):
            raise RuntimeError("evil")

    assert tv.trace_id_or_none(EvilStr("alice")) is None
    assert tv.attributes(EvilDict(a=1)) == {}
    assert tv.attributes({"x": EvilList([1])}) == {}
    assert tv.redact_for_repr(EvilDict(a=1)) == {}
    assert tr.judged_id_list(EvilList(["a"])) == []
    assert tr.judged_metadata(EvilDict(a=1)) == {}
    assert tv.error_text(EvilExc()) == ""
    assert tr.judged_ratio_or_none(EvilInt(1)) is None
    assert tr.judged_ratio_or_none(10 ** 400) is None
    assert tr.judged_epoch_or_none(10 ** 400) is None
    assert tv.duration_ms_or_none(10 ** 400) is None
    assert tr.judged_epoch_or_none(time.time() + 10 * 365 * 86400) is None
    assert tr.judged_epoch_or_none(123.0) == 123.0
    epoch = tr.judged_epoch_or_none(-0.0)
    assert epoch == 0.0 and math.copysign(1, epoch) > 0
    duration = tv.duration_ms_or_none(-0.0)
    assert duration == 0.0 and math.copysign(1, duration) > 0
