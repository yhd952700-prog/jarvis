"""Worktree recycle register guard.

The 2026-12-26 audit register is the evidence list for a later
recycle batch. This guard pins its counts, retain categories and
removal rules so the register cannot silently drift into claiming
trees were deleted or that retain categories are removable.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "WORKTREE-RECYCLE-CHECK-20261226.md"


def test_register_counts_add_up():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "total registered: 262",
        "A-retain-active-claim: 4",
        "A-retain-main-resident: 2",
        "B-recycle-ready-merged-clean: 237",
        "C-sync-snapshot-retain-ci: 10",
        "D-clean-unmerged: 6",
        "E-dirty-merged: 3",
    ):
        assert needle in text, needle
    assert 4 + 2 + 237 + 10 + 6 + 3 == 262


def test_register_rules_and_no_deletion_claim():
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        "No worktree was deleted",
        "without `--force`",
        "Branch retained in all cases",
        "YHD-ci-sync-20261226",
        "YHD-resident-obs-20261223",
        "recovery/YHD-fwire-merge",
    ):
        assert needle in text, needle


def test_execution_register_counts():
    text = (ROOT / "docs" / "WORKTREE-RECYCLE-EXEC-20261226.md").read_text(
        encoding="utf-8")
    for needle in ("removed: 238", "skipped: 28", "without `--force`",
                   "branch retained", "YHD-ci-sync-20261226",
                   "YHD-bool-sweep-20261226"):
        assert needle in text, needle
    assert text.count("\n- `YHD-") + text.count("\n- `recovery/") + \
        text.count("\n- `wt-") == 238 + 28
