"""Leet reserved identity refused on identity faces (cluster5).

Token/auth faces already refused nu11/gl0bal_legacy; display,
identity-text, account-row, metadata-key and permission faces
in identity_value only judged the exact spelling, and display
also let human:alice ride. Judgement delegates to the catalog
leet authority; real names and namespace scopes keep.
"""
from src.common.identity_value import (
    account_row_text_or_default,
    display_name_or_none,
    identity_text_or_empty,
    metadata_or_none,
    permission_or_none,
)

LEET = ["nu11", "n0ne", "undef1ned", "gl0bal_legacy",
        "__unassign3d__"]


def test_leet_reserved_refused_identity_faces():
    for value in LEET:
        assert display_name_or_none(value) is None, value
        assert identity_text_or_empty(value) == "", value
        assert account_row_text_or_default(value, "d") == "d", value
        assert metadata_or_none({value: 1}) is None, value
        assert permission_or_none(value) is None, value


def test_human_namespace_display_refused():
    assert display_name_or_none("human:alice") is None
    assert identity_text_or_empty("human:alice") == ""


def test_real_names_and_scopes_keep():
    for value in ["Alice", "a1ice", "null corp"]:
        assert display_name_or_none(value) == value
        assert identity_text_or_empty(value) == value
    assert permission_or_none("account:read") == "account:read"
    assert permission_or_none("read:docs") == "read:docs"
    assert permission_or_none("*") == "*"
    assert metadata_or_none({"account:read": 1}) == {
        "account:read": 1}
