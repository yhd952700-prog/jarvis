"""vision-check-d guards: docs/VISION-CHECK-D-20261228.md"""
from src.common import vision_value as v


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")

    def lower(self, *a):
        raise RuntimeError("hook")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("hook")


class EvilDict(dict):
    def items(self):
        raise RuntimeError("hook")


def test_modality_label_shadow_one_identity():
    assert v.modality_or_none("ｉｍａｇｅ") == "image"
    assert v.modality_or_none("IMAGE") == "image"
    assert v.modality_or_none(EvilStr("image")) is None
    assert v.modality_or_none("imаge") is None  # cyrillic homoglyph
    assert v.label_or_empty("ｃａｔ") == "cat"
    assert v.label_or_empty("café") == "café"
    assert v.label_or_empty("!!!") == ""
    assert v.label_or_empty("a\u202eb") == ""


def test_keywords_shadow_dedup_bounded_exact():
    assert v.keywords_or_empty(["ＣＡＴ", "cat", "café", "!!!"]) == [
        "cat", "café"]
    assert v.keywords_or_empty(EvilList(["cat"])) == []
    assert v.keywords_or_empty([EvilStr("cat"), "dog"]) == ["dog"]
    assert v.keywords_or_empty("ｃａｔ") == ["cat"]


def test_text_bytes_exact_no_bidi():
    assert v.text_or_empty(EvilStr("hi")) == ""
    assert v.text_or_empty("a\u202eb\nc") == "ab\nc"
    assert v.text_or_empty(b"hi") == "hi"
    assert v.bytes_or_none(b"x") == b"x"
    assert v.bytes_or_none(type("E", (bytes,), {})(b"x")) is None


def test_filename_windows_alias_refused():
    assert v.filename_or_default("CON.png", "x.png") == "x.png"
    assert v.filename_or_default("a.png:hidden", "x.png") == "x.png"
    assert v.filename_or_default("dir\\photo.png", "x.png") == "photo.png"
    assert v.filename_or_default("a＼b.png", "x.png") == "b.png"
    assert v.filename_or_default("报告.png", "x.png") == "报告.png"


def test_space_bound_allowed_shadow():
    assert v.space_id_or_empty("ｓｐａｃｅ１") == "space1"
    assert v.space_id_or_empty(5) == "5"
    assert v.space_id_or_empty(True) == ""
    assert v.bound_int_or_none("１００") == 100
    assert v.bound_int_or_none("9" * 5000) is None
    assert v.bound_int_or_none(EvilStr("100")) is None
    assert v.strict_int_or_none(type("E", (int,), {})(3)) is None
    assert v.allowed_formats_judged(["ｐｎｇ"], {"PNG"}) == (
        frozenset({"PNG"}), [])
    assert v.allowed_formats_judged([EvilStr("PNG")], {"PNG"}) == (
        frozenset(), ["<invalid>"])


def test_dict_relations_exact_no_shadow_keys():
    assert v.dict_or_empty(EvilDict(a=1)) == {}
    assert v.dict_or_empty({"a": EvilDict(x=1)}) == {"a": None}
    assert v.dict_or_empty({"ａ": 1, "a": 2}) == {"a": 1}
    assert v.dict_or_empty({"a\u202eb": 1, "ok": -0.0}) == {"ok": 0.0}
    assert v.relations_or_empty(EvilList([{"a": 1}])) == []
    assert v.relations_or_empty([{"a": 1}, EvilDict(b=2)]) == [{"a": 1}]
