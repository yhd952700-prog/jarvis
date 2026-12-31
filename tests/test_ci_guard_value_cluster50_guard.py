"""Guard: remaining category subsets live once (50).

Cluster32/47/48/49 aliased the unsafe category sets and the
separator pair/triple to policy_value, but eight more category
pair/triple/quad subsets stayed copied as tuple literals across
64 judgement modules (82 sites): mark pair, control/format,
unassigned/private, format/surrogate/separator,
control/surrogate, unassigned/private/mark, format/surrogate,
control/format/separator. One copy drifting would judge the
same character unsafe in one slice and clean in the next.
Faces reference the policy_value authorities directly;
membership semantics unchanged. The unsafe/control-format-
surrogate/separator sets are different judgements and stay
separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGETS = {
    "NONSPACING_ENCLOSING_MARK_CATEGORIES": ("Mn", "Me"),
    "CONTROL_FORMAT_CATEGORIES": ("Cc", "Cf"),
    "UNASSIGNED_PRIVATE_CATEGORIES": ("Co", "Cn"),
    "FORMAT_SURROGATE_SEPARATOR_CATEGORIES":
        ("Cf", "Cs", "Zl", "Zp"),
    "CONTROL_SURROGATE_CATEGORIES": ("Cc", "Cs"),
    "UNASSIGNED_PRIVATE_MARK_CATEGORIES": ("Co", "Cn", "Me"),
    "FORMAT_SURROGATE_CATEGORIES": ("Cf", "Cs"),
    "CONTROL_FORMAT_SEPARATOR_CATEGORIES":
        ("Cc", "Cf", "Zl", "Zp"),
}
POLICY = SRC / "common" / "policy_value.py"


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


def test_no_literal_copies_outside_policy():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        if path == POLICY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(
                f"{path.relative_to(ROOT)}:{lineno}")
    assert offenders == []


def test_authorities_defined_once_with_exact_members():
    tree = ast.parse(POLICY.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in TARGETS:
            found[node.targets[0].id] = tuple(
                e.value for e in node.value.elts)
    assert found == TARGETS


def test_faces_reference_authorities():
    refs = 0
    files = set()
    for path in sorted((SRC / "common").glob("*.py")):
        if path == POLICY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in TARGETS:
                refs += 1
                files.add(path.name)
    assert refs >= 82
    assert len(files) >= 64
