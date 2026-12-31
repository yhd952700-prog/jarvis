"""space-check-f: wrapped/overlay/non-ASCII-namespace labels,
bare-email owner, leet layout secret keys, wrapped/leet
vocabulary, wrapped paths, ownership synonyms/leet keys,
leet shadow row keys."""
from src.common.space_value import (
    area_or_none, auth_space_row_out, company_owner_or_none,
    department_or_none, office_layout_out, office_row_out,
    ownership_meta_view, rel_path_or_none, space_id_or_none,
    space_name_or_none,
)


def test_wrapped_overlay_namespace_labels_refused():
    for bad in ("[Acme]", "«Acme»", "Acme•", "Acme。",
                "a\u0336cme", "human密alice", "role😀alice"):
        assert space_name_or_none(bad) is None, bad
        assert department_or_none(bad) is None, bad
    assert company_owner_or_none("human密alice") is None
    for bad in ("alice•bob", "a\u0336lice", "human密alice"):
        assert space_id_or_none(bad) is None, bad
    # Ordinary labels keep.
    assert space_name_or_none("Acme Corp") == "Acme Corp"
    assert space_name_or_none("café") == "café"
    assert space_name_or_none("AT&T") == "AT&T"
    assert space_name_or_none("sales, ops") == "sales, ops"
    assert space_id_or_none("s1") == "s1"
    assert company_owner_or_none("alice") == "alice"


def test_bare_email_owner_kept():
    assert company_owner_or_none("alice@example.com") == \
        "alice@example.com"
    row = {"space_id": "s1", "company_id": "c1", "name": "Acme",
           "owner": "alice@example.com"}
    assert auth_space_row_out(row)["owner"] == "alice@example.com"


def test_layout_leet_secret_keys_refused():
    for key in ("passw0rd", "s3cret", "api-k3y", "t0ken",
                "magic_link", "invite_code"):
        assert office_layout_out({"zones": {key: "x"}}) == {}, key
    assert office_layout_out({"zones": {"token_count": 3}}) == \
        {"zones": {"token_count": 3}}
    assert office_layout_out({"zones": {"author": "alice"}}) == \
        {"zones": {"author": "alice"}}


def test_wrapped_leet_vocabulary_reads_true():
    assert area_or_none("[private]") == "private"
    assert area_or_none("pr1vate") == "private"
    assert area_or_none("private。") == "private"
    assert area_or_none("«shared»") == "shared"
    assert area_or_none("sh4red") == "shared"
    assert area_or_none("public") is None
    for raw, want in (("[ready]", "ready"), ("r34dy", "ready"),
                      ("ready。", "ready"), ("f41led", "failed")):
        row = {"office_id": "o1", "company_id": "c1",
               "space_id": "s1", "status": raw}
        assert office_row_out(row)["status"] == want, raw


def test_wrapped_variant_paths_refused():
    for bad in ("[alice].txt", "alice•bob.txt", "a\u0336.txt",
                "docs/[report].txt"):
        assert rel_path_or_none(bad) is None, bad
    assert rel_path_or_none("docs/report.txt") == "docs/report.txt"
    assert rel_path_or_none("café.txt") == "café.txt"


def test_ownership_synonyms_and_leet_keys_refused():
    for key in ("parent_id", "affiliate_slug", "merchant_key",
                "seller_ref", "space_1d", "sp4ce_id",
                "comp4ny_id"):
        assert ownership_meta_view({key: "x"}) is None, key
    assert ownership_meta_view({"space_id": "s1"}) == \
        {"space_id": "s1"}
    assert ownership_meta_view({"note": "hi"}) == {"note": "hi"}


def test_leet_row_shadow():
    row = {"space_id": "s1", "company_id": "c1", "name": "Acme",
           "owner": "alice", "0wner": "mallory"}
    assert auth_space_row_out(row) is None
    row = {"space_id": "s1", "company_id": "c1", "name": "Acme",
           "owner": "alice"}
    assert auth_space_row_out(row)["owner"] == "alice"
