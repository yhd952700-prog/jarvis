"""adapter-check-d: GitLab adapter judged faces.

Probe-proven at baseline 6e09016b8: empty/garbage user payload
read CONNECTED; dict/str list payloads and author=None crashed
whole lists; is_admin="false" rode truthy, javascript: URLs and
container/secret extra rode read faces; bare-string labels/scope
were char-split, garbage visibility/state_event/flags/search/
sort/min_access_level and secret/container titles were sent;
empty/bool/container project ids were sent as paths; transport
crashed on garbage RateLimit/Retry-After headers and accepted
duplicate JSON keys / NaN with unbounded reads.
"""
from __future__ import annotations

import urllib.error

import pytest

import src.integrations.gitlab_adapter as gl
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.gitlab_adapter import GitlabAdapter


class _Gate:
    def require(self, *args, **kwargs):
        return True


def _adapter(resp=None):
    cfg = IntegrationConfig(
        name="gl", base_url="https://gitlab.com/api/v4/",
        access_token="glpat-testtoken123")
    adapter = GitlabAdapter(cfg)
    adapter._approval_gate = _Gate()
    calls = []

    def fake(method, path, params=None, json_body=None):
        calls.append((method, path, params, json_body))
        return resp

    adapter._api_call = fake
    return adapter, calls


def test_connect_requires_real_identity():
    for resp in ({}, {"id": None, "username": None},
                 {"id": "x", "username": ["evil"]},
                 {"id": 1}, {"username": "u"}, "oops", []):
        adapter, _ = _adapter(resp)
        with pytest.raises(Exception):
            adapter.connect()
        assert adapter._status.value != "connected"
    adapter, _ = _adapter({"id": 7, "username": "alice"})
    assert adapter.connect() is True
    assert adapter._user_id == 7 and adapter._username == "alice"


def test_list_and_parse_garbage_never_crashes_or_rides():
    adapter, _ = _adapter({"message": "404"})
    assert adapter.list_projects() == []
    adapter, _ = _adapter("oops")
    assert adapter.list_projects() == []
    adapter, _ = _adapter([
        {"id": 1, "name": "p", "namespace": "strns",
         "web_url": "javascript:alert(1)", "star_count": "999",
         "visibility": "everyone", "api_key": "sk-1234567890abcdef",
         "description": "sk-1234567890abcdefghij"},
        "bad-row", None,
        {"id": 2, "name": "q", "namespace": {"full_path": "g"},
         "web_url": "https://gitlab.example.com/g/q",
         "ssh_url_to_repo": "git@gitlab.example.com:g/q.git",
         "star_count": 3},
    ])
    projects = adapter.list_projects()
    assert [p.id for p in projects] == [1, 2]
    assert projects[0].web_url == "" and projects[0].namespace == ""
    assert projects[0].star_count == 999
    assert projects[0].visibility == "private"
    assert projects[0].description == ""
    assert "api_key" not in projects[0].extra
    assert projects[1].namespace == "g"
    assert projects[1].ssh_url_to_repo.startswith("git@")

    adapter, _ = _adapter([
        {"iid": 1, "title": "t", "author": None,
         "labels": "bug,urgent",
         "assignees": [{"username": "x"}, None, "bob"]},
    ])
    issue = adapter.list_issues("g/p")[0]
    assert issue.author_username == ""
    assert issue.labels == ["bug", "urgent"]
    assert issue.assignees == ["x", "bob"]

    adapter, _ = _adapter(
        {"id": 1, "username": "u", "is_admin": "false",
         "avatar_url": "javascript:x", "email": ["e"]})
    user = adapter.get_current_user()
    assert user.is_admin is False
    assert user.avatar_url == "" and user.email == ""

    adapter, _ = _adapter(
        [{"id": 1, "status": "success",
          "duration": "999999999999999999999"}])
    assert adapter.list_pipelines("g/p")[0].duration == 0


