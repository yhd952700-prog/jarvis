"""ci-other-cluster-b8 guard: numeric fact faces exact + bounded.

usage_grouping / search_fusion / ops_console _fact faces still used
isinstance, so evil int/str/bytes subclass hooks crashed the fact
extraction and giant int/string payloads crossed IPC unbounded,
while dashboard/push faces were already exact + bounded. The six
copied _decimal_of_int helpers now delegate to the money_amount
sole authority.
"""
from __future__ import annotations

import ast
import pathlib


class _EvilInt(int):
    def __eq__(self, other):
        raise RuntimeError("hook")

    def __bool__(self):
        raise RuntimeError("hook")


class _EvilStr(str):
    def __bool__(self):
        raise RuntimeError("hook")


class _EvilBytes(bytes):
    def __bool__(self):
        raise RuntimeError("hook")


class _EvilFloat(float):
    def __eq__(self, other):
        raise RuntimeError("hook")


def _faces():
    from src.ai.ops_console import _overview_fact
    from src.dual_engine.search_fusion import _fact as search_fact
    from src.dual_engine.usage_grouping import _fact as usage_fact

    return (usage_fact, search_fact, _overview_fact)


def test_fact_faces_exact_and_bounded():
    for fact in _faces():
        for evil in (_EvilInt(3), _EvilStr("x"), _EvilBytes(b"x"),
                     _EvilFloat(1.5), 10 ** 5000, "x" * 100000,
                     b"x" * 100000):
            assert fact(evil)["kind"] == "other", (fact, type(evil))
        assert fact(3) == {"kind": "int", "value": "3", "truthy": True}
        assert fact(0) == {"kind": "int", "value": "0", "truthy": False}
        assert fact(-7)["value"] == "-7"
        assert fact(1.5)["kind"] == "float"
        assert fact("ok")["kind"] == "string"
        assert fact(b"ok")["kind"] == "bytes"
        assert fact(True)["kind"] == "bool"
        assert fact(None)["kind"] == "null"
        assert fact([]) == {"kind": "other", "value": None,
                             "truthy": False}
        assert fact([1])["truthy"] is True


def test_width_fact_exact_and_bounded():
    from src.integrations.rakazo.layout_ratios import _width_fact

    assert _width_fact(800) == {"kind": "int", "value": "800"}
    assert _width_fact(_EvilInt(800)) == {"kind": "other"}
    assert _width_fact(10 ** 5000) == {"kind": "other"}
    assert _width_fact(True) == {"kind": "other"}
    assert _width_fact(None) == {"kind": "none"}


def test_decimal_of_int_single_authority():
    from src.common.money_amount import decimal_of_int

    root = pathlib.Path(__file__).resolve().parents[1]
    copies = []
    for path in (root / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(errors="ignore"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in (
                    "_decimal_of_int", "_overview_decimal_of_int"):
                copies.append(str(path.relative_to(root)))
    assert copies == [], copies
    assert decimal_of_int(0) == "0"
    assert decimal_of_int(-12345678901234567890) == \
        "-12345678901234567890"
