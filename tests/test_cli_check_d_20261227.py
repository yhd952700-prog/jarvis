"""cli-check-d: cli_value exact shapes, hooks never run, no credential URL."""
import pytest

from src.common import cli_value as c

SECRET = "SECRETXYZ"


class EvilStr(str):
    def strip(self, *a, **k):
        raise RuntimeError(SECRET)

    def encode(self, *a, **k):
        raise RuntimeError(SECRET)


class EvilList(list):
    def __iter__(self):
        raise RuntimeError(SECRET)

    def __len__(self):
        raise RuntimeError(SECRET)


class EvilDict(dict):
    def __iter__(self):
        raise RuntimeError(SECRET)


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError(SECRET)


def test_evil_str_rejected_without_hook():
    for fn in (
        lambda: c.argv_or_raise([EvilStr("x")]),
        lambda: c.text_or_raise(EvilStr("x"), "f"),
        lambda: c.token_or_raise(EvilStr("abc")),
        lambda: c.gateway_url_or_raise(EvilStr("http://x")),
        lambda: c.db_path_or_raise(EvilStr("/tmp/x.db")),
    ):
        with pytest.raises(ValueError) as exc:
            fn()
        assert SECRET not in str(exc.value)
    assert c.command_label(EvilStr("x")) == "<invalid>"
    assert c.argv_text_or_none(EvilStr("x")) is None


def test_evil_containers_rejected_without_hook():
    for fn in (
        lambda: c.argv_or_raise(EvilList(["x"])),
        lambda: c.text_list_or_raise(EvilList(["x"]), "f"),
        lambda: c.dict_or_raise(EvilDict(a=1), "f"),
    ):
        with pytest.raises(ValueError):
            fn()
    assert c.argv_items_or_none(EvilList(["x"])) is None


def test_evil_numbers_rejected():
    with pytest.raises(ValueError):
        c.int_or_raise(EvilInt(5), "f", minimum=1)
    with pytest.raises(ValueError):
        c.finite_number_or_raise(EvilInt(5), "f")
    assert c.int_or_raise(5, "f", minimum=1) == 5
    assert c.finite_number_or_raise(5, "f") == 5.0


def test_gateway_url_no_credentials_or_fragment():
    for bad in (
        "http://user:pass@127.0.0.1:8080",
        "http://127.0.0.1:8080/#frag",
        "http://127.0.0.1:8080/?token=x",
        "http://127.0.0.1:99999",
    ):
        with pytest.raises(ValueError):
            c.gateway_url_or_raise(bad)
    assert c.gateway_url_or_raise("http://127.0.0.1:8080/") == "http://127.0.0.1:8080"


def test_namespace_evil_rejected():
    class N:
        @property
        def __dict__(self):
            raise RuntimeError(SECRET)

    with pytest.raises(ValueError) as exc:
        c.namespace_or_raise(N())
    assert SECRET not in str(exc.value)
    import argparse

    ns = argparse.Namespace(a=1)
    assert c.namespace_or_raise(ns) is ns


def test_legit_shapes_still_pass():
    assert c.argv_or_raise(["a", ""]) == ["a", ""]
    assert c.argv_or_raise(None) is None
    assert c.text_list_or_raise(["a"], "f") == ["a"]
    assert c.dict_or_raise({"a": 1}, "f") == {"a": 1}
    assert c.token_or_raise("abc") == "abc"
    assert c.argv_items_or_none(["a"]) == ["a"]
    from pathlib import Path

    assert c.path_text_or_raise(Path("/tmp/x"), "f") == "/tmp/x"
    with pytest.raises(ValueError):
        c.enum_or_raise(1, "f", "notatype")
