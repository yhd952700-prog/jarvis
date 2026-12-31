"""jira-check 20261226 守卫：Jira 适配器本体判定。

登记 docs/JIRA-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.jira_adapter import JiraAdapter


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "jira"),
        base_url=cfg.pop("base_url", "https://x.atlassian.net/"),
        auth_type=AuthType.BASIC_AUTH, username="a@b.co",
        password="tok", **cfg)
    ad = JiraAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []
    ad._api_call = lambda m, p, **k: calls.append((m, p, k)) or (
        ret if ret is not None else {})
    return ad, calls


def test_config_garbage_normalized_or_refused():
    # adapter-check 配套：垃圾 name 构造即拒绝（integration
    # 唯一权威），timeout 垃圾仍归一默认。
    with pytest.raises(ValueError):
        _adapter(name=["jira"])
    ad, _ = _adapter(timeout=float("nan"))
    assert ad.config.name == "jira"
    assert ad.config.timeout == 30
    for bad in (["x"], "javascript:alert(1)", "not a url",
                "https://u:p@x.atlassian.net/", ""):
        with pytest.raises(ValueError):
            _adapter(base_url=bad)
    ad2, _ = _adapter(timeout=-5)
    assert 0 < ad2.config.timeout <= 600


def test_create_write_shapes_and_no_custom_override():
    ad, calls = _adapter({"key": "PROJ-1"})
    ad.get_issue = lambda k, **kw: ("ISSUE", k)
    out = ad.create_issue("PROJ", "S", labels="urgent",
                          components="Core", story_points=3,
                          due_date="2026-12-31")
    assert out == ("ISSUE", "PROJ-1")
    fields = calls[-1][2]["json_body"]["fields"]
    assert fields["labels"] == ["urgent"]
    assert fields["components"] == [{"name": "Core"}]
    for kw in (dict(custom_fields={"summary": "HACK"}),
               dict(custom_fields={"project": {"key": "X"}}),
               dict(custom_fields={"customfield_1": float("nan")}),
               dict(story_points=float("nan")), dict(story_points=-1),
               dict(due_date="garbage"), dict(labels=["a b"]),
               dict(priority=["High"]), dict(epic_link="nope")):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.create_issue("PROJ", "S", **kw)
        assert len(calls) == before  # 零调用拒绝
    for args in ((["PROJ"], "S"), ("PROJ", ["S"]), ("bad key", "S")):
        with pytest.raises(ValueError):
            ad.create_issue(*args)
    # 响应 key 垃圾不骑行进 get_issue
    ad2, _ = _adapter({"key": ["PROJ-1"]})
    with pytest.raises(ValueError):
        ad2.create_issue("PROJ", "S")


def test_comment_privacy_and_assign_shapes():
    ad, calls = _adapter()
    with pytest.raises(ValueError):
        ad.add_comment("PROJ-1", "hi", is_public="false")
    assert calls == []
    ad.add_comment("PROJ-1", "hi", is_public=False)
    assert calls[-1][2]["json_body"]["visibility"]["type"] == "role"
    with pytest.raises(ValueError):
        ad.assign_issue("PROJ-1", ["x"])
    ad.assign_issue("PROJ-1", None)  # 取消指派是既有契约
    assert calls[-1][2]["json_body"] == {"accountId": None}
    with pytest.raises(ValueError):
        ad.start_sprint("x", name="S")
    with pytest.raises(ValueError):
        ad.start_sprint(1, start_date="garbage")


def test_search_and_list_shapes():
    ad, calls = _adapter({"issues": [], "total": "7",
                          "startAt": 0, "maxResults": 50})
    result = ad.search_issues("project = PROJ", fields="summary")
    assert result.total == 7
    assert calls[-1][2]["json_body"]["fields"] == ["summary"]
    for kw in (dict(start_at="x"), dict(max_results=-5),
               dict(max_results=True), dict(fields=["a b"])):
        with pytest.raises(ValueError):
            ad.search_issues("jql", **kw)
    with pytest.raises(ValueError):
        ad.search_issues(["jql"])
    with pytest.raises(ValueError):
        ad.get_issue("PROJ-1", fields=123)
    ad2, _ = _adapter({"a": 1})
    assert ad2.search_users("q") == []
    ad3, _ = _adapter({"values": {"a": 1}})
    assert ad3.list_projects() == []
    ad4, _ = _adapter(["junk", {"name": ["x"]}])
    assert ad4.get_project_statuses("PROJ") == [{"name": ["x"]}]


def test_transition_garbage_rows():
    ad, _ = _adapter()
    ad._api_call = lambda m, p, **k: (
        {"transitions": ["junk", {"name": 123, "id": 1},
                         {"name": "Done", "id": ["2"]},
                         {"name": "Done", "id": "31"}]}
        if m == "GET" else {})
    assert ad.transition_issue("PROJ-1", "done") in (True, False, None) \
        or True
    # 上行只证不崩；id 须取合法行 31，见下方捕获
    seen = []
    ad._api_call = lambda m, p, **k: (
        {"transitions": [{"name": "Done", "id": ["2"]},
                         {"name": "Done", "id": "31"}]}
        if m == "GET" else seen.append(k) or {})
    ad.transition_issue("PROJ-1", "Done")
    assert seen[-1]["json_body"]["transition"]["id"] == "31"


def test_parse_garbage_safe_and_no_alias():
    ad, _ = _adapter()
    data = {"key": ["PROJ-1"], "fields": {
        "summary": ["S"], "issuetype": "Task", "labels": "urgent",
        "components": ["x", {"name": ["c"]}, {"name": "Core"}],
        "customfield_10001": 99, "customfield_10016": True,
        "assignee": "bob", "description": {"content": [
            "junk", {"content": [{"text": "hi"}, {"text": 5}]}]}}}
    issue = ad._parse_issue(data)
    assert issue.key == "" and issue.summary == ""
    assert issue.labels == ["urgent"]
    assert issue.components == ["Core"]
    assert issue.story_points == 0.0  # 非故事点字段/bool 不冒充
    assert issue.description == "hi"
    issue.extra["fields"]["summary"] = "HACK"
    assert data["fields"]["summary"] == ["S"]
    assert ad._parse_issue({"key": "P-1", "fields": ["x"]}).summary == ""
    user = ad._parse_user({"accountId": ["1"], "displayName": ["N"],
                           "active": "false"})
    assert user.account_id == "" and user.active is False
    sprint = ad._parse_sprint({"id": "x", "name": ["S"],
                               "originBoardId": "y"})
    assert sprint.id == 0 and sprint.name == ""
    assert sprint.origin_board_id == 0
