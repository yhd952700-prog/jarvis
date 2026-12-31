from src.common.roster_value import clean_employee_rows, judged_count, judged_text
from src.dual_engine.roster_payload import build_request, envelope_space_id, unwrap_response
import pytest
from src.dual_engine.roster_payload import RosterPayloadContractError

def test_text_count():
    assert judged_text({"secret":1}) is None
    assert judged_text(" ok ") == "ok"
    assert judged_count(True) == 0 and judged_count("3") == 0
    assert judged_count(-1) == 0 and judged_count(3) == 3

def test_employee_rows():
    rows = clean_employee_rows(["abc", {"name": {"secret":1}}, {"name":"A","owner_account_id":{"s":1},"agent_count":"x","agents":"abc"}])
    assert len(rows) == 1 and rows[0]["name"] == "A"
    assert rows[0]["owner_account_id"] == "" and rows[0]["agent_count"] == 0
    assert rows[0]["agents"] == []

def test_dual_contract():
    assert envelope_space_id({"secret":1}) == "global_legacy"
    with pytest.raises(RosterPayloadContractError):
        build_request("totals", "s", "abc")
    with pytest.raises(RosterPayloadContractError) as e:
        unwrap_response({"ok": False, "error": {"name": {"secret":1}, "message": {"secret":2}}})
    assert "secret" not in str(e.value)
    with pytest.raises(RosterPayloadContractError):
        unwrap_response("x")
