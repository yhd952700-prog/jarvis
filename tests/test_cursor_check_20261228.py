"""Cursor-check 20261228 guards: shadow/invisible/secret cursors."""
import pytest

from src.common.airtable_value import airtable_cursor_or_none
from src.common.crm_value import crm_cursor_or_none, crm_page
from src.common.enterprise_value import ent_cursor
from src.common.notion_value import ntn_page
from src.common.page_value import page_cursor_or_raise, stripe_page_params
from src.common.slack_value import slk_page

BAD = ["abc\u202edef", "abc\u200bdef", "abc\u00a0def",
       "abc\u3164def", "abc\ufffedef", "...",
       "sk-live-" + "A" * 16, "sk-live-AAAA-AAAA-AAAA",
       "\u0430bc123", "abc def"]


class Evil(str):
    def strip(self, *a):
        raise AssertionError("evil strip ran")


def test_write_faces_reject_shadow_secret_evil():
    for bad in BAD:
        with pytest.raises(ValueError):
            page_cursor_or_raise(bad)
        with pytest.raises(ValueError):
            crm_cursor_or_none(bad)
        with pytest.raises(ValueError):
            airtable_cursor_or_none(bad)
        assert ent_cursor(bad) is None
    for fn in (page_cursor_or_raise, crm_cursor_or_none,
               airtable_cursor_or_none):
        with pytest.raises(ValueError):
            fn(Evil("abc123"))
    assert ent_cursor(Evil("abc123")) is None
    with pytest.raises(ValueError):
        stripe_page_params(10, {"starting_after": BAD[0]})


def test_shadow_spelling_one_identity_legit_kept():
    assert page_cursor_or_raise("\uff41\uff42\uff43\uff11\uff12\uff13") == "abc123"
    assert crm_cursor_or_none("  abc123  ") == "abc123"
    assert airtable_cursor_or_none("café-123") == "café-123"
    assert ent_cursor("a+b/c=") == "a+b/c="
    assert crm_cursor_or_none("") is None
    assert airtable_cursor_or_none(None) is None


def test_read_faces_bad_cursor_reads_none_not_crash():
    for bad in BAD:
        assert crm_page({"results": [], "paging": {
            "next": {"after": bad}}}) == ([], None, False)
        assert slk_page({"members": [], "response_metadata": {
            "next_cursor": bad}}, "members") == ([], None)
        assert ntn_page({"results": [], "next_cursor": bad,
                         "has_more": True}) == ([], None, True)
    assert crm_page({"results": [], "paging": {"next": {
        "after": "\uff41bc123"}}})[1] == "abc123"


def test_linear_monday_cursor_faces_judged():
    from src.integrations.linear_adapter import LinearAdapter
    from src.integrations.monday_adapter import MondayAdapter

    lin = LinearAdapter.__new__(LinearAdapter)
    lin._cached_issues = {}
    seen = {}

    def fake_graphql(query, variables):
        seen.update(variables)
        return {"data": {"issues": {"nodes": [], "totalCount": 0,
                "pageInfo": {"endCursor": BAD[6],
                             "hasNextPage": "false"}}}}
    lin._graphql = fake_graphql
    out = lin.list_issues(after="\uff41bc123")
    assert seen["after"] == "abc123"
    assert out["page_info"]["endCursor"] is None
    assert out["page_info"]["hasNextPage"] is False
    with pytest.raises(ValueError):
        lin.list_issues(after=BAD[0])

    mon = MondayAdapter.__new__(MondayAdapter)
    mon._cached_items = {}
    mon._graphql = lambda q, v: {"data": {"boards": [
        {"items_page": {"items": [], "cursor": {"x": "y"}}}]}}
    assert mon.list_items("123")["cursor"] is None
    mon._graphql = lambda q, v: {"data": {"boards": [
        {"items_page": {"items": [], "cursor": "\uff41bc123"}}]}}
    assert mon.list_items("123")["cursor"] == "abc123"


def test_dropbox_cursor_delegates():
    from src.common.dropbox_value import (dbx_cursor_or_raise,
                                          dbx_cursor_value)
    for bad in BAD:
        assert dbx_cursor_value(bad) is None
        with pytest.raises(ValueError):
            dbx_cursor_or_raise(bad)
    assert dbx_cursor_value("\uff41bc123") == "abc123"
