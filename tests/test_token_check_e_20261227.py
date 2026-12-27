"""Token-check-e guards: ops token report contract shapes fail closed.

Residual face (token b JWT/bearer/pairing, c invite, d local
proof already judged): the dual-engine ops token report
envelope/build/unwrap/transport/sidecar echoed container
reprs (secrets), crashed on unhashable method / bare params /
non-mapping response or sidecar outcome, and let secret-named
params ride into IPC.
"""
import pytest

from src.dual_engine import ops_token_report as m

SECRET = {"secret": "sk-guard-123"}


def test_envelope_space_judged():
    assert m.envelope_space_id(SECRET) == m.GLOBAL_SPACE
    assert m.envelope_space_id("x" * 100000) == m.GLOBAL_SPACE
    assert m.envelope_space_id(" space-1 ") == "space-1"
    assert m.envelope_space_id(None) == m.GLOBAL_SPACE


def test_build_request_judged():
    with pytest.raises(m.OpsTokenReportContractError) as e:
        m.build_request(["weekly"], "global_legacy")
    assert "sk-guard" not in str(e.value)
    with pytest.raises(m.OpsTokenReportContractError) as e:
        m.build_request("banana-secret", "global_legacy")
    assert "banana" not in str(e.value)
    with pytest.raises(m.OpsTokenReportContractError):
        m.build_request("weekly", "global_legacy", "abc")
    req = m.build_request("weekly", "global_legacy",
                          {"api_key": "sk-guard-123", "rows": []})
    assert "api_key" not in req["params"] and req["params"]["rows"] == []
    with pytest.raises(Exception) as e:
        m.build_request("weekly", SECRET)
    assert "sk-guard" not in str(e.value)


def test_unwrap_judged():
    with pytest.raises(m.OpsTokenReportContractError):
        m.unwrap_response("nope")
    with pytest.raises(m.OpsTokenReportContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET}})
    assert "sk-guard" not in str(e.value)
    with pytest.raises(m.OpsTokenReportContractError):
        m.unwrap_response({"ok": False, "error": "boom"})
    assert m.unwrap_response({"ok": True, "result": 7}) == 7
    with pytest.raises(m.OpsTokenReportRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "OpsTokenReportCoreError", "reason": "bad_rows",
            "message": "rows invalid"}})
    assert e.value.reason == "bad_rows"


def test_client_transport_judged():
    def boom(req):
        raise RuntimeError("dial sk-guard-123 failed")
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.OpsTokenReportClient(boom).call("weekly", "global_legacy")
    assert "sk-guard" not in str(e.value)
    with pytest.raises(m.SidecarUnavailableError):
        m.OpsTokenReportClient(None).call("weekly", "global_legacy")


def test_sidecar_transport_judged():
    class Bad:
        def call(self, *a, **k):
            return "not-a-dict"
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(Bad())(
            {"method": "weekly", "space_id": "global_legacy", "params": {}})

    seen = []
    class Good:
        def call(self, *a, **k):
            seen.append((a, k))
            return {"outcome": 1}
    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(Good())(
            {"method": SECRET, "space_id": SECRET, "params": "abc"})
    assert seen == []  # garbage envelope never reaches sidecar

    class Explode:
        def call(self, *a, **k):
            raise RuntimeError("sk-guard-123 exploded")
    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(Explode())(
            {"method": "weekly", "space_id": "global_legacy", "params": {}})
    assert "sk-guard" not in str(e.value)

    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError("OpsTokenReportCoreError[bad_rows]: rows invalid")
    out = m.sidecar_transport(Refuse())(
        {"method": "weekly", "space_id": "global_legacy", "params": {}})
    assert out["error"]["reason"] == "bad_rows"
