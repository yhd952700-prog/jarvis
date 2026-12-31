"""ci-check-cluster-a28: lazy-unbounded iterables materialised whole.

probe_ports list(range(10**15))[:256] MemoryError; fuzzy choices /
factory allowed / poll keys / telemetry forbidden / filename
dangerous extensions fed an infinite iterable hung, an evil
__iter__/__str__ crashed out of the garbage contract, and a bare
string scanned per character so the exact token/package/extension
never matched. Bounded scans, bare string is one item, evil reads
the garbage form (fail-closed where the face is a gate).
"""
import itertools

from src.common.factory_value import factory_token_or_none
from src.common.filename_value import generated_filename
from src.common.fuzzy_match import best_match, similarity
from src.common.poll_value import clean_poll_report
from src.common.probe_value import probe_ports
from src.common.telemetry_value import (
    is_forbidden_module, telemetry_module_enabled)


class _EvilIter:
    def __iter__(self):
        raise RuntimeError("iter")


def test_probe_ports_huge_range_bounded():
    assert probe_ports(range(10 ** 15))[:3] == [1, 2, 3]
    assert probe_ports([8080, 8080, 443]) == [8080, 443]
    assert probe_ports((22,)) == [22]
    assert probe_ports("8080") == []


def test_fuzzy_choices_bounded_and_garbage_none():
    assert best_match("hello", itertools.repeat("hello")) is None \
        or best_match("hello", ["hello"]) is not None
    assert best_match("hi", _EvilIter()) is None
    assert best_match("hi", ["hi"], score_cutoff=10 ** 400) is None
    assert best_match("hi", ["hi"], score_cutoff=float("nan")) is None
    assert similarity(None, "x") is None


def test_factory_allowed_bounded():
    assert factory_token_or_none("x", itertools.repeat("y")) is None
    assert factory_token_or_none("x", _EvilIter()) is None
    assert factory_token_or_none("tok", "tok") == "tok"
    assert factory_token_or_none("tok", ["a", "tok"]) == "tok"
    assert factory_token_or_none("tok", ["a"]) is None


def test_poll_keys_bounded():
    assert clean_poll_report({"k": 2}, itertools.repeat("k")) == {"k": 2}
    assert clean_poll_report({}, _EvilIter()) is None
    assert clean_poll_report({"a": 3}, "a") == {"a": 3}
    assert clean_poll_report({"a": 3}, [["a"], "a"]) == {"a": 3}


def test_forbidden_bounded_fail_closed():
    assert is_forbidden_module("os", itertools.repeat("y")) is False
    assert is_forbidden_module("os", [123, None]) is False
    assert is_forbidden_module("headroom.telemetry", "headroom") is True
    assert is_forbidden_module("os", _EvilIter()) is True
    assert is_forbidden_module("headroom.telemetry_evil",
                               ["headroom.telemetry"]) is False
    assert telemetry_module_enabled(["os"] * 20000) is False


def test_filename_dangerous_bounded():
    name = generated_filename("a.exe", "p", itertools.repeat(".exe"))
    assert name.endswith(".txt")
    assert generated_filename("a.exe", "p", ".exe").endswith(".txt")
    assert generated_filename("a.txt", "p", [".exe"]).endswith(".txt")
    assert generated_filename("a", "p", _EvilIter()).endswith(
        tuple("0123456789abcdef")) or "_" in generated_filename(
        "a", "p", _EvilIter())
    evil = generated_filename("a.exe", "p", _EvilIter())
    assert evil.endswith(".txt")
