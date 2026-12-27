"""pdf-check guards: document-limits adapter + verdict refill."""
import pytest
from src.dual_engine import document_limits as d
from src.documents import generate as g

S = {"api_key": "SECRET"}

def test_envelope_and_build_judged():
    assert d.envelope_space_id(S) == "global_legacy"
    assert d.envelope_space_id("x" * 100000) == "global_legacy"
    assert d.envelope_space_id("s1") == "s1"
    with pytest.raises(d.DocumentLimitsContractError):
        d.build_request(["pdf"], "s1", {})
    with pytest.raises(d.DocumentLimitsContractError) as e:
        d.build_request(str(S), "s1", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(d.DocumentLimitsContractError):
        d.build_request("pdf", "s1", "ab")
    req = d.build_request("pdf", "s1", {"api_key": "SECRET", "title_len": 1})
    assert req["params"] == {"title_len": 1}

def test_unwrap_judged():
    for bad in (["x"], {"ok": False, "error": "boom"},
                {"ok": False, "error": {"name": S, "message": S}}):
        with pytest.raises(d.DocumentLimitsContractError) as e:
            d.unwrap_response(bad)
        assert "SECRET" not in str(e.value)
    with pytest.raises(d.DocumentLimitsRefusalError) as e:
        d.unwrap_response({"ok": False, "error": {
            "name": "DocumentLimitsCoreError", "reason": "title_empty",
            "message": "x", "params": {"api_key": "SECRET", "sheet": -1,
                                       "use_default": "false"}}})
    assert "SECRET" not in str(e.value.params)
    assert e.value.params.get("sheet") != -1
    assert e.value.params.get("use_default") is not True

def test_client_and_sidecar_neutral():
    def boom(req):
        raise RuntimeError("SECRET")
    with pytest.raises(Exception) as e:
        d.DocumentLimitsClient(boom).call("pdf", "s1", {})
    assert "SECRET" not in str(e.value)
    seen = []
    def ok(req):
        seen.append(req); return {"ok": True, "result": {"ok": True}}
    d.DocumentLimitsClient(ok).call("pdf", "s1", {"api_key": "SECRET"})
    assert "SECRET" not in str(seen)
    class Junk:
        def call(self, *a, **k): return "junk"
    with pytest.raises(Exception):
        d.sidecar_transport(Junk())(
            {"space_id": "s1", "method": "pdf", "params": {}})
    class Boom:
        def call(self, *a, **k): raise RuntimeError("SECRET")
    with pytest.raises(Exception) as e:
        d.sidecar_transport(Boom())(
            {"space_id": "s1", "method": "pdf", "params": {}})
    assert "SECRET" not in str(e.value)

def test_xlsx_verdict_refill_judged(monkeypatch):
    monkeypatch.setattr(g._limits, "judge",
                        lambda m, s, p: {"ok": True, "name_plans": [
                            {"use_default": "false", "final_code": 0}]})
    with pytest.raises(Exception):
        g.generate_xlsx([{"name": "MySheet", "rows": [[1]]}])
    monkeypatch.setattr(g._limits, "judge",
                        lambda m, s, p: {"ok": True, "name_plans": "junk"})
    with pytest.raises(Exception):
        g.generate_xlsx([{"name": "A", "rows": []}])
    monkeypatch.setattr(g._limits, "judge",
                        lambda m, s, p: {"ok": True, "name_plans": []})
    with pytest.raises(Exception):
        g.generate_xlsx([{"name": "A", "rows": []}])

def test_refusal_index_no_wrap(monkeypatch):
    def refuse(m, s, p):
        if m == "xlsx_sheets":
            raise g._limits.DocumentLimitsRefusalError(
                "sheet_name_duplicate", "dup (sheet 99)",
                {"sheet": 99, "use_default": False})
        return {"ok": True}
    monkeypatch.setattr(g._limits, "judge", refuse)
    with pytest.raises(Exception) as e:
        g.generate_xlsx([{"name": "A", "rows": []}])
    assert not isinstance(e.value, (IndexError, KeyError))
