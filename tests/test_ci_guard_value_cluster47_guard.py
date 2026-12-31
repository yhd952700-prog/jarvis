"""Guard: control/format/surrogate categories live once (47).

Cluster32 aliased the unsafe set {Cc, Cf, Cs, Zl, Zp} to
policy_value.UNSAFE_TEXT_CATEGORIES, but 24 judgement modules kept
spelling the separator-free subset ("Cc", "Cf", "Cs") inline (33
sites, three orderings). One copy drifting (Zl creeping in, Cs
lost) would judge the same character unsafe in one slice and clean
in the next. Faces reference
policy_value.CONTROL_FORMAT_SURROGATE_CATEGORIES directly;
membership semantics unchanged. The five-category unsafe set is a
different judgement and stays separate.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
TARGET = ("Cc", "Cf", "Cs")
FACES = {
    "src/common/airtable_value.py",
    "src/common/asana_value.py",
    "src/common/box_value.py",
    "src/common/cache_value.py",
    "src/common/callback_value.py",
    "src/common/crm_value.py",
    "src/common/cron_value.py",
    "src/common/dropbox_value.py",
    "src/common/experiment_value.py",
    "src/common/gdrive_value.py",
    "src/common/google_value.py",
    "src/common/http_client.py",
    "src/common/http_value.py",
    "src/common/integration_value.py",
    "src/common/mail_value.py",
    "src/common/notify_value.py",
    "src/common/notion_value.py",
    "src/common/rule_value.py",
    "src/common/salesforce_value.py",
    "src/common/scan_value.py",
    "src/common/store_value.py",
    "src/common/token_value.py",
    "src/common/totp_value.py",
    "src/common/warning_value.py",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if (len(vals) == len(node.elts)
                    and tuple(sorted(vals)) == tuple(sorted(TARGET))):
                hits.append(node.lineno)
    return hits


def test_no_literal_category_subset_copies_in_src():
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
    assert len(FACES) >= 24
    for name in sorted(FACES):
        src = (ROOT / name).read_text(encoding="utf-8")
        assert "CONTROL_FORMAT_SURROGATE_CATEGORIES" in src, name
        assert "policy_value import" in src, name


def test_authority_value():
    tree = ast.parse(
        (SRC / "common" / "policy_value.py").read_text(
            encoding="utf-8"))
    found = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == \
                "CONTROL_FORMAT_SURROGATE_CATEGORIES":
            found = ast.literal_eval(node.value)
    assert tuple(found) == TARGET
    # membership semantics the faces relied on
    for cat in TARGET:
        assert cat in found
    assert "Zl" not in found
    assert "Zp" not in found
    assert "Lu" not in found
