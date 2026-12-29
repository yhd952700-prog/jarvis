"""company-check-e: QP-encoded identity, unicode dot/dash
second identity, ownership synonyms, garbage prefix hiding
true rows, layout shadow design keys, dept colon bypass."""
from src.common.space_value import (
    area_or_none, company_owner_or_none, company_row_out,
    department_or_none, manifest_or_none, office_layout_out,
    office_row_out, ownership_meta_view, rel_path_or_none,
    space_id_or_none, space_name_or_none,
)


def test_qp_encoded_identity_refused_vocab_reads_true():
    for bad in ("alice=26bob", "caf=C3=A9", "Acme=20Corp",
                "agent=3Aalice", "alice=2Ebob"):
        assert space_name_or_none(bad) is None, bad
        assert department_or_none(bad) is None, bad
    assert company_owner_or_none("alice=26bob") is None
    assert space_id_or_none("alice=26bob") is None
    assert rel_path_or_none("alice=26bob.txt") is None
    assert manifest_or_none(["alice=26bob.txt"]) is None
    assert office_layout_out({"style": "alice=26bob"}) == {}
    assert office_layout_out({"zones": {"alice=26bob": 1}}) == {}
    # Encoded vocabulary reads the true word, like entity/percent.
    assert area_or_none("=70rivate") == "private"
    assert area_or_none("shar=65d") == "shared"
    row = office_row_out({"office_id": "o1", "company_id": "c1",
                          "space_id": "s1", "status": "=72eady"})
    assert row["status"] == "ready"
    # Bare equals / ampersand prose keeps.
    assert space_name_or_none("a=b") == "a=b"
    assert space_name_or_none("AT&T") == "AT&T"
    assert rel_path_or_none("docs/report.txt") == "docs/report.txt"


def test_unicode_dot_dash_second_identity_refused():
    assert company_owner_or_none("alice。bob") is None
    assert company_owner_or_none("agent。alice") is None
    for dash in ("‐", "‑", "–", "—", "−"):
        assert company_owner_or_none(f"alice{dash}bob") is None
        assert space_id_or_none(f"alice{dash}bob") is None
    assert space_name_or_none("agent。alice") is None
    assert space_name_or_none("space。acme") is None
    # Typographic dash in a display name and bare identities keep.
    assert space_name_or_none("Acme‐Corp") == "Acme‐Corp"
    assert company_owner_or_none("alice-bob") == "alice-bob"
    assert space_id_or_none("alice-bob") == "alice-bob"
    assert space_name_or_none("Team Alpha") == "Team Alpha"


def test_ownership_synonyms_refused():
    for key in ("parent_company_id", "holding_company_id",
                "affiliate_id", "franchise_id", "brand_id",
                "store_id", "merchant_id", "seller_id",
                "vendor_id", "partner_id", "supplier_id",
                "factory_id", "firm_slug", "enterprise_ref",
                "business_uuid", "corp_code", "division_key",
                "branch_slug", "department_ref", "unit_uuid",
                "subsidiary_code", "holding_key"):
        assert ownership_meta_view({key: "x"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {"space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}


def test_garbage_prefix_does_not_hide_true_row_meta():
    row = {f"junk{i}": i for i in range(5000)}
    row.update(company_id="c1", name="Acme", owner="alice")
    out = company_row_out(row)
    assert out is not None and out["company_id"] == "c1"
    meta = {f"junk{i}": i for i in range(5000)}
    meta["space_id"] = "s1"
    view = ownership_meta_view(meta)
    assert view is not None and view["space_id"] == "s1"


def test_layout_shadow_design_key_refuses_whole():
    assert office_layout_out(
        {"theme&#95;color": "red", "scale": 2}) == {}
    assert office_layout_out(
        {"theme%5fcolor": "red", "scale": 2}) == {}
    assert office_layout_out({"Scale": 2, "theme_color": "red"}) == {}
    assert office_layout_out(
        {"theme_color": "red", "scale": 2}) == {
            "theme_color": "red", "scale": 2}


def test_department_colon_fallback_same_judgement():
    for bad in ("Team: alice%26bob", "Team: alice=26bob",
                "Team: agent.alice", "Team: agent:alice",
                "Team: agent。alice", "Team: null",
                "Team: undefined"):
        assert department_or_none(bad) is None, bad
    assert department_or_none("Team: Alpha") == "Team: Alpha"
    assert department_or_none(
        "Sales Team: Alpha") == "Sales Team: Alpha"
