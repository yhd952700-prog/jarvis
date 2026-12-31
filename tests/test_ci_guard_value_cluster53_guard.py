"""Guard: shared verdict/kind/null/type/category sets live once
(cluster53).

Eleven literal tuples/sets stayed copied across 43 judgement
faces beside policy_value: raise-verdict keys (12 sites),
kind/value fact keys (6), numeric kind names (6), null words
(4), numpy bool type names (4), path type names (4),
format/private/unassigned categories (4), control/line/paragraph
separator categories (4), format/surrogate/enclosing-mark
categories (4), space+joiner chars (4), whitespace+joiner chars
(5). One drifted copy (a key dropped from the raise shape,
"undefined" creeping out of the null set, a category swapped)
would judge the same shape differently per slice. Faces
reference the policy_value authorities directly; membership and
exact-key semantics unchanged. Wrap bracket pairs, local/cloud
control paths, priced/unknown_price and secret/token pairs, and
null tuples carrying extra reserved ids are different judgements
and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "RAISE_VERDICT_KEYS": ("action", "source"),
    "KIND_VALUE_KEYS": ("kind", "value"),
    "NUMERIC_KIND_NAMES": ("int", "float"),
    "NULL_WORDS": ("null", "none", "undefined", "n/a"),
    "NUMPY_BOOL_TYPE_NAMES": ("bool_", "bool8"),
    "PATH_TYPE_NAMES": ("Path", "PosixPath", "WindowsPath"),
    "FORMAT_PRIVATE_UNASSIGNED_CATEGORIES": ("Cf", "Co", "Cn"),
    "CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES":
        ("Cc", "Zl", "Zp"),
    "FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES":
        ("Cf", "Cs", "Me"),
    "SPACE_JOINER_CHARS": (" ", "‌", "‍"),
    "WHITESPACE_JOINER_CHARS": ("\n", "\r", "\t", "‌", "‍"),
}
FROZEN = {"RAISE_VERDICT_KEYS", "KIND_VALUE_KEYS"}
POLICY = COMMON / "policy_value.py"
EXCLUDED = {POLICY, COMMON / "reserved_boundary.py"}


def _literal_copies(tree):
    hits = []
    wanted = {tuple(sorted(v)) for v in TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if len(vals) == len(node.elts) and \
                    tuple(sorted(vals)) in wanted:
                hits.append(node.lineno)
    return hits


def test_no_literal_copies_in_common_outside_policy():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path in EXCLUDED:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_authorities_defined_once_with_exact_members():
    tree = ast.parse(POLICY.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in TARGETS:
            name = node.targets[0].id
            assert name not in found
            value = node.value
            if name in FROZEN:
                assert isinstance(value, ast.Call) and \
                    isinstance(value.func, ast.Name) and \
                    value.func.id == "frozenset"
                value = value.args[0]
            found[name] = tuple(e.value for e in value.elts)
    assert found == TARGETS


def test_faces_reference_authorities():
    refs = {name: 0 for name in TARGETS}
    files = set()
    for path in sorted(COMMON.glob("*.py")):
        if path == POLICY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in refs \
                    and isinstance(node.ctx, ast.Load):
                refs[node.id] += 1
                files.add(path.name)
    assert refs == {
        "RAISE_VERDICT_KEYS": 12,
        "KIND_VALUE_KEYS": 6,
        "NUMERIC_KIND_NAMES": 6,
        "NULL_WORDS": 4,
        "NUMPY_BOOL_TYPE_NAMES": 4,
        "PATH_TYPE_NAMES": 4,
        "FORMAT_PRIVATE_UNASSIGNED_CATEGORIES": 4,
        "CONTROL_LINE_PARAGRAPH_SEPARATOR_CATEGORIES": 4,
        "FORMAT_SURROGATE_ENCLOSING_MARK_CATEGORIES": 4,
        "SPACE_JOINER_CHARS": 4,
        "WHITESPACE_JOINER_CHARS": 5,
    }
    assert len(files) >= 43
