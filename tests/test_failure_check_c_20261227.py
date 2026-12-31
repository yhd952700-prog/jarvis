"""failure-check-c guards: shadow/invisible/consistency shapes."""
from src.common.failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_multiline_text_or_empty,
    failure_params_or_none,
    failure_record_rows,
    failure_record_text,
    failure_space_or_none,
    failure_text_or_empty,
    failure_verdict_text,
)

FW = lambda s: "".join(
    chr(0xFF01 + ord(c) - 0x21) if 0x21 <= ord(c) <= 0x7E else c
    for c in s)
SECRET = "sk-|abcdefghijklmnopqrstuvwx"


def test_space_shadow_identity():
    assert failure_space_or_none(FW("global")) == "global"
    assert failure_space_or_none("gl\u043ebal") is None
    assert failure_space_or_none("glo\u3164bal") is None
    assert failure_space_or_none("!!!") is None
    assert failure_space_or_none("caf\u00e9") == "caf\u00e9"
    assert failure_space_or_none("\u4e2d\u6587") == "\u4e2d\u6587"


def test_method_shadow_spelling():
    assert failure_method_or_none(FW("chat"), {"chat"}) == "chat"
    assert failure_method_or_none("ch\u0430t", {"chat"}) is None


def test_text_invisible_and_split_secret():
    assert failure_text_or_empty(SECRET) == ""
    assert failure_text_or_empty("hel\u3164lo") == ""
    assert failure_text_or_empty("hel\u202elo") == ""
    assert failure_text_or_empty(FW("hello")) == "hello"
    assert failure_text_or_empty("caf\u00e9 \u2605") == "caf\u00e9 \u2605"
    assert failure_multiline_text_or_empty(
        "line1\nsk- abcdefghijklmnopqrstuvwx") == ""
    assert failure_multiline_text_or_empty("a\nb") == "a\nb"


def test_error_shadow_fields_and_conflict():
    parts = failure_error_parts(
        {FW("name"): "Boom", FW("message"): "it broke"})
    assert parts["name"] == "Boom"
    assert parts["message"] == "it broke"
    conflict = failure_error_parts(
        {"name": "Real", FW("name"): "Fake", "message": "x"})
    assert conflict["name"] == "Error"


def test_verdict_record_shadow_and_evil():
    assert failure_verdict_text({FW("label"): "retry"}, "label") \
        == "retry"
    assert failure_record_text({FW("name"): "Ada"}, "name") == "Ada"
    assert failure_record_text(
        {"status": FW("failed")}, "status") == "failed"

    class EvilDict(dict):
        def get(self, key, default=None):
            raise AssertionError("evil hook ran")

    assert failure_verdict_text(EvilDict(label="x"), "label") == ""
    assert failure_record_rows([EvilDict(name="x"), {"name": "y"}]) \
        == [{"name": "y"}]


def test_params_split_secret_and_rows_bounded():
    cleaned = failure_params_or_none(
        {"note": SECRET, "ok": "fine", "nested": {"v": SECRET}})
    assert cleaned == {"ok": "fine", "nested": {}}
    assert len(failure_record_rows([{"a": 1}] * 200000)) <= 10000
