"""box-check 20261226 守卫：Box 适配器本体判定。

登记 docs/BOX-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.box_adapter import BoxAdapter, BoxFile
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "box"),
        base_url=cfg.pop("base_url", ""),
        auth_type=AuthType.BEARER_TOKEN, api_key="x", **cfg)
    ad = BoxAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, params=None, data=None, http_method="GET"):
        calls.append((path, params, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_connect_identity_cleaning():
    ad, _ = _adapter({"id": ["u"], "name": ["n"],
                      "enterprise": "junk"})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._user_id in (None, "")
    ad, _ = _adapter({"id": "u1", "name": "N", "login": ["l"],
                      "enterprise": {"id": "e1"}})
    assert ad.connect() is True
    assert ad._user_login == "" and ad._enterprise_id == "e1"


def test_kwargs_override_approval_and_false_flags():
    ad, calls = _adapter({"id": "1", "name": "F"})
    ad.update_folder("1", name="N", approval_id="ap")
    assert calls[0][2] == {"name": "N"}
    for fn in (lambda: ad.update_folder("1", name="N",
                                        parent={"id": "evil"}),
               lambda: ad.update_folder("1"),
               lambda: ad.update_folder(["1"], name="x"),
               lambda: ad.delete_folder("1", recursive="false"),
               lambda: ad.create_shared_link("file", "1",
                                             access="open"),
               lambda: ad.create_shared_link(
                   "bogus", "1"),
               lambda: ad.create_collaboration(
                   "file", "1", "u1", can_view_path="false"),
               lambda: ad.create_collaboration(
                   "file", "1", "u1", role="bogus"),
               lambda: ad.create_task("1", action="bogus"),
               lambda: ad.create_group(["G"]),
               lambda: ad.create_folder(["F"]),
               lambda: ad.create_comment("file", "1", ["hi"])):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before


def test_list_params_and_read_cleaning():
    ad, calls = _adapter({"entries": [
        {"id": "1", "type": "file", "name": "F",
         "item_status": "bogus", "size": "x", "parent": "junk",
         "path_collection": "junk",
         "is_externally_owned": "false",
         "url": "javascript:evil"},
        "junk", {"id": ["2"], "type": "folder"},
        {"id": "3", "type": "folder", "name": "D",
         "has_collaborations": "false"}],
        "total_count": "x", "limit": "x", "offset": -1})
    out = ad.list_folder_items("0", limit=10, approval_id="ap")
    assert [i.id for i in out["items"]] == ["1", "3"]
    assert out["items"][0].is_externally_owned is False
    assert out["items"][0].url == ""
    assert out["items"][1].has_collaborations is False
    assert out["total_count"] == 0 and out["limit"] == 0
    assert "approval_id" not in (calls[0][1] or {})
    for kw in (dict(limit="x"), dict(limit=True), dict(limit=0),
               dict(limit=1001), dict(offset=-1),
               dict(bogus=1), dict(fields=["name"])):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.list_folder_items("0", **kw)
        assert len(calls) == before
    with pytest.raises(ValueError):
        ad.get_file(["1"])
    with pytest.raises(ValueError):
        ad.search(["q"])
    with pytest.raises(ValueError):
        ad.search("q", content_types=[["name"]])


def test_search_and_shared_link_read_cleaning():
    ad, calls = _adapter({"entries": [
        {"id": "1", "type": "file", "name": "F"}, "junk"],
        "total_count": 1, "limit": 30, "offset": 0})
    out = ad.search("q", content_types="name",
                    ancestor_folder_ids="0", approval_id="ap")
    assert [i.id for i in out["entries"]] == ["1"]
    assert calls[0][2]["content_types"] == ["name"]
    assert calls[0][2]["ancestor_folder_ids"] == ["0"]
    assert "approval_id" not in calls[0][2]
    ad, _ = _adapter({"shared_link": {
        "url": "javascript:evil", "access": "bogus",
        "is_password_enabled": "false",
        "is_download_preview_allowed": "false",
        "download_count": "x", "permissions": "junk"}})
    link = ad.create_shared_link("file", "1")
    assert link.url == "" and link.is_password_enabled is False
    assert link.is_download_preview_allowed is False
    assert link.download_count == 0 and link.permissions == {}


def test_versions_collab_comment_task_user_group_cleaning():
    ad, _ = _adapter({"entries": [
        {"id": "v1", "size": "x", "modified_by": "junk"},
        "junk", {"id": ["v2"]}], "total_count": "x"})
    out = ad.list_file_versions("1")
    assert [v.id for v in out["versions"]] == ["v1"]
    assert out["versions"][0].size == 0
    ad, _ = _adapter({"entries": [
        {"id": "c1", "role": "bogus", "accessible_by": "junk"},
        "junk"], "total_count": 1})
    out = ad.list_collaborations("file", "1")
    assert [c.id for c in out["collaborations"]] == ["c1"]
    ad, _ = _adapter({"entries": [
        {"id": "u1", "name": "U", "space_amount": "x",
         "avatar_url": "javascript:evil"}, "junk"],
        "total_count": 1})
    out = ad.list_users()
    assert [u.id for u in out["users"]] == ["u1"]
    assert out["users"][0].space_amount == 0
    assert out["users"][0].avatar_url == ""
    ad, _ = _adapter({"entries": [
        {"id": "g1", "name": "G", "memberships": "junk"},
        "junk"], "total_count": 1})
    out = ad.list_groups()
    assert [g.id for g in out["groups"]] == ["g1"]


def test_upload_download_shapes_zero_call():
    ad, calls = _adapter({})
    for fn in (lambda: ad.upload_file(["0"], "f.txt", b"x"),
               lambda: ad.upload_file("0", ["f"], b"x"),
               lambda: ad.upload_file("0", "f.txt", "text"),
               lambda: ad.upload_file("0", "f.txt", b"x",
                                      preflight_check="false"),
               lambda: ad.upload_new_version(["1"], b"x"),
               lambda: ad.download_file(["1"]),
               lambda: ad.download_file("1", version_id=["v"]),
               lambda: ad.promote_version("1", ["v"]),
               lambda: ad.delete_comment(["c"]),
               lambda: ad.delete_group(["g"])):
        before = len(calls)
        with pytest.raises(ValueError):
            fn()
        assert len(calls) == before


def test_dataclass_direct_cleaning():
    f = BoxFile(id=["1"], name=["n"], size="x",
                is_externally_owned="false",
                url="javascript:evil", extra="junk",
                path="junk", created_by="junk")
    assert f.id == "" and f.name == "" and f.size == 0
    assert f.is_externally_owned is False and f.url == ""
    assert f.extra == {} and f.path == [] and f.created_by == {}
