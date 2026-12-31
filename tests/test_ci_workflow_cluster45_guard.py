"""Workflow cluster45 guard: every workflow must be manually dispatchable.

ci.yml and doc-lint.yml were the only two of 18 workflows without
workflow_dispatch, so the main CI could not be re-run by hand on a
branch -- the only way to get a fresh terminal run was another push
(which also cancels the in-flight run via concurrency) or a PR.
Re-running a failed job (cluster43) does not cover "run the whole
workflow again on this exact head after an infra flake".
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def test_every_workflow_has_workflow_dispatch():
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, "workflow set shrank; update this guard deliberately"
    missing = [f.name for f in files if "workflow_dispatch" not in f.read_text(encoding="utf-8")]
    assert not missing, f"workflows without workflow_dispatch: {missing}"


def test_ci_merge_gate_base_fallback_for_dispatch():
    # A manual dispatch has no pull_request base and no push before-sha;
    # merge-gate must keep its HEAD~1 fallback or dispatch runs die there.
    text = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
    assert 'BASE_SHA="HEAD~1"' in text
