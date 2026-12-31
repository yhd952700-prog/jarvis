"""contract-check c: dual contract expiry/review adapter envelopes."""
import pytest
from src.dual_engine import contract_expiry as ce
from src.dual_engine import contract_review_judgement as cr

CASES = [
    (ce, "list", "ContractExpiryCoreError", ce.ContractExpiryContractError,
     ce.ContractExpiryRefusalError, ce.ContractExpiryClient),
    (cr, "contract_review", "ContractReviewCoreError",
     cr.ContractReviewContractError, cr.ContractReviewRefusalError,
     cr.ContractReviewClient),
]

@pytest.mark.parametrize("m,meth,core,err,refusal,client", CASES)
def test_envelope_and_build_judged(m, meth, core, err, refusal, client):
    assert m.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" s1 ") == "s1"
    with pytest.raises(err):
        m.build_request(["x"], "s1", {})
    with pytest.raises(err) as ei:
        m.build_request("evilSECRET", "s1", {})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(err):
        m.build_request(meth, "s1", "abc")
    req = m.build_request(meth, "s1", {"api_key": "SECRET", "ok": 1})
    assert req == {"method": meth, "space_id": "s1", "params": {"ok": 1}}
    with pytest.raises(Exception):
        m.build_request(meth, {"api_key": "SECRET"}, {})

@pytest.mark.parametrize("m,meth,core,err,refusal,client", CASES)
def test_unwrap_judged(m, meth, core, err, refusal, client):
    with pytest.raises(err):
        m.unwrap_response("x")
    with pytest.raises(err) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": "SECRET"}, "message": {"t": "SECRET"}}})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(refusal) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "r", "message": "m (row 2)",
            "params": {"api_key": "SECRET", "index": 2}}})
    assert "SECRET" not in repr(ei.value.params)
    assert ei.value.params.get("index") == 2
    assert m.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}

@pytest.mark.parametrize("m,meth,core,err,refusal,client", CASES)
def test_transport_sidecar_judged(m, meth, core, err, refusal, client):
    def boom(req):
        raise RuntimeError("SECRET transport")
    with pytest.raises(Exception) as ei:
        client(boom).call(meth, "s1", {})
    assert "SECRET" not in str(ei.value)
    touched = []
    class SC:
        def call(self, *a, **k):
            touched.append((a, k)); return "garbage"
    with pytest.raises(Exception):
        m.sidecar_transport(SC())({"space_id": {"api_key": "SECRET"},
                                   "method": meth,
                                   "params": {"api_key": "SECRET"}})
    assert touched == []
    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("SECRET sidecar")
    with pytest.raises(Exception) as ei:
        m.sidecar_transport(SC2())({"space_id": "s1", "method": meth,
                                     "params": {}})
    assert "SECRET" not in str(ei.value)
    class SC3:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception):
        m.sidecar_transport(SC3())({"space_id": "s1", "method": meth,
                                     "params": {}})
    class SC4:
        def call(self, *a, **k):
            assert k["space_id"] == "s1"
            return {"outcome": {"ok": 1}}
    out = m.sidecar_transport(SC4())({"space_id": "s1", "method": meth,
                                       "params": {"api_key": "SECRET"}})
    assert out == {"ok": True, "result": {"ok": 1}}
