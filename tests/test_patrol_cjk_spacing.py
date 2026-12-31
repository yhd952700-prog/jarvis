"""Patrol takeover97: pangu CJK spacing single-exit guard."""
from src.common.cjk_spacing import has_proper_spacing, space_cjk_text


def test_space_cjk_text_known_cases():
    assert space_cjk_text("中文abc中文123") == "中文 abc 中文 123"
    assert space_cjk_text("使用Python写代码") == "使用 Python 写代码"
    assert space_cjk_text("价格是100元") == "价格是 100 元"
    assert space_cjk_text("hello世界") == "hello 世界"
    assert space_cjk_text("") == ""


def test_has_proper_spacing():
    assert has_proper_spacing("中文 abc") is True
    assert has_proper_spacing("中文abc") is False
    assert has_proper_spacing("") is True


def test_garbage_fail_closed():
    assert space_cjk_text(None) is None
    assert space_cjk_text(123) is None
    assert space_cjk_text(True) is None
    assert has_proper_spacing(None) is None
    assert has_proper_spacing(123) is None