def test_write_shapes_judged_zero_call():
    adapter, calls = _adapter({"iid": 1, "title": "t"})
    issue = adapter.create_issue("g/p", "t", labels="bug",
                                 assignee_ids=[5])
    assert issue.iid == 1
    assert calls[0][3]["labels"] == "bug"
    assert calls[0][3]["assignee_ids"] == [5]

    bad_calls = [
        lambda a: a.create_issue("g/p", "sk-1234567890abcdefghij"),
        lambda a: a.create_issue("g/p", {"x": 1}),
        lambda a: a.create_issue("g/p", "t", assignee_ids=5),
        lambda a: a.create_issue("g/p", "t", due_date="garbage"),
        lambda a: a.create_issue("g/p", "t", milestone_id=True),
        lambda a: a.create_project({"x": 1}),
        lambda a: a.create_project("p", namespace_id=True),
        lambda a: a.create_project("p", visibility="everyone"),
        lambda a: a.create_project("p", initialize_with_readme="false"),
        lambda a: a.update_issue("g/p", 1, state_event="explode"),
        lambda a: a.update_issue("g/p", 1),
        lambda a: a.add_issue_note("g/p", 1, "hi", confidential="false"),
        lambda a: a.create_merge_request("g/p", "t", ["a"], "main"),
        lambda a: a.create_merge_request("g/p", "t", "feat", "main",
                                         squash="false"),
        lambda a: a.trigger_pipeline("g/p", ref={"x": 1}),
        lambda a: a.trigger_pipeline("g/p",
                                     variables={"BAD KEY!": "v"}),
        lambda a: a.trigger_pipeline("g/p", variables={"K": {"x": 1}}),
        lambda a: a.merge_merge_request(
            "g/p", 1, should_remove_source_branch="false"),
        lambda a: a.delete_project(""),
        lambda a: a.get_project(True),
        lambda a: a.get_project({"a": 1}),
        lambda a: a.get_issue("g/p", "1;rm"),
        lambda a: a.get_file_contents("g/p", "../../etc/passwd"),
        lambda a: a.get_file_contents("g/p", "a.txt", ref={"x": 1}),
        lambda a: a.list_issues("g/p", state="exploded"),
        lambda a: a.list_projects(sort="x;drop"),
        lambda a: a.list_projects(search={"q": 1}),
        lambda a: a.list_projects(visibility="everyone"),
        lambda a: a.list_pipeline_jobs("g/p", 1, scope="exploded"),
        lambda a: a.list_groups(min_access_level="admin"),
    ]
    for fn in bad_calls:
        adapter, calls = _adapter({"iid": 1, "id": 1})
        with pytest.raises((ValueError, Exception)):
            fn(adapter)
        assert calls == [], fn

    # Bare-string state/scope are one value, never char-split.
    adapter, calls = _adapter([])
    adapter.list_issues("g/p", state="opened")
    assert calls[0][2]["state"] == "opened"
    adapter, calls = _adapter([])
    adapter.list_pipeline_jobs("g/p", 1, scope=["success"])
    assert calls[0][2]["scope[0]"] == "success"


def test_transport_strict_json_and_headers(monkeypatch):
    adapter, _ = _adapter()

    class Resp:
        status = 200
        headers = {"RateLimit-Remaining": "garbage",
                   "RateLimit-Limit": "10"}

        def read(self, n=-1):
            return b'{"id": 1, "username": "u"}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(gl, "credential_safe_urlopen",
                        lambda req, timeout=None: Resp())
    assert adapter._make_request("GET", "user", None, None)["id"] == 1
    assert adapter._rate_limit_limit == 10

    class DupResp(Resp):
        headers = {}

        def read(self, n=-1):
            return b'{"id": 1, "id": 2, "x": NaN}'

    monkeypatch.setattr(gl, "credential_safe_urlopen",
                        lambda req, timeout=None: DupResp())
    with pytest.raises(Exception):
        adapter._make_request("GET", "user", None, None)

    def raise429(req, timeout=None):
        err = urllib.error.HTTPError(
            req.full_url, 429, "Too Many",
            {"Retry-After": "garbage"}, None)
        err.read = lambda n=-1: b'{"message": "slow"}'
        raise err

    monkeypatch.setattr(gl, "credential_safe_urlopen", raise429)
    with pytest.raises(Exception) as excinfo:
        adapter._make_request("GET", "user", None, None)
    assert getattr(excinfo.value, "retry_after", None) is not None

    # Tampered token shape: zero send.
    adapter.config.access_token = ["evil"]
    sent = []
    monkeypatch.setattr(
        gl, "credential_safe_urlopen",
        lambda req, timeout=None: sent.append(req) or Resp())
    with pytest.raises(Exception):
        adapter._make_request("GET", "user", None, None)
    assert sent == []
