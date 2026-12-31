"""dropbox-check 20261226 守卫：Dropbox 适配器本体判定。

登记 docs/DROPBOX-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.dropbox_adapter import (
    DropboxAdapter, DropboxFileMetadata, DropboxFileStatus,
    DropboxWriteMode,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    config = IntegrationConfig(
        name="dropbox", base_url="https://api.dropboxapi.com/2",
        auth_type=AuthType.BEARER_TOKEN, access_token="tok")
    ad = DropboxAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(path, data=None, http_method="POST"):
        calls.append((path, data, http_method))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_connect_identity_cleaning():
    ad, _ = _adapter({"account_id": ["dbid:x"], "name": "str",
                      "team": {"id": ["t"]}})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._user_account_id in (None, "")
    ad, _ = _adapter({"account_id": "dbid:x", "email": {"e": 1},
                      "name": {"display_name": "N"},
                      "team": {"id": "t1", "name": 42}})
    assert ad.connect() is True
    assert ad._user_email == "" and ad._team_id == "t1"
    assert ad._team_name in (None, "")


def test_kwargs_approval_and_false_flags():
    ad, calls = _adapter({"entries": [], "cursor": "c",
                          "has_more": True})
    out = ad.list_folder("/x", approval_id="ap")
    assert calls[0][1]["path"] == "/x"
    assert "approval_id" not in calls[0][1]
    assert out["has_more"] is True and out["cursor"] == "c"
    for fn in (lambda: ad.list_folder("/x", recursive="false"),
               lambda: ad.list_folder("/x", limit="x"),
               lambda: ad.list_folder("/x", limit=True),
               lambda: ad.list_folder(["/x"]),
               lambda: ad.list_folder("relative"),
               lambda: ad.list_folder("/x", bogus=1),
               lambda: ad.get_metadata("/x",
                                       include_deleted="false"),
               lambda: ad.search(["q"]),
               lambda: ad.search("q", max_results=0),
               lambda: ad.search("q", file_status="active"),
               lambda: ad.share_folder("/x", force_async="false"),
               lambda: ad.list_paper_docs(sort_by=["x"]),
               lambda: ad.list_paper_docs(limit="x",
                                          approval_id="ap",
                                          bogus=1),
               lambda: ad.list_revisions("/x", limit=-1),
               lambda: ad.list_revisions("/x", mode="banana")):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_read_rows_cleaning():
    ad, _ = _adapter({
        "entries": [
            {"id": "id:1", "name": "a", ".tag": "file",
             "size": 5, "is_downloadable": "false"},
            "bad",
            {"id": ["x"], "name": {"n": 1}, ".tag": "file",
             "size": "big"},
            {"name": "noid", ".tag": "folder"},
        ],
        "cursor": 123, "has_more": "false"})
    out = ad.list_folder("/x")
    assert [e.name for e in out["entries"]] == ["a", "noid"]
    assert out["entries"][0].is_downloadable is False
    assert out["entries"][1].is_folder is True
    assert out["cursor"] == "" and out["has_more"] is False


def test_shared_links_and_settings():
    ad, calls = _adapter({"links": [
        {"url": "javascript:evil", "name": ["x"], "size": -5},
        {"url": "https://www.dropbox.com/s/abc", "name": "f",
         "size": 3}]})
    links = ad.get_shared_links()
    assert links[0].url == "" and links[0].name == ""
    assert links[0].size == 0
    assert links[1].url.startswith("https://")
    for fn in (lambda: ad.create_shared_link("/x",
                                             settings=["s"]),
               lambda: ad.create_shared_link(
                   "/x", settings={"requested_visibility": "x"}),
               lambda: ad.create_shared_link(
                   "/x", settings={"bogus": 1}),
               lambda: ad.revoke_shared_link("javascript:evil"),
               lambda: ad.modify_shared_link(
                   "https://u:p@dropbox.com/s/x", {}),
               lambda: ad.get_shared_links(direct_only="false")):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_users_batch_and_parse():
    ad, calls = _adapter([
        {"account_id": "dbid:1", "name": "str",
         "email_verified": "false",
         "profile_photo_url": "javascript:evil"},
        "bad",
        {"account_id": ["x"]}])
    users = ad.get_users_batch("dbid:1")
    assert calls[0][1] == {"account_ids": ["dbid:1"]}
    assert len(users) == 1
    assert users[0].name == {} and users[0].email_verified is False
    assert users[0].profile_photo_url == ""
    for fn in (lambda: ad.get_users_batch([]),
               lambda: ad.get_users_batch([123]),
               lambda: ad.get_user(["dbid:1"])):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_search_and_paper_read_cleaning():
    ad, _ = _adapter({
        "matches": [
            {"metadata": {"metadata": {
                "id": "id:2", "name": "b", ".tag": "file"}},
             ".tag": "filename", "highlights": "abc"},
            "bad",
            {"metadata": {"metadata": {"name": ["x"]}}}],
        "has_more": "false", "cursor": 9,
        "doc_ids": ["d1", 123, None, "d1"]})
    out = ad.search("q", file_status=DropboxFileStatus.ACTIVE)
    assert len(out["matches"]) == 1
    assert out["matches"][0].highlights == []
    assert out["has_more"] is False and out["cursor"] is None
    paper = ad.list_paper_docs()
    assert paper["doc_ids"] == ["d1"]
    assert paper["cursor"] is None and paper["has_more"] is False


def test_upload_download_shape_no_network():
    ad, calls = _adapter()
    for fn in (lambda: ad.upload_file("/x", "text"),
               lambda: ad.upload_file("/x", b"d", mode="add"),
               lambda: ad.upload_file("/x", b"d",
                                      autorename="false"),
               lambda: ad.upload_file("relative", b"d"),
               lambda: ad.download_file("/x", rev=["r"]),
               lambda: ad.get_paper_doc(["d"]),
               lambda: ad.create_paper_doc(["t"]),
               lambda: ad.create_paper_doc("t", content=123),
               lambda: ad.list_folder_continue(123),
               lambda: ad.list_folder_longpoll("c", timeout="x"),
               lambda: ad.list_folder_longpoll("c", timeout=0),
               lambda: ad.restore_file("/x", ["rev"])):
        with pytest.raises(ValueError):
            fn()
    assert calls == []
    assert DropboxWriteMode.ADD.value == "add"


def test_dataclass_direct_cleaning():
    meta = DropboxFileMetadata(
        id=["x"], name="f", size="big",
        is_downloadable="false", is_folder="false",
        extra=["e"])
    assert meta.id == "" and meta.size == 0
    assert meta.is_downloadable is False
    assert meta.is_folder is False and meta.extra == {}
    meta2 = DropboxFileMetadata(id="id:1", size=7,
                                extra={"a": [1]})
    meta2.extra["a"].append(2)
    assert meta2.size == 7
