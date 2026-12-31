"""frontend-gates must fail when committed built assets drift from source.

CI rebuilds islands/sw/monaco/file-preview in the workspace before the
budget/visual gates, so a stale committed bundle (frontend/src edited,
ui2-clean/ui2-workbench assets not rebuilt+committed) still went green
while the shipped tree carried the old bundle. The drift step after the
builds asserts both shipped trees are untouched by the rebuild
(modified or untracked), pinning committed assets == built-from-source.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"


def _frontend_gates_job() -> str:
    text = CI.read_text(encoding="utf-8")
    start = text.index("\n  frontend-gates:\n")
    rest = text[start + 1:]
    end = rest.find("\n  gate-check:")
    return rest if end == -1 else rest[:end]


def test_frontend_gates_checks_committed_asset_drift_after_build():
    job = _frontend_gates_job()
    build = job.index("npm run build:file-preview")
    drift = job.index("git status --porcelain -- ui2-clean ui2-workbench")
    assert drift > build, "drift check must run after all shipped builds"
    # Drift step spelling: if-form with ::error diagnostics (same
    # fail-closed gate as the earlier test -z form).
    assert 'if [ -n "$(git status --porcelain -- ui2-clean ui2-workbench)" ]' in job


def test_drift_check_covers_both_shipped_trees():
    job = _frontend_gates_job()
    assert "-- ui2-clean ui2-workbench" in job
    # build outputs land only in these two trees (plus ignored
    # frontend/dist-islands); a narrower pathspec would miss sw.js
    # (ui2-workbench) or the injected index/assets (ui2-clean).
    assert "ui2-clean" in job and "ui2-workbench" in job
