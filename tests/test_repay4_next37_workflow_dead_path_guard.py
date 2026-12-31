"""repay4-next37: CI workflow trigger paths must not point at deleted faces.

Deleted packages (src.compliance, src.pipelines, ...) must not linger in
.github/workflows/*.yml path filters: a dead trigger path never fires and
hides that the face is gone. Every quoted src/sidecar/tests/scripts path
listed in a workflow must exist in the tree.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
PATH_RE = re.compile(r'-\s+"((?:src|sidecar|tests|scripts)/[^"*]+)"')


def test_workflow_listed_paths_exist():
    bad = []
    for wf in WORKFLOWS:
        for p in PATH_RE.findall(wf.read_text(encoding="utf-8")):
            if not (ROOT / p).exists():
                bad.append(f"{wf.name}:{p}")
    assert not bad, f"dead paths in workflow filters: {sorted(set(bad))}"


def test_workflows_present():
    assert WORKFLOWS, "no workflows found - guard would pass vacuously"


PYTEST_TEST_RE = re.compile(r"(tests/[\w/]+\.py)")


def test_workflow_pytest_listed_tests_exist():
    """Pytest command lines list test files unquoted; a deleted test left
    in the list makes pytest exit 4 (file not found) before any test runs
    (Dual-Engine red, 2026-12-30: test_dual_engine_breach_window.py)."""
    bad = []
    for wf in WORKFLOWS:
        for p in PYTEST_TEST_RE.findall(wf.read_text(encoding="utf-8")):
            if not (ROOT / p).exists():
                bad.append(f"{wf.name}:{p}")
    assert not bad, f"deleted tests still listed in workflows: {sorted(set(bad))}"
