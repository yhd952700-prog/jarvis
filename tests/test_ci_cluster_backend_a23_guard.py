"""Guard: CI-facing scripts must bound every subprocess.run.

A hung child (git/pytest/docker/scanner) otherwise burns the whole job
budget and dies with no verdict (Release Readiness #13: full pytest
rc=124, no parseable result). Every top-level scripts/*.py
subprocess.run call must carry an explicit timeout.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_calls():
    for path in sorted((ROOT / "scripts").glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "run"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "subprocess"):
                yield path.name, node


def test_every_script_subprocess_run_has_timeout():
    missing = [f"{name}:{node.lineno}" for name, node in _run_calls()
               if not any(k.arg == "timeout" for k in node.keywords)]
    assert missing == []


def test_guard_covers_the_known_faces():
    calls = list(_run_calls())
    assert len(calls) >= 23
    names = {name for name, _ in calls}
    assert {"merge_gate.py", "ci_pytest_shard.py",
            "skill_scan_gate.py"} <= names
