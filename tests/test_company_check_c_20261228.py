"""Company-check-c: reserved placeholder names/owners/departments."""
import pytest

from src.common.space_value import (
    binding_row_out, company_row_out, department_or_none,
    space_name_or_none)
from src.company_space.store import CompanySpaceStore


def test_reserved_placeholder_company_names_refused():
    for bad in ("null", "none", "undefined", "n/a", "N/A",
                "ｎull", "global_legacy", "role:admin"):
        assert space_name_or_none(bad) is None, bad
    assert space_name_or_none("Acme") == "Acme"
    assert space_name_or_none("café 团队") == "café 团队"
    assert space_name_or_none("null corp") == "null corp"


def test_reserved_or_homoglyph_owner_rows_skipped():
    base = {"company_id": "co-1", "name": "Acme",
            "created_at": 1.0}
    for bad in ("null", "none", "undefined", "аlice"):
        assert company_row_out({**base, "owner": bad}) is None, bad
    assert company_row_out({**base, "owner": "alice"})["owner"] \
        == "alice"


def test_reserved_department_refused():
    assert department_or_none("null") is None
    assert department_or_none("工程部") == "工程部"
    row = {"bot_id": "b1", "company_id": "co-1",
           "space_id": "sp-1", "department": "undefined",
           "created_at": 1.0}
    assert binding_row_out(row) is None


def test_store_create_rename_reserved_refused(tmp_path):
    store = CompanySpaceStore(str(tmp_path / "t.db"))
    with pytest.raises(ValueError):
        store.create_company("null", "alice")
    with pytest.raises(ValueError):
        store.create_company("Acme", "null")
    with pytest.raises(ValueError):
        store.create_company("Acme", "аlice")
    made = store.create_company("Acme", "alice")
    with pytest.raises(ValueError):
        store.rename_company(made["company_id"], "undefined",
                             ["alice"])
    assert store.list_companies("alice")[0]["name"] == "Acme"
