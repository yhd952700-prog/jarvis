"""Company-check-d: separator/encoded namespace owners and
labels, PUA layout/path text, company-synonym ownership keys.
"""
import pytest

from src.common.space_value import (
    company_owner_or_none, company_row_out, department_or_none,
    manifest_or_none, office_layout_out, ownership_meta_view,
    rel_path_or_none, space_id_or_none, space_name_or_none)
from src.company_space.store import CompanySpaceStore


def test_separator_encoded_namespace_owner_refused():
    for bad in ("agent.alice", "agent;alice", "agent@alice",
                "agent%3Aalice", "human.alice", "owner;alice",
                "space@alice", "company.alice", "system;alice",
                "admin@alice"):
        assert company_owner_or_none(bad) is None, bad
    base = {"company_id": "co-1", "name": "Acme",
            "created_at": 1.0}
    assert company_row_out({**base, "owner": "agent.alice"}) \
        is None
    # Natural dashed/underscored/spaced principals and emails
    # keep (permission-check-g precedent).
    assert company_owner_or_none("agent-alice") == "agent-alice"
    assert company_owner_or_none("alice smith") == "alice smith"
    assert company_owner_or_none("alice@acme.com") \
        == "alice@acme.com"
    assert company_owner_or_none("café") == "café"


def test_namespace_label_and_id_refused():
    for bad in ("agent:alice", "agent.alice", "agent;alice",
                "agent@alice", "space:acme", "company:acme",
                "system:acme", "owner:alice"):
        assert space_name_or_none(bad) is None, bad
        assert department_or_none(bad) is None, bad
    for bad in ("agent.alice", "agent;alice", "agent@alice"):
        assert space_id_or_none(bad) is None, bad
    assert space_name_or_none("Team Alpha") == "Team Alpha"
    assert space_name_or_none("Space X") == "Space X"
    assert department_or_none("工程部") == "工程部"
    assert space_id_or_none("space-a") == "space-a"
    assert space_id_or_none("agent-alice") == "agent-alice"


def test_pua_unassigned_layout_and_path_refused():
    assert office_layout_out(
        {"theme_color": "\ue000red"}) == {}
    assert office_layout_out(
        {"theme_color": "\u0378red"}) == {}
    assert office_layout_out(
        {"zones": [{"name": "a\ue000b"}]}) == {}
    assert office_layout_out(
        {"theme_color": "red"}) == {"theme_color": "red"}
    assert rel_path_or_none("\ue000file.txt") is None
    assert rel_path_or_none("file\u0378.txt") is None
    assert manifest_or_none(["a.txt", "a\ue000.txt"]) is None
    assert rel_path_or_none("docs/café.txt") == "docs/café.txt"


def test_company_synonym_ownership_keys_refused():
    for key in ("firm_id", "enterprise_id", "business_id",
                "corp_id", "corporation_id", "holding_id",
                "subsidiary_id", "division_id", "branch_id",
                "department_id", "unit_id", "x-firm-id",
                "firmId"):
        assert ownership_meta_view(
            {key: "sp-1", "note": "x"}) is None, key
    assert ownership_meta_view(
        {"space_id": "sp-1", "note": "x"}) == {
            "space_id": "sp-1", "note": "x"}


def test_store_create_namespace_owner_label_refused(tmp_path):
    store = CompanySpaceStore(str(tmp_path / "t.db"))
    with pytest.raises(ValueError):
        store.create_company("Acme", "agent.alice")
    with pytest.raises(ValueError):
        store.create_company("agent:alice", "alice")
    made = store.create_company("Acme", "alice")
    with pytest.raises(ValueError):
        store.rename_company(made["company_id"], "space:acme",
                             ["alice"])
    assert store.list_companies("alice")[0]["name"] == "Acme"
