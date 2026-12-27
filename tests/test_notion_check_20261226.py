"""notion-check 20261226 守卫：Notion 适配器本体判定。

登记 docs/NOTION-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.notion_adapter import (
    BlockType, DatabaseQueryFilter, NotionAdapter,
    NotionObjectType, NotionPage, NotionUser, RichText,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.notion_connect import (
    get_notion_page, search_notion,
)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    config = IntegrationConfig(
        name="notion", base_url="https://api.notion.com/v1/",
        auth_type=AuthType.BEARER_TOKEN, access_token="x")
    ad = NotionAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(method, path, params=None, json_body=None):
        calls.append((method, path, params, json_body))
        return ret if ret is not None else {}

    ad._api_call = fake
    return ad, calls


def test_connect_identity_cleaning():
    ad, _ = _adapter({"id": ["bot"], "bot": "x"})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._bot_id is None
    ad, _ = _adapter({"id": "bot1", "bot": {
        "workspace_name": {"x": 1}, "workspace_id": ["w"]}})
    assert ad.connect() is True
    assert ad._bot_id == "bot1"
    assert ad._workspace_name is None
    assert ad._workspace_id is None
    info = ad.get_workspace_info()
    assert info["bot_id"] == "bot1" and info["workspace_id"] == ""


def test_write_shape_zero_call():
    ad, calls = _adapter({"results": []})
    for fn in (
            lambda: ad.get_database(["id"]),
            lambda: ad.query_database("d", filter_obj="x"),
            lambda: ad.query_database("d", sorts="x"),
            lambda: ad.query_database("d", sorts=["x"]),
            lambda: ad.query_database("d", page_size="x"),
            lambda: ad.query_database("d", page_size=True),
            lambda: ad.query_database("d", page_size=0),
            lambda: ad.query_database("d", start_cursor=123),
            lambda: ad.create_database(["p"], "t", {"a": {}}),
            lambda: ad.create_database("p", ["t"], {"a": {}}),
            lambda: ad.create_database("p", "t", []),
            lambda: ad.create_database("p", "t", {}),
            lambda: ad.create_database(
                "p", "t", {"a": {}}, icon="x"),
            lambda: ad.update_database("d"),
            lambda: ad.create_page_in_database(
                "d", {}, children="x"),
            lambda: ad.create_page_as_child("p", "t",
                                            children=[1]),
            lambda: ad.update_page_properties("p", {}),
            lambda: ad.update_page_properties(
                "p", {}, archived="false"),
            lambda: ad.append_block_children("b", "x"),
            lambda: ad.append_block_children("b", []),
            lambda: ad.append_block_children(
                "b", [{"type": "paragraph"}], after=["x"]),
            lambda: ad.update_block("b"),
            lambda: ad.update_block("b", "banana", {}),
            lambda: ad.update_block("b", "paragraph", "x"),
            lambda: ad.update_block("b", archived="false"),
            lambda: ad.append_paragraph("p", ["t"]),
            lambda: ad.append_paragraph("p", "t",
                                        color="banana"),
            lambda: ad.append_heading("p", "t", level="x"),
            lambda: ad.append_heading("p", "t", level=True),
            lambda: ad.append_bulleted_list("p", []),
            lambda: ad.append_bulleted_list("p", [1]),
            lambda: ad.append_code_block("p", "c",
                                         language="a b"),
            lambda: ad.search(["q"]),
            lambda: ad.search("q", object_type="page"),
            lambda: ad.search("q", sort_direction="banana"),
            lambda: ad.search("q", sort_timestamp="banana"),
            lambda: ad.list_users(page_size=-1),
            lambda: ad.get_user("a/b"),
            lambda: ad.get_page_property("p", ["x"])):
        calls.clear()
        with pytest.raises(ValueError):
            fn()
        assert calls == []


def test_write_payload_clean():
    ad, calls = _adapter({"results": [], "next_cursor": "c2",
                          "has_more": True})
    pages, cursor, more = ad.query_database(
        "d1", filter_obj={"property": "Name"},
        sorts=[{"property": "Name"}], page_size=10)
    assert pages == [] and cursor == "c2" and more is True
    assert calls[0][3]["page_size"] == 10
    ad.append_bulleted_list("p1", "abc")
    children = calls[-1][3]["children"]
    assert len(children) == 1
    assert children[0]["bulleted_list_item"][
        "rich_text"][0]["text"]["content"] == "abc"
    ad.search("", object_type=NotionObjectType.PAGE)
    assert calls[-1][3]["filter"]["value"] == "page"
    ad.update_block("b1", BlockType.PARAGRAPH,
                    {"rich_text": []})
    assert "paragraph" in calls[-1][3]


def test_rich_text_and_filter_direct():
    for fn in (lambda: RichText(text=["x"]),
               lambda: RichText(text="x", bold="false"),
               lambda: RichText(text="x", color="banana"),
               lambda: RichText(
                   text="x", href="javascript:alert(1)"),
               lambda: RichText(
                   text="x", href="https://u:p@e.com/"),
               lambda: DatabaseQueryFilter(
                   ["p"], "rich_text", "equals", "v"),
               lambda: DatabaseQueryFilter(
                   "p", "a b", "equals", "v"),
               lambda: DatabaseQueryFilter(
                   "p", "rich_text", "equals", object())):
        with pytest.raises(ValueError):
            fn()
    rt = RichText(text="x", bold=True, color="blue",
                  href="https://example.com/")
    assert rt.to_dict()["annotations"]["bold"] is True
    flt = DatabaseQueryFilter("Name", "rich_text",
                              "equals", "v")
    assert flt.to_dict() == {"property": "Name",
                             "rich_text": {"equals": "v"}}


def test_read_rows_cleaning():
    ad, _ = _adapter({"results": [
        "bad", {"id": ["x"]},
        {"id": "p1", "url": "javascript:alert(1)",
         "archived": "false", "parent": "x",
         "properties": {"Name": {"type": "title", "title": [
             {"plain_text": 123}, {"plain_text": "Hi"}]},
                        "Bad": "x"}},
    ], "next_cursor": 123, "has_more": "false"})
    pages, cursor, more = ad.query_database("d1")
    assert len(pages) == 1 and pages[0].title == "Hi"
    assert pages[0].url == "" and pages[0].archived is False
    assert cursor is None and more is False
    pages[0].extra["id"] = "mutated"
    assert pages[0].id == "p1"


def test_read_block_user_cleaning():
    ad, _ = _adapter({"results": [
        "bad",
        {"id": "b1", "type": "unknown_type",
         "has_children": "false", "parent": "x"},
        {"id": "b2", "type": "paragraph", "parent": {
            "page_id": ["p"]},
         "paragraph": {"rich_text": [
             "bad", {"plain_text": "hello", "annotations": {
                 "bold": "false", "color": "banana"}}]}},
    ]})
    blocks, _, _ = ad.get_block_children("p1")
    assert [b.id for b in blocks] == ["b1", "b2"]
    assert blocks[0].has_children is False
    assert blocks[1].rich_text[0].text == "hello"
    assert blocks[1].rich_text[0].bold is False
    assert blocks[1].rich_text[0].color == "default"
    ad, _ = _adapter({"id": "u1", "name": {"x": 1},
                      "type": "bogus", "person": "x",
                      "avatar_url": "javascript:x"})
    user = ad.get_user("u1")
    assert user.name == "" and user.user_type == "person"
    assert user.email == "" and user.avatar_url == ""


def test_dataclass_direct_cleaning():
    page = NotionPage(id=["x"], url="javascript:x",
                      title={"t": 1}, archived="false",
                      properties="x", extra={"a": {"b": 1}})
    assert page.id == "" and page.url == ""
    assert page.title == "" and page.archived is False
    assert page.properties == {}
    page.extra["a"]["b"] = 2
    user = NotionUser(id="u1", name=["n"], user_type="bogus",
                      avatar_url="javascript:x")
    assert user.name == "" and user.user_type == "person"
    assert user.avatar_url == ""
    ad, _ = _adapter()
    bad = NotionPage(id="p1", properties={"N": "x"})
    assert ad.extract_title_from_page(bad) == ""


def test_connect_surface_cleaning():
    class _Client:
        def search_pages(self, query, page_size=20):
            return [NotionPage(id="p1", title="T",
                               url="https://notion.so/p1")], None, False

        def search_databases(self, query, page_size=20):
            return [], None, False

        def get_page(self, page_id):
            return NotionPage(id=page_id, title="T",
                              properties={"a": 1})

    out = search_notion("q", client=_Client(), page_size=5)
    assert out["status"] == "ok"
    assert out["pages"][0]["id"] == "p1"
    for bad in (lambda: search_notion(["q"], client=_Client()),
                lambda: search_notion("q", client=_Client(),
                                      page_size="x")):
        out = bad()
        assert out["status"] == "error" and out["pages"] == []
    out = get_notion_page("p1", client=_Client())
    assert out["properties"] == {"a": 1}
    with pytest.raises(ValueError):
        get_notion_page(["p"], client=_Client())
