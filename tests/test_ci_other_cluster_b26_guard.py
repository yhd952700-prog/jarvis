"""Caller-pattern faces gated by catastrophic judgement (b26).

b22-b25 gated schema + regex plugin; csv regex operator, yaml/json
schema pattern, input sanitizer pattern and llm_eval regex still
fed caller patterns straight to re, hanging on (a+)+$ near-miss.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))
_cached = sys.modules.get("plugins")
if _cached is not None and not str(
        getattr(_cached, "__file__", "")).startswith(str(ROOT)):
    for _name in [n for n in sys.modules
                  if n == "plugins" or n.startswith("plugins.")]:
        del sys.modules[_name]

EVIL = r"(a+)+$"
NEAR = "a" * 28 + "b"


def test_csv_regex_operator_gated():
    from plugins.csv.csv_plugin import CsvPlugin

    plugin = object.__new__(CsvPlugin)
    cond = {"column": "x", "operator": "regex", "value": EVIL}
    assert plugin._matches_condition({"x": NEAR}, cond) is False
    cond["value"] = r"^a+$"
    assert plugin._matches_condition({"x": "aaa"}, cond) is True
    cond["value"] = "("
    assert plugin._matches_condition({"x": "aaa"}, cond) is False


def test_yaml_json_schema_pattern_gated():
    from plugins.json.json_tool_plugin import JsonToolPlugin
    from plugins.yaml.yaml_plugin import YamlPlugin

    errors = []
    object.__new__(YamlPlugin)._validate_string(
        NEAR, {"pattern": EVIL}, "p", errors)
    assert errors and "invalid pattern" in errors[0]
    errors = []
    object.__new__(YamlPlugin)._validate_string(
        "aaa", {"pattern": r"^a+$"}, "p", errors)
    assert errors == []

    errors = []
    object.__new__(JsonToolPlugin)._validate_schema(
        NEAR, {"type": "string", "pattern": EVIL}, "p", errors)
    assert errors and "invalid pattern" in errors[0]
    errors = []
    object.__new__(JsonToolPlugin)._validate_schema(
        "aaa", {"type": "string", "pattern": r"^a+$"}, "p", errors)
    assert errors == []


def test_sanitizer_and_llm_eval_gated():
    import pytest

    from src.evaluation.llm_eval import _construct_metric
    from src.security.input_sanitizer import InputValidator

    result = InputValidator().validate_string(NEAR, pattern=EVIL)
    assert not result.is_valid
    assert InputValidator().validate_string(
        "aaa", pattern=r"^a+$").is_valid

    class _Metric:
        def __init__(self, regex=None, track=False):
            self.regex = regex

    classes = [None, None, None, None, _Metric]
    with pytest.raises(ValueError):
        _construct_metric(4, classes, EVIL)
    assert _construct_metric(4, classes, r"^a+$").regex == r"^a+$"
