"""Profile-check-c 2026-12-27 guards: profile_value residual shapes.

Residual after profile sweep/check/b and context a/b/c: the
sole authority itself accepted secret-shaped profile/registry
text onto display/prompt faces, invisible format chars beyond
the bidi set (ZWSP/soft-hyphen/CGJ/ALM/tag/VS-in-ASCII/Zl/Zp),
evil str/int subclasses (iteration/eq/comparison hooks),
garbage/astronomical caps, unbounded prompt cleaning, mutable
cap tables that widened judgement when tampered, and avatar
URLs for secret/slash bot ids.
"""
from __future__ import annotations

import pytest

from src.common import profile_value as pv

SECRET = "sk-proj-" + "A" * 40


class _EvilStr(str):
    def __iter__(self):
        return iter("admin")

    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("name")


class _EvilInt(int):
    def __eq__(self, other):
        return True

    def __bool__(self):
        return True

    def __le__(self, other):
        raise RuntimeError("hook")

    def __ge__(self, other):
        raise RuntimeError("hook")


def test_secret_and_invisible_text_refused():
    assert pv.profile_or_none("name", SECRET) is None
    assert pv.profile_or_none("job", "key " + SECRET) is None
    assert pv.profile_for_prompt("job", "key " + SECRET) == ""
    assert pv.registry_or_none("model_id", SECRET) is None
    assert pv.registry_or_none("department", SECRET) is None
    for bad in ("ad\u200bmin", "ad\u00admin", "ad\u034fmin",
                "ad\u061cmin", "ad\u180emin", "ad\U000e0041min",
                "a\ufe0fb", "a\u2028b", "a\u2029b", "a\u2060b"):
        assert pv.profile_or_none("name", bad) is None, repr(bad)
        assert "\u200b" not in pv.profile_for_prompt("name", bad)
    # legitimate ZWJ emoji / ZWNJ script text stays
    assert pv.profile_or_none("name", "沉稳 😀") == "沉稳 😀"
    assert pv.profile_or_none("name", "a\u200db") == "a\u200db"
    assert pv.system_prompt_or_none("hi\u200bthere") is None
    assert pv.system_prompt_or_none("line1\nline2") == "line1\nline2"


def test_exact_types_and_judged_caps():
    assert pv.judge_single_line(_EvilStr("x"), 64) is None
    assert pv.single_line_for_prompt(_EvilStr("x"), 64) == ""
    assert pv.judge_single_line("x", "evil") is None
    assert pv.judge_single_line("x", _EvilInt(5)) is None
    assert pv.judge_single_line("x" * 1000, 10 ** 18) is None
    assert pv.judge_single_line(" " * 200000 + "x", 64) is None
    assert pv.judge_single_line(" ok ", 64) == "ok"
    assert pv.profile_flag_or_none(_EvilInt(999)) is None
    assert pv.profile_flag_or_none(1) is True
    assert pv.profile_flag_or_none("false") is None
    assert pv.order_index_or_none(_EvilInt(5)) is None
    assert pv.order_index_or_none(5) == 5
    assert type(pv.order_index_or_none(5)) is int
    with pytest.raises(KeyError) as exc:
        pv.profile_or_none(SECRET, "x")
    assert SECRET not in str(exc.value)
    with pytest.raises(KeyError):
        pv.profile_or_none(_EvilStr("bogus"), "x")
    assert pv.profile_or_empty(SECRET, "x") == ""
    assert pv.profile_for_prompt(SECRET, "x") == ""


def test_prompt_cleaning_bounded_and_caps_immutable():
    assert pv.single_line_for_prompt("x " * 100000, 64) == " ".join(
        ["x"] * 32)
    assert pv.single_line_for_prompt(" " * 200000 + "hello", 64) == ""
    assert pv.system_prompt_or_none(" " * 200000 + "x") is None
    with pytest.raises(TypeError):
        pv.PROFILE_CAPS["name"] = 100000  # type: ignore[index]
    assert pv.profile_or_none("name", "x" * 5000) is None
    assert pv.PROFILE_CAPS["name"] == 64


def test_avatar_url_exact_bot_path_only():
    good = "/v1/workbench/bots/bot-1/avatar"
    assert pv.avatar_url_or_empty(good, "bot-1") == good
    assert pv.avatar_url_or_empty(good) == good
    assert pv.avatar_url_or_empty(_EvilStr("/evil"), "bot-1") == ""
    assert pv.avatar_url_or_empty(
        f"/v1/workbench/bots/{SECRET}/avatar") == ""
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/a/b/avatar", "a/b") == ""
    assert pv.avatar_url_or_empty(
        "/v1/workbench/bots/" + "a" * 200000 + "/avatar") == ""
    assert pv.avatar_url_or_empty(good, _EvilStr("bot-1")) == ""
    assert pv.avatar_url_or_empty(good, "other") == ""
