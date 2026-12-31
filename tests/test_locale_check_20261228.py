"""locale-check 2026-12-28: shadow/invisible locale shapes.

Evil str subclass hooks forged ui/tag judgements; fullwidth
spellings read garbage while currency (same authority) already
canonicalized them -- one identity per locale code.
"""
from src.common.locale_value import (
    language_tag_or_none, stt_language_or_default,
    ui_language_or_default, ui_language_or_none)


class _Evil(str):
    def strip(self, *a):
        raise AssertionError("hook ran")

    def lower(self):
        raise AssertionError("hook ran")


def test_evil_subclass_hooks_never_run():
    assert ui_language_or_none(_Evil("en")) is None
    assert ui_language_or_default(_Evil("en")) == "zh"
    assert language_tag_or_none(_Evil("en")) is None
    assert stt_language_or_default(_Evil("en")) == "zh"


def test_fullwidth_shadow_one_identity():
    assert ui_language_or_none("ｅｎ") == "en"
    assert ui_language_or_default("ｅｎ") == "en"
    assert language_tag_or_none("ｚｈ－ＣＮ") == "zh-CN"
    assert stt_language_or_default("ｅｎ") == "en"


def test_invisible_and_homoglyph_refuse():
    assert ui_language_or_none("e\u200bn") is None
    assert language_tag_or_none("zh\u202e-CN") is None
    assert language_tag_or_none("z\u04bb") is None


def test_normal_forms_kept():
    assert ui_language_or_none(" EN ") == "en"
    assert language_tag_or_none("zh_hans_cn") == "zh-Hans-CN"
    assert language_tag_or_none("es-419") == "es-419"
    assert stt_language_or_default("ja") == "ja"
