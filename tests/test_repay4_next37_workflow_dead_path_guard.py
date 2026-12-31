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


def test_dual_engine_listed_tests_trigger_covered():
    """Every test the Dual-Engine pytest step runs must also be in both
    trigger path lists (push + pull_request); otherwise editing that test
    never fires the workflow and drift lands silently (2026-12-30:
    test_go_engine_file_hash.py / test_desktop_stop_dual_engine.py were
    run but not trigger-covered)."""
    import fnmatch

    wf = ROOT / ".github" / "workflows" / "dual-engine-contract.yml"
    text = wf.read_text(encoding="utf-8")
    listed = PYTEST_TEST_RE.findall(text.split("python -m pytest", 1)[1])
    assert listed, "no pytest-listed tests parsed - guard would pass vacuously"
    head = text.split("\njobs:", 1)[0]
    push, _, pr = head.partition("  pull_request:")
    sections = {
        "push": re.findall(r'^\s+- "([^"]+)"', push, re.M),
        "pull_request": re.findall(r'^\s+- "([^"]+)"', pr, re.M),
    }
    bad = []
    for name, paths in sections.items():
        assert paths, f"no {name} trigger paths parsed"
        for t in listed:
            if not any(fnmatch.fnmatch(t, p) for p in paths):
                bad.append(f"{name}:{t}")
    assert not bad, f"dual-engine tests run but not trigger-covered: {sorted(set(bad))}"
