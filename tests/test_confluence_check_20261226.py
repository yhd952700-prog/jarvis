"""confluence-check 20261226 守卫：Confluence 适配器本体判定。

登记 docs/CONFLUENCE-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.base_adapter import (
    AuthType, IntegrationConfig, IntegrationError)
from src.integrations.confluence_adapter import (
    ConfluenceAdapter, ConfluenceContentStatus, ConfluencePage)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None, **cfg):
    config = IntegrationConfig(
        name=cfg.pop("name", "confluence"),
        base_url=cfg.pop(
            "base_url", "https://x.atlassian.net/wiki/rest/api"),
        auth_type=AuthType.BASIC_AUTH, username="a@b.co",
        api_key="tok", **cfg)
    ad = ConfluenceAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []
    ad._api_call = lambda p, **k: calls.append((p, k)) or (
        ret if ret is not None else {})
    return ad, calls


def test_create_page_shapes_and_no_kwargs_override():
    ad, calls = _adapter({"id": "1", "title": "T"})
    page = ad.create_page("T", "DOC", body_storage="<p>x</p>",
                          status="draft", approval_id="appr-1")
    assert page.id == "1"
    data = calls[-1][1]["data"]
    assert data["status"] == "draft"  # 字符串枚举归一不崩
    assert "approval_id" not in data  # 审批单不漏进载荷
    for kw in (dict(space={"key": "EVIL"}), dict(type="blogpost"),
               dict(ancestors=[{"id": "9"}]), dict(version={"number": 9}),
               dict(status="bogus"), dict(parent_id=["9"]),
               dict(body_storage=["x"])):
        before = len(calls)
        with pytest.raises(ValueError):
            ad.create_page("T", "DOC", **kw)
        assert len(calls) == before  # 零调用拒绝
    with pytest.raises(ValueError):
        ad.create_page(["T"], "DOC")
    with pytest.raises(ValueError):
        ad.create_page("T", ["DOC"])
    with pytest.raises(ValueError):
        ad.create_page("T", "bad key!")


def test_update_and_list_shapes():
    ad, calls = _adapter({"id": "1", "space": {"key": "DOC"}})
    ad.update_page("1", "T", 3, approval_id="a")
    assert calls[-1][1]["data"]["version"]["number"] == 3
    assert "approval_id" not in calls[-1][1]["data"]
    for args, kw in ((("1", "T", "x"), {}),
                     (("1", "T", 3), dict(version={"number": 999})),
                     ((["1"], "T", 3), {})):
        with pytest.raises(ValueError):
            ad.update_page(*args, **kw)
    with pytest.raises(ValueError):
        ad.get_page(["1"])
    with pytest.raises(ValueError):
        ad.delete_page("x")
    ad2, calls2 = _adapter({"results": ["junk", {"id": "5"}],
                            "size": "1"})
    out = ad2.list_pages(limit=25)
    assert [p.id for p in out["pages"]] == ["5"]  # 坏行跳过不崩整表
    assert out["size"] == 1
    for kw in (dict(limit="x"), dict(limit=0), dict(limit=201),
               dict(start=-5), dict(status="bogus"),
               dict(type="bogus"), dict(expand="a;drop"),
               dict(spaceKey="EVIL")):
        with pytest.raises(ValueError):
            ad2.list_pages(**kw)


def test_search_cql_escaping():
    ad, calls = _adapter({"results": []})
    ad.search_by_title('x" or type=page', space_key="DOC")
    cql = calls[-1][1]["params"]["cql"]
    assert cql == 'title="x\\" or type=page" and space="DOC" ' \
                  'and type=page'
    with pytest.raises(ValueError):
        ad.search_by_title("T", type="page or type=blogpost")
    with pytest.raises(ValueError):
        ad.search(["cql"])
    with pytest.raises(ValueError):
        ad.search("cql", limit=True)


def test_labels_and_attachment_shapes():
    ad, calls = _adapter({"results": [{"name": "urgent"}]})
    labels = ad.add_labels("1", "urgent")  # 裸串是一个标签不逐字拆
    assert [label.name for label in labels] == ["urgent"]
    assert calls[-1][1]["data"] == [
        {"prefix": "global", "name": "urgent"}]
    for args, kw in ((("1", ["a b"]), {}), (("1", []), {}),
                     (("1", ["ok"]), dict(prefix="bogus")),
                     ((["1"], ["ok"]), {})):
        with pytest.raises(ValueError):
            ad.add_labels(*args, **kw)
    for kw in (dict(filename="../a.txt"), dict(filename="a/b.txt"),
               dict(file_data="notbytes"), dict(file_data=b""),
               dict(content_type="bogus"),
               dict(comment="x\r\nInjected: 1")):
        args = dict(container_id="1", filename="a.txt",
                    file_data=b"x")
        args.update(kw)
        with pytest.raises(ValueError):
            ad.create_attachment(**args)


def test_connect_identity_and_parse_garbage():
    ad, _ = _adapter({"accountId": "abc", "email": "a@b.co",
                      "displayName": "A"})
    assert ad.connect() is True
    for ret in ({"foo": 1}, {"accountId": ["x"]},
                {"accountId": "  "}, ["junk"]):
        bad, _ = _adapter(ret)
        with pytest.raises(IntegrationError):
            bad.connect()
        assert bad.is_connected() is False
    page = ad._parse_page({
        "id": ["1"], "title": ["T"], "type": "bogus",
        "status": "bogus", "space": "DOC", "ancestors": "x",
        "body": "x", "history": {"latest": "false"},
        "_links": {"webui": "javascript:alert(1)",
                   "tinyui": "/x/abc"},
        "version": {"number": "3"}})
    assert page.id == "" and page.title == ""
    assert page.type.value == "page" and page.status.value == "current"
    assert page.history_latest is False
    assert page.webui_url == "" and page.tinyui_url == "/x/abc"
    assert page.version_number == 3
    data = {"id": "1", "title": "T"}
    page2 = ad._parse_page(data)
    page2.extra["title"] = "HACK"
    assert data["title"] == "T"  # extra 深拷贝不别名
    assert ad._parse_page(["junk"]).id == ""
    assert ad._parse_space({"homepage": "x"}).homepage_id == ""
    att = ad._parse_attachment({"metadata": {"size": "abc"},
                                "history": "x"})
    assert att.file_size == 0
    direct = ConfluencePage(id=["1"], title=["T"],
                            status="bogus", history_latest="false")
    assert direct.id == "" and direct.title == ""
    assert direct.status is ConfluenceContentStatus.CURRENT
    assert direct.history_latest is False


def test_list_faces_bad_rows():
    for method, key in (("list_labels", "labels"),
                        ("list_comments", "comments"),
                        ("list_groups", "groups"),
                        ("list_attachments", "attachments"),
                        ("list_content_templates", "templates"),
                        ("list_spaces", "spaces")):
        ad, _ = _adapter({"results": ["junk", {}], "size": "x"})
        args = ("1",) if method in (
            "list_labels", "list_comments", "list_attachments") else ()
        out = getattr(ad, method)(*args)
        assert len(out[key]) == 1 and out["size"] == 0
    ad, _ = _adapter({"results": ["junk", {"user": "x"},
                                  {"user": {"accountId": "u1"}}]})
    users = ad.search_users()["users"]
    assert [u.account_id for u in users] == ["u1"]
    with pytest.raises(ValueError):
        ad.get_user()
    with pytest.raises(ValueError):
        ad.create_space("bad key!", "N")
    with pytest.raises(ValueError):
        ad.create_comment("1", ["body"])
