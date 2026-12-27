"""caption-check 20261227: caption residual shapes fail-closed."""
import pytest

from src.common.excerpt_value import rendered_text
from src.common.social_value import soc_text_or_raise
from src.common.subtitle_value import subtitle_text_or_raise
from src.common.wordpress_value import wp_optional_text_or_raise


class _EvilStr(str):
    def strip(self, *args):
        raise RuntimeError("secret-strip")


class _EvilEq:
    def __eq__(self, other):
        return True


class _EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError("secret-get")


def test_ig_caption_exact_text_and_line_separators():
    with pytest.raises(ValueError):
        soc_text_or_raise(_EvilStr("hi"), "caption", allow_empty=True)
    with pytest.raises(ValueError):
        soc_text_or_raise(_EvilEq(), "caption", allow_empty=True)
    with pytest.raises(ValueError):
        soc_text_or_raise("a\u2028b", "caption", allow_empty=True)
    assert soc_text_or_raise("", "caption", allow_empty=True) == ""
    assert soc_text_or_raise("hi\nthere", "caption",
                             allow_empty=True) == "hi\nthere"


def test_wp_caption_write_bidi_and_exact_text():
    with pytest.raises(ValueError):
        wp_optional_text_or_raise(_EvilStr("hi"), "caption",
                                  100000, multiline=True)
    with pytest.raises(ValueError):
        wp_optional_text_or_raise(_EvilEq(), "caption",
                                  100000, multiline=True)
    with pytest.raises(ValueError):
        wp_optional_text_or_raise("a\u202eb", "caption",
                                  100000, multiline=True)
    with pytest.raises(ValueError):
        wp_optional_text_or_raise("a\u2028b", "caption",
                                  100000, multiline=True)
    # ZWJ emoji sequence stays legitimate caption text.
    assert wp_optional_text_or_raise(
        "a \U0001f468\u200d\U0001f469", "caption",
        100000, multiline=True).startswith("a ")


def test_wp_caption_read_plain_bounded_no_spoof():
    assert rendered_text(_EvilDict(rendered="x")) == ""
    assert rendered_text(_EvilStr("hi")) == ""
    assert rendered_text({"rendered": "x" * 2_000_000}) == ""
    assert rendered_text({"rendered": "a\ud800b"}) == ""
    assert rendered_text({"rendered": "a\u202e\u0085b"}) == ""
    assert rendered_text({"rendered": "<p>hi</p>"}) == "<p>hi</p>"
    assert rendered_text("bare") == "bare"


def test_subtitle_caption_c1_cf_separators_nested_ass():
    assert subtitle_text_or_raise("a\u0085\u009bb") == "a  b"
    assert subtitle_text_or_raise("a\u061c\u2060\u200bb") == "ab"
    assert subtitle_text_or_raise("a\u2028b\u2029c") == "a\nb\nc"
    assert subtitle_text_or_raise(r"{\an8{\pos(1,2)}}hi") == "hi"
    # ZWJ kept, tab kept.
    assert "\u200d" in subtitle_text_or_raise(
        "\U0001f468\u200d\U0001f469")
