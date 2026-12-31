"""intel-check guards: residual intel client/budget shapes fail closed."""
import httpx
import pytest

from src.intel.github_client import GitHubClient, parse_github_repo
from src.intel.models import ScanBudget
import src.intel.models as models
from src.intel.osv_client import (
    OsvClient, OsvQueryResult, PackageRef, advisory_records, resolve_package,
    version_for_osv,
)

SECRET = "SECRET-VALUE"


def test_allow_network_false_string_and_garbage_base_token():
    assert GitHubClient(allow_network="false").network_enabled is False
    assert OsvClient(allow_network=1).network_enabled is False
    with pytest.raises(ValueError):
        GitHubClient(base_url="https://evil.example", token=SECRET)
    with pytest.raises(ValueError):
        GitHubClient(base_url={"api_key": SECRET})
    with pytest.raises(ValueError):
        GitHubClient(token={"api_key": SECRET})
    with pytest.raises(ValueError):
        OsvClient(base_url="https://user:pass@api.osv.dev/v1/query")
    with pytest.raises(ValueError):
        GitHubClient(transport=object())
    with pytest.raises(ValueError):
        GitHubClient(timeout=float("nan"))


def test_parse_repo_exact_host_and_parts():
    assert parse_github_repo("https://github.com/alpha/agent") == ("alpha", "agent")
    assert parse_github_repo("alpha/agent.git") == ("alpha", "agent")
    for bad in ("https://evil.example/github.com/a/b", "../..", "a/..",
                {"api_key": SECRET}, "x" * 501, "a/b?token=" + SECRET,
                "https://user:pass@github.com/a/b"):
        with pytest.raises(ValueError) as exc:
            parse_github_repo(bad)
        assert SECRET not in str(exc.value)


def test_github_path_injection_and_license_url():
    seen = []
    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, json={"content": "aGk=", "encoding": "base64",
                                         "html_url": "javascript:alert(1)"})
    client = GitHubClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError):
        client.get_repo("..", "x")
    with pytest.raises(ValueError):
        client.get_text_file("a", "b", "../../etc/passwd")
    record, text = client.get_license_text("a", "b")
    assert text == "hi"
    assert GitHubClient.license_source_url(record) == record.url


def test_osv_package_and_advisory_shapes():
    assert resolve_package('{"name":"good","name":"evil"}', "package.json") is None
    assert resolve_package('{"name":"' + "x" * 5000 + '"}', "package.json") is None
    assert resolve_package({"api_key": SECRET}, "package.json") is None
    assert version_for_osv({"api_key": SECRET}) is None
    result = OsvQueryResult(status="fetched", url="https://api.osv.dev/v1/query",
                            attempted_at="t", vulns=[{
                                "id": {"api_key": SECRET},
                                "aliases": [{"x": SECRET}, "CVE-1\nforge"],
                                "summary": "y" * 100000,
                                "affected": [{"package": {"ecosystem": {"k": SECRET},
                                                           "name": "p"},
                                              "versions": [{"k": SECRET}]}],
                            }])
    rec = advisory_records(result, repo_url="r",
                           package=PackageRef("PyPI", "p", "pyproject.toml"))[0]
    assert rec.advisory_id == "unknown"
    assert SECRET not in (rec.note or "") and SECRET not in (rec.affected_range or "")
    assert len(rec.note or "") <= 6000


def test_osv_query_garbage_package_and_vulns_cap():
    def handler(request):
        return httpx.Response(200, json={"vulns": [{"id": str(i)} for i in range(5000)]})
    client = OsvClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError):
        client.query(PackageRef({"api_key": SECRET}, "p", "x"))
    result = client.query(PackageRef("PyPI", "p", "pyproject.toml"))
    assert result.fetched and len(result.vulns) <= 1000


def test_budget_verdict_backfill_judged(monkeypatch):
    orig = models._budget_judge
    monkeypatch.setattr(models, "_budget_judge", lambda m, p: (
        {"action": "increment", "field": "max_repos", "by": 999, "value": True}
        if m == "reserve_gate" else orig(m, p)))
    budget = ScanBudget(max_repos=1)
    with pytest.raises((TypeError, ValueError)):
        budget.reserve_repo()
    assert budget.max_repos == 1 and budget.repos_reserved == 0
    monkeypatch.setattr(models, "_budget_judge", lambda m, p: (
        {"action": "return", "value": "false", "api_key": SECRET}
        if m == "reserve_gate" else orig(m, p)))
    with pytest.raises((TypeError, ValueError)):
        budget.reserve_repo()
