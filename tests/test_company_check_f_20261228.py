"""company-check-f: bare/new company ownership stems read
global, PII keys ride office layout, labelled PII/synonym
secret filenames ride rel paths, wrapped/variant company
names miss the duplicate key."""
from src.common.space_value import (
    company_name_key, manifest_or_none, office_layout_out,
    ownership_meta_view, rel_path_or_none)


def test_bare_and_new_company_ownership_stems_refused():
    for key in ("holding", "subsidiary", "affiliate", "parent",
                "brand", "store", "merchant", "seller", "vendor",
                "partner", "supplier", "factory", "franchise",
                "shop", "manufacturer", "distributor", "reseller",
                "enterprise", "firm", "business", "corp",
                "corporation", "division", "branch", "department",
                "unit", "conglomerate", "employer", "entity",
                "franchisee_id", "licensee_id", "dealer_id",
                "retailer_id", "wholesaler_id",
                "conglomerate_id", "acquirer_id", "employer_id",
                "headquarters_id", "hq_id", "legal_entity_id",
                "entity_id", "ultimate_parent_id",
                "root_company_id", "top_company_id",
                "owner_company_id", "owning_company_id",
                "controlling_company_id", "acquiring_company_id",
                "registered_company_id", "incorporation_id",
                "franchisee_slug", "dealer_slug",
                "licensee_name", "conglomerate_name",
                "xfranchisee_id", "xdealer_id", "xparent_id",
                "xholding_id", "parent_company",
                "parent_company_name", "holding_company_name",
                "parent_name", "affiliate_name", "merchant_name",
                "brand_name", "store_name", "parent_title",
                "parent_handle", "parent_urn", "parent_arn"):
        assert ownership_meta_view({key: "x"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {
        "space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view({"author": "alice"}) == {
        "author": "alice"}
    assert ownership_meta_view({"token_count": 3}) == {
        "token_count": 3}


def test_layout_pii_keys_refused():
    for key in ("身份证号", "手机号", "voter_id",
                "credit_score", "sexual_orientation",
                "hiv_status", "电表号", "信用分",
                "交易流水号", "marriage_certificate",
                "alarm_code"):
        assert office_layout_out(
            {"zones": {key: "110101199001011234"}}) == {}, key
    assert office_layout_out(
        {"zones": {"author": "alice"}}) == {
            "zones": {"author": "alice"}}
    assert office_layout_out(
        {"zones": {"token_count": 3}}) == {
            "zones": {"token_count": 3}}
    assert office_layout_out({"style": "password manager"}) == {
        "style": "password manager"}


def test_labelled_pii_and_synonym_secret_paths_refused():
    for bad in ("身份证号-110101199001011234.txt",
                "docs/身份证号-110101199001011234.txt",
                "voter-id-ABC123456.txt",
                "credit-score-750.txt",
                "invite_code-abcdefghijklmnop.txt",
                "magic_link-abcdefghijklmnop.txt"):
        assert rel_path_or_none(bad) is None, bad
    assert manifest_or_none(
        ["身份证号-110101199001011234.txt"]) is None
    assert rel_path_or_none("notes.txt") == "notes.txt"
    assert rel_path_or_none(
        "password-manager.txt") == "password-manager.txt"
    assert rel_path_or_none(
        "credit-score-explained.txt") == (
            "credit-score-explained.txt")


def test_wrapped_variant_company_name_duplicate_key_folds():
    for shadow in ("[Acme]", "«Acme»", "(Acme)", "Acme•",
                   "Acme。"):
        assert company_name_key(shadow) == company_name_key(
            "Acme"), shadow
    for shadow in ("alice•bob", "alice⁄bob", "alice⧵bob"):
        assert company_name_key(shadow) == company_name_key(
            "alice.bob"), shadow
    assert company_name_key("Acme Corp") == "acme corp"
    assert company_name_key("!!!") == ""
