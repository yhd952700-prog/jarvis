"""github_digest judgement sole authority is the TS core (164A)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.dual_engine import github_digest_judgement as contract
from src.integrations.github_digest import (
    github_digest,
    github_status,
    is_github_configured,
)


class _Adapter:
    def list_repositories(self):
        return [SimpleNamespace(full_name="a/b"),
                SimpleNamespace(full_name=""),
                SimpleNamespace(full_name="c/d")]

    def list_issues(self, repo, state=None):
        if repo == "c/d":
            raise RuntimeError("boom " + "x" * 400)
        return [SimpleNamespace(number="1_2", title="t", html_url="u"),
                SimpleNamespace(number=3.9, title="", html_url="")]

    def list_pull_requests(self, repo, state=None):
        return [SimpleNamespace(number=True, title="p", html_url="v")]


def test_digest_judged_by_ts_core():
    out = github_digest(client=_Adapter(), per_repo_issues=1)
    assert out["status"] == "partial"
    assert [r["repo"] for r in out["repos"]] == ["a/b", "c/d"]
    assert out["repos"][0]["open_issue_count"] == 2
    assert out["repos"][0]["open_issues"] == [
        {"number": 12, "title": "t", "url": "u"}]
    assert out["repos"][0]["open_prs"][0]["number"] == 1
    assert len(out["repos"][1]["error"]) == 300
    assert len(out["error"]) == 300


def test_configured_and_status_judged_by_ts_core(monkeypatch):
    monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
    assert is_github_configured() is False
    status = github_status()
    assert status["configured"] is False
    assert status["source"] == ""
    assert status["missing"] == ["JARVIS_GITHUB_TOKEN"]
    monkeypatch.setenv("JARVIS_GITHUB_TOKEN", "x")
    assert is_github_configured() is True
    assert github_status()["source"] == "pat"


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        github_digest(["a/b"], client=_Adapter())
