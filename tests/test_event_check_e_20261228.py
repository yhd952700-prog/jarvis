"""event-check-e guards: shadow/invisible event identity residual."""
from enum import Enum

from src.common.event_value import (
    attribution_id, cursor_seq, event_label, frame_event_name,
    metadata_or_empty, pin_key, priority_or_normal, scope_or_closed,
    subscription_scope,
)


def test_shadow_label_one_identity():
    assert event_label("ａｄｍｉｎ") == "admin"
    assert event_label("a\u00a0b") == "a b"
    assert event_label("a  b") == "a b"
    assert event_label("café") == "café"
    assert event_label("★") == "★"
    assert event_label("task.done") == "task.done"


def test_invisible_homoglyph_reserved_refuse():
    assert event_label("a\u202eb") is None
    assert event_label("a\u200bb") is None
    assert event_label("!!!") is None
    assert event_label("sk-abcdefghij klmnopqrstuvwx") is None
    assert attribution_id("аdmin") is None  # cyrillic a
    assert attribution_id("global_legacy") is None
    assert attribution_id("__unassigned__") is None
    assert attribution_id("role:admin") is None
    assert attribution_id("ｓｐａｃｅ-1") == "space-1"


def test_shadow_scope_priority_read_true_evil_safe():
    assert scope_or_closed("Ｌ0") == "L0"
    assert scope_or_closed("l0") == "L0"
    assert subscription_scope("Ｌ3") == "L3"
    assert priority_or_normal("ＨＩＧＨ") == "high"
    assert priority_or_normal("HIGH") == "high"
    assert scope_or_closed("banana") == "L7"
    assert priority_or_normal("banana") == "normal"

    class Evil:
        @property
        def value(self):
            raise RuntimeError("hook")
    assert scope_or_closed(Evil()) == "L7"
    assert priority_or_normal(Evil()) == "normal"

    class Scope(str, Enum):
        L2 = "L2"
    assert scope_or_closed(Scope.L2) == "L2"

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError("hook")
    assert event_label(EvilStr("x")) is None


def test_frame_pin_cursor_canonical():
    assert frame_event_name("ｔａｓｋ．ｄｏｎｅ") == "task.done"
    assert pin_key("ａ\x00ｂ") == "a\x00b"
    assert pin_key("a\u202e\x00b") is None
    assert cursor_seq("stream", "ｓｔｒｅａｍ:5") == 5
    assert cursor_seq("ｓｔｒｅａｍ", "stream:5") == 5
    assert cursor_seq("stream", "other:5") is None


def test_metadata_shadow_keys():
    out = metadata_or_empty({
        "ａpi_key": "whatever", "api_key": "x",
        "ｎｏｔｅ": "hello", "note": "dup",
        "ok": "fine", "split": "sk-abcdefghij klmnopqrstuvwx",
    })
    assert "api_key" not in out
    assert "note" not in out  # canonical duplicate conflict
    assert out.get("ok") == "fine"
    assert "split" not in out
    assert metadata_or_empty("nope") == {}
