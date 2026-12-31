"""company-check-h: identity/org-form ownership stems read
global, CJK-wrapped company names miss the duplicate key,
glued labelled PII/secret filenames ride rel paths."""
from src.common.space_value import (
    company_name_key, manifest_or_none, ownership_meta_view,
    rel_path_or_none)


def test_identity_and_org_form_ownership_stems_refused():
    for key in ("principal", "principal_id", "member_id",
                "employee_id", "staff_id", "person_id",
                "human_id", "identity_id", "subject_id",
                "actor_id", "worker_id", "operator_id",
                "admin_id", "manager_id", "chief_id",
                "ceo_id", "founder_id", "director_id",
                "controller_id", "proprietor_id",
                "shareholder_id", "stakeholder_id",
                "trustee_id", "nominee_id",
                "representative_id", "delegate_id",
                "proxy_id", "association_id", "society_id",
                "union_id", "guild_id", "chamber_id",
                "federation_id", "confederation_id",
                "alliance_id", "coalition_id",
                "consortium_id", "syndicate_id",
                "cartel_id", "trust_id", "foundation_id",
                "charity_id", "nonprofit_id",
                "cooperative_id", "collective_id",
                "institution_id", "agency_id", "bureau_id",
                "ministry_id", "authority_id",
                "government_id", "principal_name",
                "member_slug", "association_name",
                "xprincipal_id", "xassociation_id"):
        assert ownership_meta_view({key: "x"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == {
        "space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}
    assert ownership_meta_view({"author": "alice"}) == {
        "author": "alice"}
    assert ownership_meta_view({"token_count": 3}) == {
        "token_count": 3}


def test_cjk_wrapped_company_name_duplicate_key_folds():
    for shadow in ("【Acme】", "《Acme》", "「Acme」",
                   "〔Acme〕", "〈Acme〉", "『Acme』",
                   "Acme、", "Acme：", "Acme；"):
        assert company_name_key(shadow) == company_name_key(
            "Acme"), shadow
    assert company_name_key("Acme Corp") == "acme corp"
    assert company_name_key("!!!") == ""


def test_glued_labelled_pii_secret_paths_refused():
    for bad in ("信用分750.txt", "银行卡123456789.txt",
                "docs/信用分750.txt",
                "magiclinkabcdefghijklmnop.txt",
                "voteridABC123456.txt"):
        assert rel_path_or_none(bad) is None, bad
    assert manifest_or_none(["信用分750.txt"]) is None
    assert rel_path_or_none("notes.txt") == "notes.txt"
    assert rel_path_or_none(
        "password-manager.txt") == "password-manager.txt"
    assert rel_path_or_none(
        "author-alice.txt") == "author-alice.txt"
