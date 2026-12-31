"""table-check 20261227: text table adapter + verdict judging."""
import pytest
import src.dual_engine.text_table_judgement as J
from src.common.text_table import TextTableError, render_record_table, render_text_table

S = {"api_key": "SECRET"}


def test_envelope_and_build_judged():
    assert J.envelope_space_id(S) == "global_legacy"
    assert J.envelope_space_id("x" * 100000) == "global_legacy"
    assert J.envelope_space_id("s1") == "s1"
    for bad in (["x"], "evil" + str(S)):
        with pytest.raises(J.TextTableContractError) as e:
            J.build_request(bad, "s1")
        assert "SECRET" not in str(e.value)
    with pytest.raises(J.TextTableContractError):
        J.build_request("text_table", "s1", "abc")
    req = J.build_request("text_table", "s1", dict(S, phase="table"))
    assert req["params"] == {"phase": "table"}


def test_unwrap_judged():
    for bad in ("x", {"ok": False, "error": "x"},
                {"ok": False, "error": {"name": S, "message": S}}):
        with pytest.raises(J.TextTableContractError) as e:
            J.unwrap_response(bad)
        assert "SECRET" not in str(e.value)
    with pytest.raises(J.TextTableRefusalError):
        J.unwrap_response({"ok": False, "error": {
            "name": "TextTableCoreError", "reason": "bad_facts",
            "message": "bad", "params": dict(S)}})


def test_client_sidecar_judged():
    def boom(req):
        raise RuntimeError("SECRET")
    with pytest.raises(Exception) as e:
        J.TextTableClient(boom).call("text_table", "s1")
    assert "SECRET" not in str(e.value)
    touched = []
    class SC:
        def call(self, *a, **k):
            touched.append(1)
            return {"outcome": "x"}
    tr = J.sidecar_transport(SC())
    with pytest.raises(Exception):
        tr({"space_id": S, "method": "text_table", "params": {}})
    assert not touched
    assert tr({"space_id": "s1", "method": "text_table",
               "params": {}}) == {"ok": True, "result": "x"}


def _patch(monkeypatch, verdicts):
    it = iter(verdicts)
    monkeypatch.setattr(J, "judge", lambda m, p: next(it))


def test_verdict_backfill_judged(monkeypatch):
    _patch(monkeypatch, ["x"])
    with pytest.raises(TextTableError):
        render_text_table(["a"], [["b"]])
    _patch(monkeypatch, [{"action": "evil"}])
    with pytest.raises(TextTableError):
        render_text_table(["a"], [["b"]])
    _patch(monkeypatch, [{"action": "refuse_ragged", "row_index": -1}])
    with pytest.raises(TextTableError):
        render_text_table(["a", "b"], [["x"], ["y", "z", "w"]])
    _patch(monkeypatch, [{"action": "refuse_ragged", "row_index": 0}])
    with pytest.raises(TextTableError, match="参差行"):
        render_text_table(["a", "b"], [["x"]])


def test_record_selected_judged(monkeypatch):
    _patch(monkeypatch, [{"action": "record_ok", "selected": [
        {"record_index": -1, "key_index": 0}]}])
    with pytest.raises(TextTableError):
        render_record_table([{"a": 1}, {"b": 2}])
    _patch(monkeypatch, [{"action": "record_empty"}])
    assert render_record_table([]) == "(empty)"
