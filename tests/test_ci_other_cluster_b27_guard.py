"""b27: caller regex faces gated (email subject_regex, rbac regex op)."""
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _catastrophic():
    for name, attrs in {
        "src": {}, "src.common": {},
        "src.common.catalog_value": {
            "label_or_none": lambda v: None,
            "shadow_known_key": lambda v: None,
            "squashed_key": lambda v: ""},
        "src.common.policy_value": {
            "strict_bool": lambda v: v if type(v) is bool else None,
            "UNSAFE_TEXT_CATEGORIES": frozenset(
                {"Cc", "Cf", "Cs", "Zl", "Zp"})},
        "src.common.session_value": {
            "secret_shaped_text": lambda v: False},
    }.items():
        mod = types.ModuleType(name)
        mod.__path__ = []
        for key, val in attrs.items():
            setattr(mod, key, val)
        sys.modules.setdefault(name, mod)
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "src.common.schema_value",
        ROOT / "src/common/schema_value.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["src.common.schema_value"] = mod
    spec.loader.exec_module(mod)
    return mod.catastrophic_pattern


def test_evil_patterns_are_catastrophic():
    gate = _catastrophic()
    assert gate(r"(a+)+$")
    assert gate(r"(a|aa)+$")
    assert not gate(r"^invoice-\d+$")
    assert not gate(r"(bar|baz)+")


def test_email_and_rbac_faces_gate_before_re():
    email = (ROOT / "src/ai/email_rules.py").read_text()
    assert email.index("catastrophic_pattern(rule.subject_regex)") \
        < email.index("re.compile(rule.subject_regex)")
    assert email.index("catastrophic_pattern(") \
        < email.index("return bool(re.search(")
    rbac = (ROOT / "src/common/rbac_value.py").read_text()
    assert rbac.index("catastrophic_pattern(expected)") \
        < rbac.index("re.match(expected, actual)")
