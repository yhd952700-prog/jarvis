"""Workflow cluster42 guard: security scans must run on pull requests.

codeql.yml and whitehat-trigger73.yml triggered only on push to main
(plus schedule/dispatch) while skillspector and supply-chain-audit
already mirror push paths onto pull_request. A PR could merge code
neither scan ever looked at; findings surfaced only after the merge
landed on main, when the cheapest fix point had passed. Both scans
stay non-blocking baselines (continue-on-error) -- this only moves
when they run, not whether they gate.

Scorecard stays push/schedule-only by design: it grades the
repository's branch-protection posture, which a PR ref cannot show.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def _on(name: str) -> dict:
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    triggers = data.get(True) or data.get("on") or {}
    assert isinstance(triggers, dict), name
    return triggers


def test_codeql_runs_on_pull_requests_to_main():
    triggers = _on("codeql.yml")
    assert "pull_request" in triggers, (
        "codeql.yml has no pull_request trigger; PR code merges "
        "unscanned and findings appear only after landing on main")
    assert triggers["pull_request"]["branches"] == ["main"]
    # Push/schedule coverage must not be traded away for the PR leg.
    assert triggers["push"]["branches"] == ["main"]
    assert "schedule" in triggers


def test_whitehat_pr_paths_mirror_push_paths():
    triggers = _on("whitehat-trigger73.yml")
    assert "pull_request" in triggers, (
        "whitehat-trigger73.yml has no pull_request trigger; sdk/skills "
        "PRs merge unscanned")
    pr = triggers["pull_request"]
    assert pr["branches"] == ["main"]
    # Same paths as push, or the PR leg silently scans a narrower tree
    # than the post-merge leg it is meant to pre-empt.
    assert pr["paths"] == triggers["push"]["paths"]
    assert ".github/workflows/whitehat-trigger73.yml" in pr["paths"]


def test_pr_leg_does_not_turn_baselines_into_gates():
    for name in ("codeql.yml", "whitehat-trigger73.yml"):
        data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
        assert data["permissions"] == {"contents": "read"}, name
        for job_name, job in data["jobs"].items():
            assert job.get("continue-on-error") is True, (name, job_name)
