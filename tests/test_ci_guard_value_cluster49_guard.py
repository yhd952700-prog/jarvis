"""Guard: separator category pair/triple live once (49).

Cluster32/47/48 aliased the unsafe category sets to
policy_value, but 11 judgement modules kept spelling the
line/paragraph separator pair ("Zl", "Zp") inline (16 sites)
and 10 more the format variant ("Cf", "Zl", "Zp") (14 sites).
One copy drifting (Zp lost, Cf creeping into the pair) would
judge the same character a separator in one slice and clean
in the next. Faces reference the policy_value authorities
directly; membership semantics unchanged. The unsafe
five/seven/eight-category sets are different judgements and
stay separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGETS = {
    "LINE_PARAGRAPH_SEPARATOR_CATEGORIES": ("Zl", "Zp"),
    "FORMAT_SEPARATOR_CATEGORIES": ("Cf", "Zl", "Zp"),
}
FACES = {
    "src/common/aggregate_value.py":
        "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/capability_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/cron_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/dashboard_value.py":
        "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/data_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/discovery_value.py":
        "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/dispatch_value.py":
        "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/distill_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/feature_value.py":
        "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/job_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/license_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/mcp_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/model_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/payment_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/preview_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/principal_names.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/receipt_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/sbom_value.py": "FORMAT_SEPARATOR_CATEGORIES",
    "src/common/search_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/session_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/task_value.py": "LINE_PARAGRAPH_SEPARATOR_CATEGORIES",
    "src/common/token_value.py": "FORMAT_SEPARATOR_CATEGORIES",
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


def test_no_literal_separator_category_copies_in_src():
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
    assert len(FACES) >= 22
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
    pair = found["LINE_PARAGRAPH_SEPARATOR_CATEGORIES"]
    triple = found["FORMAT_SEPARATOR_CATEGORIES"]
    assert "Cf" not in pair
    assert set(triple) - set(pair) == {"Cf"}
