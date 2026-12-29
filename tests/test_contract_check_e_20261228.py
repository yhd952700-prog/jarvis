import json
from pathlib import Path
import pytest
from src.common.contract_value import (
    clean_contract_row, contract_id_or_none, date_fact, label_or_none,
    lead_days_fact, review_text_or_none, space_id_or_empty,
    status_is_active, store_path_or_none)
from src.ai.contract_expiry import ContractExpiryError, _load

SECRET = "sk-" + "a" * 24

def test_identity_shadow_secret_edge():
    assert space_id_or_empty("ａｌｉｃｅ") == "alice"
    assert space_id_or_empty("аlice") == ""
    assert space_id_or_empty(SECRET) == ""
    assert space_id_or_empty(".alice") == ""
    assert space_id_or_empty("alice/bob") == ""
    assert contract_id_or_none("ｃｔｒ_1") == "ctr_1"
    assert contract_id_or_none("(ctr_1)") is None
    assert space_id_or_empty("café") == "café"

def test_label_encoded_secret_and_evil():
    assert label_or_none("&#115;k-" + "a" * 24) is None
    assert label_or_none("%73k-" + "a" * 24) is None
    assert label_or_none("sк-" + "a" * 24) is None
    class Evil(str): pass
    assert label_or_none(Evil("title")) is None
    assert label_or_none("normal title") == "normal title"

def test_date_exact_shape_and_lead_exact():
    class Evil(str):
        def strip(self, *a): return "2027-01-01"
    assert date_fact(Evil("garbage"))[0] is False
    assert date_fact("20270101")[0] is False
    assert date_fact("2027-W01-1")[0] is False
    assert date_fact(" 2027-01-01 ")[0] is False
    assert date_fact("2027-01-01")[0] is True
    class EvilInt(int):
        def __gt__(self, o): return False
    assert lead_days_fact(EvilInt(99999))[0] != "ok"
    assert lead_days_fact(-10**30)[0] != "ok"
    assert lead_days_fact(-5) == ("ok", -5)

def test_status_shadow_and_clean_row():
    assert status_is_active("ＡＣＴＩＶＥ") is True
    assert status_is_active(" active ") is True
    assert status_is_active("expired") is False
    row = clean_contract_row({"id": "ctr_1", "space_id": "ａｌｉｃｅ",
        "title": SECRET, "counterparty": "c", "expires_on": "2027-01-01",
        "lead_days": 30, "status": "ＡＣＴＩＶＥ",
        "notified_for": "20270101"})
    assert row["space_id"] == "alice" and row["title"] == ""
    assert row["status"] == "active" and row["notified_for"] is None

def test_review_and_store():
    assert review_text_or_none(SECRET) is None
    assert review_text_or_none("a\u202eb") is None
    assert review_text_or_none("a\ue000b") is None
    class Evil(str): pass
    assert review_text_or_none(Evil("x")) is None
    assert review_text_or_none("normal contract text") is not None
    assert store_path_or_none("CON") is None
    assert store_path_or_none("/tmp/x.json:ads") is None
    assert store_path_or_none(" /tmp/x.json ") is None
    assert store_path_or_none("/tmp/" + SECRET + ".json") is None
    assert store_path_or_none("/tmp/x.json") == Path("/tmp/x.json")

def test_load_duplicate_unbounded_extra(tmp_path):
    p = tmp_path / "x.json"
    p.write_text('{"contracts":[{"id":"a"}],"contracts":[]}')
    with pytest.raises(ContractExpiryError):
        _load(p)
    p.write_text(json.dumps({"contracts": [], "token": SECRET}))
    with pytest.raises(ContractExpiryError):
        _load(p)
    p.write_text(json.dumps({"contracts": [{"id": "x"}] * 10001}))
    with pytest.raises(ContractExpiryError):
        _load(p)
    p.write_text(json.dumps({"contracts": []}))
    assert _load(p) == {"contracts": []}
