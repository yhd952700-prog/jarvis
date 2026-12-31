"""Guard: remaining category subsets, joiner codepoints and the
empty-or-wildcard id pair live once (cluster54).

Nine literal tuples stayed copied across 21 judgement faces
beside policy_value: seven Unicode category subsets the
cluster48-53 enumeration missed (22 sites), the ZWNJ/ZWJ
codepoint pair (3 sites; JOINER_CHARS is the char form, ord()
faces copied the ints), and ("", "*") unnamed-space ids
(9 sites). One drifted copy (a category swapped, "*" creeping
out of the unnamed set) would judge the same shape differently
per slice. Faces reference the policy_value authorities
directly; membership semantics unchanged. Wrap bracket pairs,
local/cloud control paths, priced/unknown_price and
secret/token pairs are different judgements and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES":
        ("Cf", "Cs", "Co", "Cn", "Me", "Zl", "Zp"),
    "FORMAT_MARK_CATEGORIES": ("Mn", "Me", "Cf"),
    "CONTROL_SURROGATE_SEPARATOR_CATEGORIES":
        ("Cc", "Cs", "Zl", "Zp"),
    "CONTROL_FORMAT_SURROGATE_PRIVATE_SEPARATOR_CATEGORIES":
        ("Cc", "Cf", "Cs", "Co", "Zl", "Zp"),
    "CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES":
        ("Cc", "Cf", "Cs", "Co"),
    "CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES":
        ("Cc", "Cf", "Cs", "Me", "Co", "Cn"),
    "SEPARATOR_ENCLOSING_MARK_CATEGORIES": ("Zl", "Zp", "Me"),
    "JOINER_CODEPOINTS": (0x200C, 0x200D),
    "EMPTY_OR_WILDCARD_IDS": ("", "*"),
}
POLICY = COMMON / "policy_value.py"
EXCLUDED = {POLICY, COMMON / "reserved_boundary.py"}


def _literal_copies(tree):
    hits = []
    wanted = {tuple(sorted(map(repr, v))) for v in TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, (str, int))
                         and not isinstance(e.value, bool))
            if len(vals) == len(node.elts) and \
                    tuple(sorted(map(repr, vals))) in wanted:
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
            found[name] = tuple(e.value for e in node.value.elts)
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
        "FORMAT_SURROGATE_PRIVATE_UNASSIGNED_MARK_SEPARATOR_CATEGORIES": 4,
        "FORMAT_MARK_CATEGORIES": 3,
        "CONTROL_SURROGATE_SEPARATOR_CATEGORIES": 3,
        "CONTROL_FORMAT_SURROGATE_PRIVATE_SEPARATOR_CATEGORIES": 3,
        "CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES": 3,
        "CONTROL_FORMAT_SURROGATE_MARK_PRIVATE_UNASSIGNED_CATEGORIES": 3,
        "SEPARATOR_ENCLOSING_MARK_CATEGORIES": 3,
        "JOINER_CODEPOINTS": 3,
        "EMPTY_OR_WILDCARD_IDS": 9,
    }
    assert len(files) >= 21
