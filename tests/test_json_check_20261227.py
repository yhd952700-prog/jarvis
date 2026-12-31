"""json-check 20261227 guards: json_codec residual surfaces.

Probe-proved defects: loads_or promised never-raise but an evil
str __eq__ crashed it echoing secret; json_safe_inputs rode
secret-named keys plaintext into task snapshots (disk + frontend),
crashed on evil __str__ hooks in its fallback, kept NaN and
unbounded/deep values; deep_merge crashed on garbage/evil-nested
config, aliased base/override containers (caller mutation poisoned
the other side) and RecursionError on deep/cyclic YAML-anchor
shapes; merge_known_fields mutated the caller's empty template,
aliased raw nested values, crashed on evil dict hooks and returned
garbage non-dict templates.  Documented codec semantics stay:
NaN/Infinity legacy literals load, dumps writes null, extended
types degrade, deep_merge override wins, known fields only.
"""
from __future__ import annotations

import datetime
import decimal
import enum
import math
import pathlib
import uuid

from src.common.json_codec import (
    deep_merge,
    dumps_json,
    json_safe_inputs,
    loads_or,
    merge_known_fields,
)

SECRET = "SECRETXYZ-json-check"


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError(SECRET)

    __hash__ = str.__hash__


class EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)

    def __iter__(self):
        raise RuntimeError(SECRET)

    def __contains__(self, key):
        raise RuntimeError(SECRET)

    def __getitem__(self, key):
        raise RuntimeError(SECRET)


class EvilObj:
    def __str__(self):
        raise RuntimeError(SECRET)

    def __repr__(self):
        return f"Evil({SECRET})"


def test_loads_or_never_raises_evil_or_garbage():
    assert loads_or(EvilStr('{"a": 1}'), {}) == {"a": 1}
    assert loads_or({"api_key": SECRET}, {"d": 1}) == {"d": 1}
    assert loads_or(object(), "fb") == "fb"
    assert loads_or("", []) == []
    assert loads_or(None, {"d": 1}) == {"d": 1}
    assert loads_or(b"[1, 2]", None) == [1, 2]
    # documented legacy literal compatibility stays
    assert math.isnan(loads_or("NaN", None))


def test_json_safe_inputs_masks_secret_keys_any_depth():
    out = json_safe_inputs({
        "api_key": SECRET,
        "nested": {"token": SECRET, "ok": 1},
        "rows": [{"password": SECRET}, {"name": "n"}],
        "monkey": "banana",
        "api_key_id": "id-1",
    })
    assert SECRET not in repr(out)
    assert out["nested"] == {"token": "[REDACTED]", "ok": 1}
    assert out["rows"][1] == {"name": "n"}
    assert out["monkey"] == "banana"
    assert out["api_key_id"] == "id-1"


def test_json_safe_inputs_evil_hooks_degrade_neutral():
    out = json_safe_inputs({"x": EvilObj(), "y": 2})
    assert isinstance(out["x"], str) and SECRET not in out["x"]
    assert out["y"] == 2
    circular: dict = {}
    circular["self"] = circular
    out = json_safe_inputs({"c": circular, "x": EvilObj(), "y": 2})
    assert isinstance(out["c"]["self"], str)
    assert SECRET not in repr(out)
    out = json_safe_inputs(EvilDict(a=1, api_key=SECRET))
    assert out == {"a": 1, "api_key": "[REDACTED]"}
    assert json_safe_inputs({(SECRET,): 1, "ok": 2}) == {"ok": 2}
    assert json_safe_inputs("not dict") == {}
    assert json_safe_inputs(None) == {}


def test_json_safe_inputs_bounded_finite_extended_kept():
    out = json_safe_inputs({"x": float("nan"), "y": float("inf")})
    assert isinstance(out["x"], str) and isinstance(out["y"], str)
    deep: list = []
    cur = deep
    for _ in range(500):
        nxt: list = []
        cur.append(nxt)
        cur = nxt
    out = json_safe_inputs({"x": deep, "big": "z" * 2_000_000})
    assert len(repr(out)) < 1_100_000

    class Colour(enum.Enum):
        RED = 1

    out = json_safe_inputs({
        "d": datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc),
        "p": pathlib.Path("/tmp/x"),
        "dec": decimal.Decimal("1.5"),
        "u": uuid.UUID(int=1),
        "t": (1, 2),
        "e": Colour.RED,
        "b": b"x",
        "s": {2, 1},
    })
    assert out["p"] == "/tmp/x"
    assert out["dec"] == "1.5"
    assert out["t"] == [1, 2]
    assert out["e"] == 1
    assert out["b"] == "x"
    assert sorted(out["s"]) == [1, 2]
    assert dumps_json(out)


def test_deep_merge_garbage_evil_no_alias():
    base = {"a": {"x": 1}, "keep": [1]}
    override = {"a": {"y": [2]}, "c": 4}
    merged = deep_merge(base, override)
    assert merged == {"a": {"x": 1, "y": [2]}, "keep": [1], "c": 4}
    merged["a"]["x"] = 99
    merged["keep"].append(9)
    merged["a"]["y"].append(9)
    assert base == {"a": {"x": 1}, "keep": [1]}
    assert override == {"a": {"y": [2]}, "c": 4}
    assert deep_merge({"a": 1}, None) == {"a": 1}
    assert deep_merge({"a": 1}, "junk") == {"a": 1}
    assert deep_merge("junk", {"a": 1}) == {"a": 1}
    assert deep_merge({"a": {"x": 1}}, {"a": EvilDict(y=2)}) == {
        "a": {"x": 1, "y": 2}}
    assert deep_merge(EvilDict(a=1), {"b": 2}) == {"a": 1, "b": 2}
    assert deep_merge({"a": {"x": 1}}, {"a": 5}) == {"a": 5}


def test_deep_merge_deep_and_cyclic_no_recursion_crash():
    def nest(n):
        root: dict = {}
        cur = root
        for _ in range(n):
            cur["a"] = {}
            cur = cur["a"]
        return root

    merged = deep_merge(nest(3000), nest(3000))
    assert isinstance(merged, dict)
    c1: dict = {}
    c1["a"] = c1
    c2: dict = {}
    c2["a"] = c2
    merged = deep_merge(c1, c2)
    assert isinstance(merged, dict)
    assert SECRET not in repr(merged)[:200]


def test_merge_known_fields_fresh_copy_evil_garbage():
    empty = {"a": 0, "b": ""}
    raw = {"a": {"nested": [1]}, "zzz": SECRET}
    rec = merge_known_fields(raw, empty)
    assert rec == {"a": {"nested": [1]}, "b": ""}
    assert empty == {"a": 0, "b": ""}
    rec["a"]["nested"].append(2)
    assert raw == {"a": {"nested": [1]}, "zzz": SECRET}
    assert merge_known_fields(None, dict(empty)) == empty
    assert merge_known_fields("junk", dict(empty)) == empty
    assert merge_known_fields({"a": 9}, "junk") == {}
    assert merge_known_fields(EvilDict(a=1), {"a": 0}) == {"a": 1}
    assert merge_known_fields({"a": 1}, EvilDict(a=0)) == {"a": 1}
