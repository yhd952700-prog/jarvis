"""Orphan cluster19 guard: w4-tools one-off scripts stay deleted.

The 48 w4-tools/*.py were one-shot edit/probe scripts for the retired
console-src tree, hardcoding a sibling worktree path
(/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5) that is not in
this repo; nothing imports them. They only looked maintained because
CI flake8/scancode lists and the gitleaks baseline still named them.
Historical doc mentions (FRONTEND-CANON log) are records, not live
references, and are deliberately not checked here.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIVE_REFS = [
    ".github/workflows/ci.yml",
    ".github/workflows/scancode.yml",
    ".gitleaks-baseline.json",
    "tests/test_insecure_random_guard.py",
]


def test_w4_tools_one_off_scripts_deleted():
    assert not (ROOT / "w4-tools").exists()


def test_no_live_config_references_w4_tools():
    for rel in LIVE_REFS:
        assert "w4-tools" not in (ROOT / rel).read_text(), rel
