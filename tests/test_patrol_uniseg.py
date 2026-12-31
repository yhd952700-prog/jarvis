from src.common.grapheme_text import (
    grapheme_count,
    grapheme_slice,
    grapheme_split,
)


def test_user_perceived_characters():
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467\u200d\U0001f466"
    flag = "\U0001f1e8\U0001f1f3"
    accented = "e\u0301"
    text = family + flag + accented + "x"
    assert grapheme_count(text) == 4
    assert grapheme_split(text) == [family, flag, accented, "x"]
    assert grapheme_slice(text, 1, 3) == flag + accented
    assert grapheme_count("") == 0
    assert grapheme_split("") == []
    # Regional-indicator pair after a line break stays one flag.
    assert grapheme_split("\r\n" + flag) == ["\r\n", flag]


def test_slice_bounds():
    assert grapheme_slice("abcdef", 0, 6) == "abcdef"
    assert grapheme_slice("abcdef", 2) == "cdef"
    assert grapheme_slice("abcdef", None, 2) == "ab"
    assert grapheme_slice("abcdef", 10, 20) == ""
    assert grapheme_slice("abcdef", 3, 1) == ""


def test_fail_closed():
    assert grapheme_count(None) is None
    assert grapheme_count(123) is None
    assert grapheme_split(b"abc") is None
    assert grapheme_slice("abc", -1) is None
    assert grapheme_slice("abc", True) is None
    assert grapheme_slice("abc", 0, "2") is None
    assert grapheme_count("a" * 100001) is None
