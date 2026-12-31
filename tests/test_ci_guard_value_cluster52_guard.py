"""Guard: shared judgement pairs/sets live once (cluster52).

Seven literal tuples stayed copied across 36 judgement faces beside
policy_value: control/format/surrogate/private/unassigned
categories (5 sites, incl. policy's own clean_text), shadow i/l
variants (11), trailing dot-or-space endswith pair (10),
dash/underscore fold marks (8), newline/tab chars (7),
newline/tab/CR chars (6), joiner+newline/tab chars (6). One
drifted copy (a category dropped, the i/l swap narrowed, CR
creeping into the newline/tab set) would judge the same shape
differently per slice. Faces reference the policy_value
authorities directly; membership, loop and endswith semantics
unchanged. String-form membership scans and the reserved_boundary
copy are different surfaces and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGETS = {
    "CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES":
        ("Cc", "Cf", "Cs", "Co", "Cn"),
    "SHADOW_IL_VARIANTS": ("l", "i"),
    "TRAILING_DOT_OR_SPACE": (".", " "),
    "DASH_UNDERSCORE_MARKS": ("-", "_"),
    "NEWLINE_TAB_CHARS": ("\n", "\t"),
    "NEWLINE_TAB_CR_CHARS": ("\n", "\t", "\r"),
    "JOINER_NEWLINE_TAB_CHARS": ("\n", "\t", "‌", "‍"),
}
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
            assert node.targets[0].id not in found
            found[node.targets[0].id] = tuple(
                e.value for e in node.value.elts)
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
        "CONTROL_FORMAT_SURROGATE_PRIVATE_UNASSIGNED_CATEGORIES": 4,
        "SHADOW_IL_VARIANTS": 11,
        "TRAILING_DOT_OR_SPACE": 10,
        "DASH_UNDERSCORE_MARKS": 8,
        "NEWLINE_TAB_CHARS": 7,
        "NEWLINE_TAB_CR_CHARS": 6,
        "JOINER_NEWLINE_TAB_CHARS": 6,
    }
    assert len(files) >= 36
