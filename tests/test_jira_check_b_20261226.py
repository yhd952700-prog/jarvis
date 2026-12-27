"""jira-check-b 20261226 守卫：残留面判定。

登记 docs/JIRA-CHECK-B-20261226.md。离线 mock，不发真请求。
"""
import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.jira_adapter import (
    JiraAdapter, JiraIssue, JiraSprint, JiraUser,
)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    ad = JiraAdapter(IntegrationConfig(
        name="jira", base_url="https://x.atlassian.net/",
        auth_type=AuthType.BASIC_AUTH, username="a@b.co",
        password="tok"))
    ad.set_central_approval_gate(_Gate())
    calls = []
    ad._api_call = lambda m, p, **k: calls.append((m, p, k)) or (
        ret if ret is not None else {})
    return ad, calls


def test_connect_requires_real_identity():
    ad, _ = _adapter({})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._status.value != "connected"
    ad2, _ = _adapter({"accountId": "abc123", "displayName": "Hughes"})
    assert ad2.connect() is True


def test_read_urls_only_http():
    ad, _ = _adapter()
    assert ad._parse_board(
        {"id": 1, "name": "b", "self": "javascript:alert(1)"}).url == ""
    att = ad._parse_attachment(
        {"id": "1", "filename": "f", "content": "javascript:x",
         "thumbnail": "data:text/html,x"})
    assert att.content_url == "" and att.thumbnail_url == ""
    assert ad._parse_project(
        {"key": "P", "name": "n",
         "avatarUrls": {"48x48": "javascript:x"}}).avatar_url == ""
    assert ad._parse_user(
        {"accountId": "1", "displayName": "d",
         "avatarUrls": {"48x48": "https://x/a.png"}}).avatar_url \
        == "https://x/a.png"


def test_extra_strips_sensitive_and_dataclass_direct_clean():
    ad, _ = _adapter()
    iss = ad._parse_issue(
        {"key": "P-1", "fields": {"summary": "s"},
         "approval_id": "SECRET", "nested": {"token": "TOK"}})
    assert "approval_id" not in iss.extra
    assert "token" not in iss.extra.get("nested", {})
    direct = JiraIssue(key=["x"], summary={"a": 1}, labels="abc",
                       story_points="false",
                       extra={"approval_id": "s", "keep": 1})
    assert direct.key == "" and direct.summary == ""
    assert direct.labels == ["abc"] and direct.story_points == 0.0
    assert direct.extra == {"keep": 1}
    assert JiraUser(account_id=["x"], display_name="d",
                    active="false").active is False
    assert JiraSprint(id="false", name="s", board_id=True).id == 0


def test_issue_sprint_name_parsed_and_transition_no_project_move():
    ad, calls = _adapter({"transitions": [{"id": "1", "name": "Done"}]})
    iss = ad._parse_issue(
        {"key": "P-1", "fields": {
            "summary": "s",
            "customfield_10020": [{"name": "Sprint 1",
                                   "state": "active"}]}})
    assert iss.sprint == "Sprint 1"
    with pytest.raises(ValueError):
        ad.transition_issue("P-1", "Done",
                            fields={"project": {"key": "EVIL"}})
    assert calls == []
