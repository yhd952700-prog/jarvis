"""Repay4-next22: no tracked test top-level-imports a deleted src face.

Deleted faces src.errors/src.core/src.storage (plus datasets/feedback
cleared in next21) left test files importing them at module top level,
which breaks pytest collection for whole CI shards. Indented imports
inside test bodies are a separate runtime cleanup, not collection.
"""
import ast
import subprocess
from pathlib import Path

DELETED = ("src.errors", "src.core", "src.storage",
           "src.datasets", "src.feedback")
ROOT = Path(__file__).resolve().parents[1]


def _tracked_tests():
    out = subprocess.run(
        ["git", "ls-files", "tests"], cwd=ROOT,
        capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line.endswith(".py")]


def test_no_top_level_import_of_deleted_faces():
    offenders = []
    for rel in _tracked_tests():
        path = ROOT / rel
        if not path.exists():
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError as exc:
            offenders.append(f"{rel}:syntax:{exc.lineno}")
            continue
        for node in tree.body:
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if any(name == d or name.startswith(d + ".")
                       for d in DELETED):
                    offenders.append(f"{rel}:{node.lineno}:{name}")
    assert offenders == []


def test_deleted_faces_stay_deleted():
    for face in ("errors", "core", "storage"):
        assert not (ROOT / "src" / face).exists(), face
