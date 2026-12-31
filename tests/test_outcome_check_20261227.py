"""outcome-check guard: aggregate-result contract fail-closed."""
import pytest

from src.dual_engine import aggregate_result as m

SECRET = "SECRET123"
CONTAINER = {"api_key": SECRET}


def test_envelope_container_and_huge_read_global():
    assert m.envelope_space_id(CONTAINER) == m.GLOBAL_SPACE
    assert m.envelope_space_id("x" * 100000) == m.GLOBAL_SPACE
    assert m.envelope_space_id("space-1") == "space-1"


def test_build_judged_fail_closed():
    with pytest.raises(m.AggregateResultContractError) as e:
        m.build_request(["aggregate"], "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AggregateResultContractError) as e:
        m.build_request("nope" + SECRET, "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AggregateResultContractError):
        m.build_request("aggregate", "global_legacy", "abc")
    req = m.build_request("aggregate", "global_legacy", dict(CONTAINER))
    assert SECRET not in str(req)
    with pytest.raises(Exception):
        m.build_request("aggregate", "x" * 100000, {})


def test_unwrap_judged():
    with pytest.raises(m.AggregateResultContractError):
        m.unwrap_response(["x"])
    with pytest.raises(m.AggregateResultContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": CONTAINER, "message": CONTAINER}})
    assert SECRET not in str(e.value)
    with pytest.raises(m.AggregateResultRefusalError):
        m.unwrap_response({"ok": False, "error": {
            "name": "AggregateResultCoreError", "reason": "bad",
            "message": "refused"}})
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_no_raw_echo():
    def boom(request):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        m.AggregateResultClient(boom).call(
            "aggregate", "global_legacy", {})
    assert SECRET not in str(e.value)

    touched = []

    class Sidecar:
        def call(self, *a, **k):
            touched.append((a, k))
            return ["x"]

    transport = m.sidecar_transport(Sidecar())
    with pytest.raises(Exception) as e:
        transport({"method": ["x"], "space_id": CONTAINER,
                   "params": dict(CONTAINER)})
    assert touched == []
    assert SECRET not in str(e.value)
    with pytest.raises(Exception):
        transport({"method": "aggregate", "space_id": "global_legacy",
                   "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        m.sidecar_transport(Boom())(
            {"method": "aggregate", "space_id": "global_legacy",
             "params": {}})
    assert SECRET not in str(e.value)
