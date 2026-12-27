"""asana-check 20261226 守卫：Asana 适配器本体判定。

登记 docs/ASANA-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.asana_adapter import AsanaAdapter, AsanaTask
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "asana"),
        base_url=cfg.pop("base_url", ""),
        auth_type=AuthType.BEARER_TOKEN, api_key="x", **cfg)
    ad = AsanaAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_connect_identity_cleaning():
    ad, _ = _adapter({"data": {"gid": ["u"], "name": ["n"],
                               "workspaces": "junk"}})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._user_gid in (None, "")
    ad, _ = _adapter({"data": {"gid": "u1", "name": "N",
                               "email": ["e"],
                               "workspaces": [{"gid": ["ws"]},
                                              {"gid": "ws1"}]}})
    assert ad.connect() is True
    assert ad._workspace_gid == "ws1"
    assert ad._user_email == ""


def test_create_task_kwargs_and_shapes_zero_call():
    ad, calls = _adapter({"data": {"gid": "t1", "name": "T"}})
    task = ad.create_task("T", workspace_gid="ws1", tags="tag1",
                          approval_id="appr-1")
    assert task.gid == "t1"
    assert calls[0][2]["data"]["tags"] == ["tag1"]
    assert "approval_id" not in calls[0][2]["data"]
    for kw in (dict(workspace="evil"), dict(name2="x"),
               dict(liked="false"), dict(parent=["p"])):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.create_task("T", workspace_gid="ws1", **kw)
        assert len(calls) == before
    for args, kw in ((["x"], {}), ("T", dict(tags=[["t"]])),
                     ("T", dict(due_on="2026-13-01")),
                     ("T", dict(due_on="2026-01-01",
                                due_at="2026-01-01T00:00:00Z")),
                     ("", {})):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.create_task(args, workspace_gid="ws1", **kw)
        assert len(calls) == before


def test_update_and_project_bool_flags():
    ad, calls = _adapter({"data": {"gid": "t1"}})
    ad.update_task("t1", completed=True, approval_id="a")
    assert calls[0][2] == {"data": {"completed": True}}
    for fn in (lambda: ad.update_task("t1", completed="false"),
               lambda: ad.update_task("t1"),
               lambda: ad.update_task(["t1"], name="x"),
               lambda: ad.create_project("P", workspace_gid="ws1",
                                         public="false"),
               lambda: ad.create_project(["P"], workspace_gid="ws1"),
               lambda: ad.update_project("p1", archived="false"),
               lambda: ad.update_project("p1")):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before


def test_list_params_and_read_cleaning():
    ad, calls = _adapter({"data": [
        {"gid": "t1", "name": "T", "completed": "false",
         "projects": [{"gid": "p1"}, "junk", {"gid": ["x"]}],
         "assignee": "junk", "workspace": {"gid": "ws1"},
         "parent": "junk", "num_subtasks": "x",
         "permalink_url": "javascript:evil"},
        "junk", {"gid": ["t2"], "name": ["n"]}],
        "next_page": "junk"})
    out = ad.list_tasks(project_gid="p1", limit=10)
    assert [t.gid for t in out["tasks"]] == ["t1"]
    assert out["tasks"][0].completed is False
    assert out["tasks"][0].project_gids == ["p1"]
    assert out["tasks"][0].permalink_url == ""
    assert out["next_page"] is None
    for kw in (dict(limit="x"), dict(limit=True), dict(limit=0),
               dict(limit=101), dict(approval_id="a", bogus=1)):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.list_tasks(project_gid="p1", **kw)
        assert len(calls) == before
    with pytest.raises(ValueError):
        ad.list_projects(workspace_gid="ws1", archived="false")
    with pytest.raises(ValueError):
        ad.get_task(["t1"])
    with pytest.raises(ValueError):
        ad.get_task("t1", opt_fields=["name"])


def test_project_workspace_attachment_read_cleaning():
    ad, _ = _adapter({"data": {"gid": "p1", "archived": "false",
                               "public": "false", "workspace": "junk",
                               "owner": "junk",
                               "current_status": "junk"}})
    proj = ad.get_project("p1")
    assert proj.archived is False and proj.public is False
    assert proj.current_status is None
    ad, _ = _adapter({"data": [
        {"gid": "w1", "is_organization": "false",
         "email_domains": "x.com"}, "junk", {"gid": ["w2"]}]})
    ws = ad.list_workspaces()
    assert [w.gid for w in ws] == ["w1"]
    assert ws[0].is_organization is False
    assert ws[0].email_domains == ["x.com"]
    ad, _ = _adapter({"data": [
        {"gid": "a1", "download_url": "javascript:evil",
         "size": "x", "created_by": "junk"}, "junk"]})
    atts = ad.list_attachments("t1")
    assert [a.gid for a in atts] == ["a1"]
    assert atts[0].download_url == "" and atts[0].size == 0
    assert atts[0].created_by == {}


def test_comment_section_tag_dependency_shapes():
    ad, calls = _adapter({"data": {"gid": "s1", "text": "hi",
                                   "is_pinned": "false",
                                   "created_by": "junk",
                                   "target": "junk"}})
    story = ad.create_comment("t1", "hi", approval_id="a")
    assert story.is_pinned is False and story.target_gid == "t1"
    assert "approval_id" not in calls[0][2]["data"]
    for fn in (lambda: ad.create_comment("t1", "hi",
                                         is_pinned="false"),
               lambda: ad.create_comment("t1", ["hi"]),
               lambda: ad.create_section("p1", "S",
                                         insert_before=["x"]),
               lambda: ad.add_tag_to_task(["t"], "tag"),
               lambda: ad.add_tag_to_task("t", ["tag"]),
               lambda: ad.add_dependency("t", ["d"]),
               lambda: ad.delete_task(["t"]),
               lambda: ad.create_tag("T", workspace_gid=["ws"])):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before


def test_dataclass_direct_cleaning():
    task = AsanaTask(gid=["1"], name=["n"], completed="false",
                     num_subtasks="x", project_gids="p1",
                     memberships="junk", extra="junk",
                     permalink_url="javascript:evil")
    assert task.gid == "" and task.name == ""
    assert task.completed is False and task.num_subtasks == 0
    assert task.project_gids == ["p1"]
    assert task.memberships == [] and task.extra == {}
    assert task.permalink_url == ""
