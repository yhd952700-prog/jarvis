"""Guard: unsafe-category set and reserved-identity prefixes each
have one authority (ci-guard-value-cluster32).

The five unsafe Unicode categories (Cc/Cf/Cs/Zl/Zp) were copied as
a named set in seven slices and as an inline tuple in 43 more,
beside policy_value's own _unsafe_text spelling the same five;
the reserved identity prefixes (role:/principal:/human:) were a
named tuple in seven slices and inline in eight more, beside
principal_names which owns each prefix.  One copy drifting lets
unsafe text or a reserved identity pass in exactly that slice.
Both now alias policy_value.UNSAFE_TEXT_CATEGORIES /
principal_names.RESERVED_IDENTITY_PREFIXES only.

Out of scope, different judgements: supersets adding Me/Co/Cn/Zs
(auth/binding/calendar/catalog/...), broker's Cf-only set, and
record/space two-member prefix tuples.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

UNSAFE = {"Cc", "Cf", "Cs", "Zl", "Zp"}
PREFIXES = ("role:", "principal:", "human:")

UNSAFE_FACES = [
    "analytics_value", "decision_value", "exchange_value",
    "license_value", "sbom_value", "schema_value", "threat_value",
]
PREFIX_FACES = {
    "analytics_value": "_RESERVED_PREFIXES",
    "chain_value": "_RESERVED_PREFIXES",
    "dashboard_value": "_RESERVED_PREFIXES",
    "notify_value": "_RESERVED_PREFIXES",
    "oauth_value": "_RESERVED_IDENTITY_PREFIXES",
    "usage_value": "_RESERVED_PREFIXES",
    "verdict_value": "_RESERVED_PREFIXES",
}


def _literal_str_collections(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Set, ast.Tuple, ast.List)) \
                and node.elts and all(
                    isinstance(e, ast.Constant)
                    and type(e.value) is str for e in node.elts):
            yield tuple(e.value for e in node.elts)


def test_no_literal_copies_outside_authorities():
    for path in sorted(COMMON.glob("*.py")):
        if path.name in ("policy_value.py", "principal_names.py"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for vals in _literal_str_collections(tree):
            assert set(vals) != UNSAFE, path.name
            assert vals != PREFIXES, path.name


def _face_aliases_authority(tree, module_suffix, auth_name, face):
    # Direct import alias, or lint5 private-import + assignment
    # re-export (face = _private) -- both keep object identity.
    private = set()
    for n in tree.body:
        if isinstance(n, ast.ImportFrom) and n.module \
                and n.module.endswith(module_suffix):
            for a in n.names:
                if a.name == auth_name:
                    if a.asname == face:
                        return True
                    private.add(a.asname or a.name)
    return any(
        isinstance(n, ast.Assign) and len(n.targets) == 1
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id == face
        and isinstance(n.value, ast.Name)
        and n.value.id in private
        for n in tree.body)


def test_named_faces_alias_authorities():
    for module in UNSAFE_FACES:
        tree = ast.parse(
            (COMMON / f"{module}.py").read_text(encoding="utf-8"))
        assert _face_aliases_authority(
            tree, "policy_value", "UNSAFE_TEXT_CATEGORIES",
            "_UNSAFE_CATEGORIES"), module
    for module, alias in PREFIX_FACES.items():
        tree = ast.parse(
            (COMMON / f"{module}.py").read_text(encoding="utf-8"))
        assert _face_aliases_authority(
            tree, "principal_names", "RESERVED_IDENTITY_PREFIXES",
            alias), module


def test_authority_values():
    from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
    from src.common.principal_names import RESERVED_IDENTITY_PREFIXES
    assert UNSAFE_TEXT_CATEGORIES == frozenset(UNSAFE)
    assert RESERVED_IDENTITY_PREFIXES == PREFIXES
