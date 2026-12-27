"""Beauty6 b35: per-page audit batch 10 (install/upgrade/backup/
restore/about/help), design-spec horizontal compare, shape unchanged.

Measured before (desktop+mobile true-click menu->settings, expand
install/system/ability/daily/system-class folds, about view, perm tab
backup-upgrade fold): settings h2 fs-24, rows w720/316, keys 44px,
set-line title fs-15/desc fs-13, set-row title fs-15/sub fs-12 aligned.
Asymmetries: mobile chip action keys (install, backup/restore,
feedback) fs-13 via #phone .chip beating set-ctl chip fs-14, while
set-btn keys fs-14; set-line container inherits fs-16 vs set-row
fs-15; fold summaries with sub 57px vs plain 52px ctl-lg.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b35_audit_batch_recorded():
    for marker in ("b35", "安装", "备份", "关于"):
        assert marker in CHECKLIST, marker


def test_b35_mobile_chip_keys_and_line_tier():
    assert ("#phone .set-wrap .set-ctl .chip"
            "{font-size:var(--fs-14)}") in INDEX
    assert ".set-wrap .set-line{font-size:var(--fs-15)}" in INDEX


def test_b35_fold_summary_height_tier():
    assert (".set-wrap .fold-tx{line-height:var(--lh-tight)}"
            ".set-wrap .fold-tx small{line-height:var(--lh-tight)}"
            ) in INDEX
