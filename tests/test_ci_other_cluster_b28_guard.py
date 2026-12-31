"""b28: caller regex faces gated (tool ParameterSchema pattern,
pasted JSON-schema pattern/patternProperties via jsonschema)."""
import contextlib
import importlib.util
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@contextlib.contextmanager
def _modules():
    # Real catastrophic judge, dependency leaves stubbed only
    # for the duration (restored after; unique module names).
    saved = {}
    stubs = {
        "src": {}, "src.common": {}, "src.ai": {},
        "src.ai.tools": {},
        "src.common.catalog_value": {
            "label_or_none": lambda v: None,
            "shadow_known_key": lambda v: None,
            "squashed_key": lambda v: ""},
        "src.common.policy_value": {
            "strict_bool": lambda v: v if type(v) is bool else None,
            "DOT_SEGMENTS": (".", ".."),
            "HTTP_SCHEME_PREFIXES": ("http://", "https://"),
            "SECRET_PREFIX_SEGMENTS": (
                "sk", "ghp", "gho", "akia", "aiza", "xox"),
            "MAGIC_LINK_PAIR": ("magic", "link"),
            "UNSAFE_TEXT_CATEGORIES": frozenset(
                {"Cc", "Cf", "Cs", "Zl", "Zp"})},
        "src.common.session_value": {
            "secret_shaped_text": lambda v: False},
        "src.common.tool_value": {
            "tool_audit_text": lambda v, *a, **k: "",
            "tool_label_or_none": lambda v: (
                v if type(v) is str and v else None),
            "tool_text_or_none": lambda v, *a, **k: None},
    }
    for name, attrs in stubs.items():
        saved[name] = sys.modules.get(name)
        mod = types.ModuleType(name)
        mod.__path__ = []
        for key, val in attrs.items():
            setattr(mod, key, val)
        sys.modules[name] = mod
    saved["src.common.schema_value"] = sys.modules.get(
        "src.common.schema_value")
    try:
        _load("src.common.schema_value",
              ROOT / "src/common/schema_value.py")
        base = _load("b28_tools_base",
                     ROOT / "src/ai/tools/base.py")
        jsc = _load("b28_json_schema_check",
                    ROOT / "src/common/json_schema_check.py")
        yield base, jsc
    finally:
        sys.modules.pop("b28_tools_base", None)
        sys.modules.pop("b28_json_schema_check", None)
        for name, old in saved.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def test_tool_parameter_pattern_gated():
    with _modules() as (base, _):
        with pytest.raises(ValueError):
            base.ParameterSchema(name="x", pattern=r"(a+)+$")
        ok = base.ParameterSchema(name="x", pattern=r"^invoice-\d+$")
        assert ok.validate("invoice-42") == (True, None)
        assert ok.validate("nope")[0] is False
        # Reassigned after construction: fail closed, never hang.
        ok.pattern = r"(a+)+$"
        assert ok.validate("a" * 28 + "b")[0] is False


def test_pasted_json_schema_regex_gated():
    with _modules() as (_, jsc):
        evil = r"(a+)+$"
        assert jsc.validate_json_schema(
            '"aaa"', {"type": "string", "pattern": evil}) is None
        assert jsc.validate_json_schema(
            '{"aaa": 1}',
            {"patternProperties": {evil: {"type": "integer"}}}
        ) is None
        assert jsc.validate_json_schema(
            '["aaa"]',
            {"items": {"type": "string", "pattern": evil}}) is None
        good = jsc.validate_json_schema(
            '"invoice-42"',
            {"type": "string", "pattern": r"^invoice-\d+$"})
        assert good["valid"] is True
        # A property merely named "pattern" is data position.
        named = jsc.validate_json_schema(
            '{"pattern": "x"}',
            {"properties": {"pattern": {"type": "string"}}})
        assert named["valid"] is True
