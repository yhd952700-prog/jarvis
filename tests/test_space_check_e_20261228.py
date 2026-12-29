"""space-check-e: entity labels, filler labels, dept colon
bypass, layout secret keys, encoded vocabulary, garbage
punctuation keys hiding true rows."""
from src.common.space_value import (
    area_or_none, auth_space_row_out, company_owner_or_none,
    department_or_none, legacy_member_row_out, manifest_or_none,
    office_layout_out, office_row_out, ownership_meta_view,
    rel_path_or_none, space_name_or_none,
)

QP_SECRET = "=73k-" + "1" * 20


def test_entity_label_owner_path_layout_refused():
    for bad in ("alice&ampbob", "alice&copybob", "caf&eacute;"):
        assert space_name_or_none(bad) is None
        assert department_or_none(bad) is None
    assert company_owner_or_none("alice&ampbob") is None
    assert rel_path_or_none("alice&ampbob.txt") is None
    assert manifest_or_none(["alice&ampbob.txt"]) is None
    assert office_layout_out({"style": "alice&ampbob"}) == {}
    assert office_layout_out({"zones": {"alice&ampbob": 1}}) == {}
    # Bare ampersand prose keeps.
    assert space_name_or_none("AT&T") == "AT&T"
    assert space_name_or_none("fish & chips") == "fish & chips"
    assert company_owner_or_none("alice") == "alice"
    assert rel_path_or_none("docs/report.txt") == "docs/report.txt"


def test_filler_label_refused():
    for filler in ("\u17b4", "\u17b5", "\u3164", "\u2800"):
        assert space_name_or_none("Acme" + filler) is None
        assert department_or_none("Sales" + filler) is None
    assert space_name_or_none("café") == "café"


def test_department_colon_prose_no_bypass():
    assert department_or_none("Team: Alpha") == "Team: Alpha"
    assert department_or_none("Sales Team: Alpha") == \
        "Sales Team: Alpha"
    assert department_or_none(f"Team: {QP_SECRET}") is None
    assert department_or_none("Team: alice&ampbob") is None
    assert department_or_none("Team: caf&eacute;") is None


def test_layout_secret_synonym_and_encoded_keys_refused():
    for key in ("jwt", "api_key", "apikey2", "database_url",
                "&#97;pi_key", "%61pi_key", "password"):
        assert office_layout_out({"zones": {key: "x"}}) == {}
    assert office_layout_out({"zones": {"token_count": 3}}) == \
        {"zones": {"token_count": 3}}
    assert office_layout_out({"theme_color": "red"}) == \
        {"theme_color": "red"}


def test_encoded_vocabulary_reads_true_word():
    row = {"office_id": "o1", "company_id": "c1",
           "space_id": "s1", "status": "r&#101;ady"}
    assert office_row_out(row)["status"] == "ready"
    row["status"] = "f%61iled"
    assert office_row_out(row)["status"] == "failed"
    assert area_or_none("pr&#105;vate") == "private"
    assert area_or_none("sh%61red") == "shared"
    member = legacy_member_row_out(
        {"space_id": "s1", "principal": "alice",
         "role": "own&#101;r"})
    assert member["role"] == "owner"
    assert area_or_none("public") is None


def test_garbage_punctuation_keys_do_not_hide_true():
    row = {"space_id": "s1", "company_id": "c1", "name": "Acme",
           "owner": "alice", "!!!": 1, "???": 2}
    assert auth_space_row_out(row)["space_id"] == "s1"
    meta = ownership_meta_view(
        {"!!!": 1, "???": 2, "space_id": "s1"})
    assert meta == {"space_id": "s1"}
    assert office_layout_out(
        {"theme_color": "red", "!!!": 1, "???": 2}) == \
        {"theme_color": "red"}
    assert office_layout_out(
        {"zones": {"desk": 1, "!!!": 2, "???": 3}}) == \
        {"zones": {"desk": 1}}
