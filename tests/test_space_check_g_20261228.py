"""space-check-g: space-token namespace/leet/variant labels,
namespace shadow keys in ownership meta and rows."""
from src.common.space_value import (
    auth_space_row_out, binding_row_out, company_row_out,
    department_or_none, office_layout_out, office_row_out,
    ownership_meta_view, space_name_or_none,
)


def test_space_token_shadow_labels_refused():
    for bad in ("lead human\u5bc6alice", "teacher account:alice",
                "team nu11", "team gl0bal_legacy",
                "lead alice\u2022bob"):
        assert space_name_or_none(bad) is None, bad
        assert department_or_none(bad) is None, bad
        assert office_layout_out(
            {"zones": {"label": bad}}) == {}, bad
    # Ordinary multi-word labels keep.
    assert space_name_or_none("Acme Corp") == "Acme Corp"
    assert space_name_or_none("Alice Smith") == "Alice Smith"
    assert space_name_or_none("read:docs guide") == \
        "read:docs guide"
    assert space_name_or_none("caf\u00e9 \u2605") == \
        "caf\u00e9 \u2605"
    assert space_name_or_none("sales, ops") == "sales, ops"
    assert department_or_none("Team: Alpha") == "Team: Alpha"
    assert office_layout_out(
        {"zones": {"label": "hello world"}}) == \
        {"zones": {"label": "hello world"}}
    assert office_layout_out(
        {"zones": {"label": "alice@example.com"}}) == \
        {"zones": {"label": "alice@example.com"}}


def test_namespace_shadow_ownership_keys_refused():
    for key in ("account:space_id", "human\u5bc6space_id",
                "person:company_id", "worker:agent_id",
                "4ccount:space_id"):
        assert ownership_meta_view({key: "s1"}) is None, key
        assert ownership_meta_view(
            {"space_id": "s1", key: "s2"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == \
        {"space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view({"account:note": "hi"}) == \
        {"account:note": "hi"}
    assert ownership_meta_view({"read:docs": "hi"}) == \
        {"read:docs": "hi"}


def test_namespace_shadow_row_keys_refused():
    for key in ("account:owner", "human\u5bc6owner",
                "account:name", "account:space_id"):
        row = {"space_id": "s1", "company_id": "c1",
               "name": "Acme", "owner": "alice", key: "mallory"}
        assert auth_space_row_out(row) is None, key
        assert company_row_out(row) is None, key
        # Shadow key first is the same second declaration.
        row2 = {key: "mallory", "space_id": "s1",
                "company_id": "c1", "name": "Acme",
                "owner": "alice"}
        assert auth_space_row_out(row2) is None, key
    row = {"space_id": "s1", "company_id": "c1",
           "name": "Acme", "owner": "alice",
           "read:docs": "guide"}
    assert auth_space_row_out(row)["owner"] == "alice"
    binding = {"bot_id": "b1", "company_id": "c1",
               "space_id": "s1", "department": "Sales",
               "account:space_id": "s2"}
    assert binding_row_out(binding) is None
    office = {"office_id": "o1", "company_id": "c1",
              "space_id": "s1", "account:space_id": "s2"}
    assert office_row_out(office) is None
