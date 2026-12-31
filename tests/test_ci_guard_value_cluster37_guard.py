"""Guard: empty/dot path segments live once (cluster37).

Thirty judgement faces spelled ("", ".", "..") inline beside
policy_value; a segment judged traversal in one slice could read
as a plain name in the next if one copy drifted. Faces reference
policy_value.EMPTY_DOT_SEGMENTS instead of re-spelling the tuple.
The ("", ".") and (".", "..") pairs are different judgements
(the third segment is handled separately there) and stay.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
TARGET = ("", ".", "..")
FACES = {
    "atomic_value.py", "backup_value.py", "calendar_value.py",
    "contract_value.py", "credential_value.py",
    "diagnostics_value.py", "drift_value.py", "evidence_value.py",
    "export_value.py", "gate_value.py", "gitlab_value.py",
    "image_value.py", "index_value.py", "key_value.py",
    "ledger_value.py", "log_value.py", "market_value.py",
    "mascot_value.py", "model_value.py", "network_value.py",
    "packaging_value.py", "principal_names.py", "provider_value.py",
    "restore_value.py", "secret_value.py", "spend_value.py",
    "spreadsheet_value.py", "sync_value.py", "token_value.py",
    "watch_value.py",
}


def _literal_copies(tree):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            vals = tuple(e.value for e in node.elts
                         if isinstance(e, ast.Constant)
                         and isinstance(e.value, str))
            if len(vals) == len(node.elts) and vals == TARGET:
                hits.append(node.lineno)
    return hits


def test_no_literal_empty_dot_segment_copies():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name == "policy_value.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for lineno in _literal_copies(tree):
            offenders.append(f"{path.name}:{lineno}")
    assert offenders == []


def test_faces_reference_authority():
    for name in sorted(FACES):
        text = (COMMON / name).read_text(encoding="utf-8")
        assert "EMPTY_DOT_SEGMENTS" in text, name
    policy = (COMMON / "policy_value.py").read_text(encoding="utf-8")
    tree = ast.parse(policy)
    values = [node.value for node in tree.body
              if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name)
                      and t.id == "EMPTY_DOT_SEGMENTS"
                      for t in node.targets)]
    assert len(values) == 1
    assert ast.literal_eval(values[0]) == TARGET
