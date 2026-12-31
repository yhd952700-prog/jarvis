"""image-check-b 20261228: shadow/invisible image identity."""
from pathlib import Path

from src.common.image_value import (
    image_int, image_kind, image_path, image_prompt, image_token)


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")

    def lower(self, *a):
        raise RuntimeError("hook")


class EvilInt(int):
    def __abs__(self):
        raise RuntimeError("hook")


def test_kind_token_shadow_one_spelling():
    assert image_kind("ｐｎｇ") == "png"
    assert image_kind(" PNG ") == "png"
    assert image_token("ａｕｔｏ") == "auto"
    assert image_kind("ｐｎｇ／evil") is None
    assert image_kind(EvilStr("png")) is None
    assert image_token(EvilStr("auto")) is None


def test_prompt_invisible_stripped_evil_refused():
    assert image_prompt("cat\u202eevil") == "catevil"
    assert image_prompt("ca\u200bt") == "cat"
    assert image_prompt("a\nb\tc") == "a\nb\tc"
    assert image_prompt("café ★") == "café ★"
    assert image_prompt(EvilStr("cat")) is None


def test_int_evil_refused_shadow_digits_keep():
    assert image_int(EvilInt(5)) is None
    assert image_int("１０２４") == 1024
    assert image_int(EvilStr("1024")) is None
    assert image_int(-0.0) == 0


def test_path_windows_alias_refused():
    assert image_path("CON.png") is None
    assert image_path("a.png:evil") is None
    assert image_path("dir／CON.png") is None
    assert image_path("a.png ") is None
    assert image_path("dir/报告.png") == Path("dir/报告.png")
    assert image_path(EvilStr("a.png")) is None
