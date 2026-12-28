from enum import Enum
import pytest
from src.common import router_value as r

class T(Enum):
    FAST = "fast"

class EvilStr(str):
    def strip(self, *a): raise RuntimeError("hook")
    def lower(self, *a): raise RuntimeError("hook")

class EvilInt(int):
    def __le__(self, o): raise RuntimeError("hook")

def test_shadow_task_enum_grade_scope():
    assert r.task_key("ｃｈａｔ") == "chat"
    assert r.task_key("ＣＨＡＴ") == "chat"
    assert r.enum_member("ｆａｓｔ", T, "t") is T.FAST
    assert r.grade("ｌｉｇｈｔ") == "light"
    assert r.scope_or_none("Ｌ0") == "L0"
    assert r.scope_or_none("l0") is None

def test_sensitive_shadow_fail_closed():
    assert r.sensitivity_mark("ｈｉｇｈ") is True
    assert r.sensitivity_mark("high\u200b") is True
    assert r.sensitivity_from_mapping({"ｓensitivity": "high"}) is True
    assert r.sensitivity_mark("public") is False

def test_evil_hooks_not_run():
    with pytest.raises(ValueError):
        r.task_key(EvilStr("chat"))
    with pytest.raises(ValueError):
        r.count(EvilInt(3), "n")
    with pytest.raises(ValueError):
        r.grade(EvilStr("light"))

def test_headers_shadow_conflict_and_message_bidi():
    with pytest.raises(ValueError):
        r.headers({"X-A": "1", "Ｘ-Ａ": "2"})
    assert r.headers({"X-A": "1"}) == {"X-A": "1"}
    assert "\u202e" not in r.message_text("hi\u202eevil")

def test_negative_zero_normalized():
    assert repr(r.savings_or_none(-0.0)) == "0.0"
    assert repr(r.cost(-0.0, "c")) == "0.0"
