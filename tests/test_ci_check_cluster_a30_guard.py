"""check a30: 1e999 overflow must not slip past strict JSON faces.

parse_constant only refuses NaN/Infinity literals; an overflowing
float (1e999 -> inf) rides parse_float.  25 strict loaders in
src/common paired the former without the latter, so judged faces
that document "NaN/Infinity rejected" returned inf values
(argument/relay/release/upgrade/market proven).  Deliberate
exceptions stay: console state_data_or_none (legacy poisoned
fields judged per-field), goal dag_state_loads, json_codec
loads_json authority, failover latency_rank inf sentinel.
"""
import ast
import pathlib

import pytest

from src.common.argument_value import strict_tool_call_object_or_none
from src.common.json_codec import (finite_parse_float,
                                   finite_parse_float_or_none)
from src.common.market_value import share_manifest
from src.common.relay_value import judged_json_loads
from src.common.release_value import judged_record_json
from src.common.upgrade_value import parse_bounded_json, parse_marker_json

_COMMON = pathlib.Path(__file__).resolve().parent.parent / "src" / "common"
# console_value: legacy stored NaN/overflow fields are judged
# per-field by design (see state_data_or_none docstring).
_DELIBERATE = {"console_value.py"}


def test_parse_constant_always_paired_with_parse_float():
    offenders = []
    for path in sorted(_COMMON.glob("*.py")):
        if path.name in _DELIBERATE:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (isinstance(func, ast.Attribute)
                    and func.attr == "loads"):
                continue
            keywords = {kw.arg for kw in node.keywords}
            if "parse_constant" in keywords \
                    and "parse_float" not in keywords:
                offenders.append(f"{path.name}:{node.lineno}")
    assert offenders == []


def test_finite_parse_float_authority():
    assert finite_parse_float("1.5") == 1.5
    assert finite_parse_float("-0.0") == 0.0
    with pytest.raises(ValueError):
        finite_parse_float("1e999")
    assert finite_parse_float_or_none("2.5") == 2.5
    assert finite_parse_float_or_none("-1e999") is None


def test_overflow_refused_not_inf():
    assert strict_tool_call_object_or_none('{"a": 1e999}') is None
    assert strict_tool_call_object_or_none('{"a": 1.5}') == {"a": 1.5}
    assert judged_json_loads('{"a": 1e999}') == (True, {"a": None})
    assert judged_json_loads('{"a": NaN}') == (True, {"a": None})
    assert judged_json_loads('{"a": 1.5}') == (True, {"a": 1.5})
    assert judged_record_json('{"a": 1e999}') is None
    assert judged_record_json('{"a": NaN}') is None
    assert judged_record_json('{"a": 1.5}') == {"a": 1.5}
    assert parse_marker_json('{"a": 1e999}') is None
    assert parse_bounded_json('{"a": -1e999}', 1024) is None
    assert parse_bounded_json('{"a": 1.5}', 1024) == {"a": 1.5}
    assert share_manifest(b'{"a": 1e999}') is None
    assert share_manifest(b'{"a": 1.5}') == {"a": 1.5}
