"""Guard: unsafe+unassigned/private categories live once (48).

Cluster32 aliased the unsafe set {Cc, Cf, Cs, Zl, Zp} to
policy_value.UNSAFE_TEXT_CATEGORIES and cluster47 the separator-
free subset, but 12 judgement modules kept spelling the superset
with unassigned (Cn) and private-use (Co) inline (13 sites), and
11 more the mark variant adding enclosing marks (Me). One copy
drifting (Cn lost, Me creeping into the seven) would judge the
same character unsafe in one slice and clean in the next. Faces
reference the policy_value authorities directly; membership
semantics unchanged. The five- and three-category sets are
different judgements and stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGETS = {
    "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES":
        ("Cc", "Cf", "Cs", "Zl", "Zp", "Co", "Cn"),
    "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES":
        ("Cc", "Cf", "Cs", "Zl", "Zp", "Co", "Cn", "Me"),
}
FACES = {
    "src/common/actor_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/auth_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/backup_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/binding_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/calendar_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/callback_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/catalog_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/channel_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/checksum_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/compliance_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/cost_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/health_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/http_headers.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/mcp_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/member_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/network_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/plugin_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/probation_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/protocol_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/secret_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
    "src/common/server_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/slack_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES",
    "src/common/usage_value.py":
        "UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES",
}


def _literal_copies(tree):
    hits = []
    wanted = {tuple(sorted(v)) for v in TARGETS.values()}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and tuple(sorted(vals)) in wanted):
                hits.append(node.lineno)
    return hits


def test_no_literal_category_superset_copies_in_src():
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        if rel == "src/common/policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{rel}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    assert len(FACES) >= 23
    for name, const in sorted(FACES.items()):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert const in src, name
        assert "policy_value import" in src, name


def test_authority_values():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in TARGETS:
            found[node.targets[0].id] = ast.literal_eval(node.value)
    assert set(found) == set(TARGETS)
    for const, target in TARGETS.items():
        assert tuple(found[const]) == target
        for cat in target:
            assert cat in found[const]
        assert "Lu" not in found[const]
    seven = found["UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES"]
    eight = found["UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES"]
    assert "Me" not in seven
    assert set(eight) - set(seven) == {"Me"}
