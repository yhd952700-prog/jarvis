"""tenant-check 20261228: encoded/separator/leading-mark shadow
tenant identities and ownership synonym gaps."""
from src.common.space_value import (
    ownership_meta_view, space_id_or_none, space_name_or_none)


def test_encoded_shadow_tenant_ids_refused():
    for bad in ("alice%3aads", "alice%2fbob", "%2e%2e%2falice",
                "tenant%3aacme", "alice%00bob", "alice%252fbob"):
        assert space_id_or_none(bad) is None, bad
    assert space_id_or_none("acme") == "acme"
    assert space_id_or_none("café") == "café"
    assert space_id_or_none("中文空间") == "中文空间"


def test_separator_split_secret_refused():
    for bad in ("s@k-1234567890abcdef", "sk#-1234567890abcdef",
                "sk+-1234567890abcdef", "sk=-1234567890abcdef",
                "sk~-1234567890abcdef"):
        assert space_id_or_none(bad) is None, bad
        assert space_name_or_none(bad + "1234") is None, bad


def test_leading_mark_name_refused():
    assert space_name_or_none("\u0301Acme") is None
    assert space_name_or_none("Acme") == "Acme"
    assert space_name_or_none("Café Co") == "Café Co"


def test_ownership_synonym_gaps_refused():
    for key in ("x-tenant-id", "x-space-id", "x-company-id",
                "namespace_id", "scope", "org", "team", "project",
                "group", "account", "owner", "user_id",
                "customer_id", "client_id", "organization",
                "organisation", "customer", "client"):
        assert ownership_meta_view({key: "x1"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {"space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
