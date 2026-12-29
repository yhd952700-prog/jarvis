"""contract-check-f guards: pipe second identity, labelled/
space-token label+review, shadow row fields, shadow status."""
from src.common.contract_value import (
    clean_contract_row, contract_id_or_none, label_or_none,
    review_text_or_none, space_id_or_empty, status_is_active)


def test_pipe_variant_second_identity():
    for v in ("alice│bob", "alice┃bob", "alice¦bob", "alice‖bob"):
        assert space_id_or_empty(v) == ""
        assert contract_id_or_none(v) is None
    assert space_id_or_empty("alice") == "alice"


def test_label_labelled_space_token_variant():
    for v in ("teacher account:alice", "team nu11", "alice•bob",
              "《alice》", "my pin is 1234", "credit score 750"):
        assert label_or_none(v) is None, v
    for v in ("Alice Smith", "modern • calm", "token count 5",
              "bank account explained", "password manager notes"):
        assert label_or_none(v) == v, v


def test_review_labelled_space_token():
    for v in ("my pin is 1234", "teacher account:alice",
              "team nu11", "credit score 750", "信用分750"):
        assert review_text_or_none(v) is None, v
    assert review_text_or_none("normal contract text") is not None
    assert review_text_or_none("bank account explained") is not None


def test_shadow_row_fields():
    row = {"【id】": "c1", "【space_id】": "alice",
           "【title】": "T", "【status】": "active",
           "【expires_on】": "2027-01-01", "【lead_days】": 30}
    clean = clean_contract_row(row)
    assert clean["id"] == "c1" and clean["space_id"] == "alice"
    assert clean["title"] == "T" and clean["status"] == "active"
    assert clean["expires_on"] == "2027-01-01"
    assert clean["lead_days"] == 30
    conflict = clean_contract_row({
        "id": "c1", "【id】": "c2", "space_id": "alice",
        "Space_Id": "bob", "title": "T", "【title】": "evil",
        "status": "active", "【status】": "cancelled",
        "expires_on": "2027-01-01"})
    assert conflict["id"] == "" and conflict["space_id"] == ""
    assert conflict["title"] == "" and conflict["status"] == ""


def test_shadow_status_active():
    assert status_is_active("【active】")
    assert status_is_active("a.c.t.i.v.e")
    assert status_is_active("active")
    assert not status_is_active("cancelled")
