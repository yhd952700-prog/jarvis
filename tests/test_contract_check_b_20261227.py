"""contract-check-b guards: shared dual-engine contract本体 shapes.

The 20 core modules bind CoreContract specs in
src/dual_engine/contract.py; per-core adapters were judged in
earlier batches but the shared本体 still stringified container
space ids (secret fields included) into the IPC envelope,
accepted hundred-thousand-char spaces, crashed on unhashable
methods / bare-string params / non-mapping responses and
outcomes, echoed unknown methods and transport/sidecar
exception text, let secret-named params ride, and let garbage
envelopes reach the sidecar. Garbage now fails closed.
"""
from pathlib import Path

import pytest

from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError
from src.dual_engine.contract import (
    GLOBAL_SPACE,
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)

SPEC = CoreContract(
    label="probe",
    ipc_method="probe.call",
    ts_error_name="ProbeError",
    methods=frozenset({"judge"}),
    contract_error=CoreContractError,
    refusal_error=CoreRefusalError,
    core_path=Path("x.ts"),
    env_var="PROBE_X",
)
SECRET = "SECRET123"


class _Client(CoreClient):
    SPEC = SPEC


def test_envelope_space_judged():
    assert envelope_space_id({"api_key": SECRET}) == GLOBAL_SPACE
    assert envelope_space_id("x" * 100000) == GLOBAL_SPACE
    assert envelope_space_id("two words") == GLOBAL_SPACE
    assert envelope_space_id(None) == GLOBAL_SPACE
    assert envelope_space_id(" sp1 ") == "sp1"


def test_build_request_judged():
    with pytest.raises(CoreContractError) as e:
        build_request(SPEC, ["judge"], "sp1", {})
    assert SECRET not in str(e.value)
    with pytest.raises(CoreContractError) as e:
        build_request(SPEC, f"evil {SECRET}", "sp1", {})
    assert SECRET not in str(e.value)
    with pytest.raises(CoreContractError):
        build_request(SPEC, "judge", "sp1", "abc")
    req = build_request(SPEC, "judge", "sp1",
                        {"api_key": SECRET, "a": 1})
    assert req["params"] == {"a": 1}
    with pytest.raises(MissingSpaceError):
        build_request(SPEC, "judge", {"k": SECRET}, {})
    with pytest.raises(MissingSpaceError):
        build_request(SPEC, "judge", "x" * 100000, {})
    assert build_request(SPEC, "judge", "sp1", None)["params"] == {}


def test_unwrap_judged():
    with pytest.raises(CoreContractError):
        unwrap_response(SPEC, "nope")
    with pytest.raises(CoreContractError) as e:
        unwrap_response(SPEC, {"ok": False, "error": {
            "name": {"k": SECRET}, "message": [SECRET]}})
    assert SECRET not in str(e.value)
    with pytest.raises(CoreRefusalError) as e:
        unwrap_response(SPEC, {"ok": False, "error": {
            "name": "ProbeError", "reason": "bad", "message": "m",
            "params": {"api_key": SECRET}}})
    assert e.value.reason == "bad"
    assert unwrap_response(SPEC, {"ok": True, "result": 7}) == 7


def test_client_transport_fail_closed():
    def boom(request):
        raise RuntimeError(f"boom {SECRET}")

    with pytest.raises(SidecarUnavailableError) as e:
        _Client(boom).call("judge", "sp1", {})
    assert SECRET not in str(e.value)
    with pytest.raises(CoreContractError):
        _Client(lambda r: "junk").call("judge", "sp1", {})


def test_sidecar_transport_judged():
    touched = []

    class Sidecar:
        def call(self, *args, **kwargs):
            touched.append((args, kwargs))
            return {"outcome": 1}

    transport = sidecar_transport(SPEC, Sidecar())
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": {"k": SECRET}, "method": "judge",
                   "params": {"api_key": SECRET}})
    assert touched == []
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": "sp1", "method": "judge",
                   "params": "abc"})
    assert touched == []
    ok = transport({"space_id": "sp1", "method": "judge",
                    "params": {"api_key": SECRET, "a": 1}})
    assert ok == {"ok": True, "result": 1}
    assert SECRET not in repr(touched)

    class JunkOutcome:
        def call(self, *args, **kwargs):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(SPEC, JunkOutcome())(
            {"space_id": "sp1", "method": "judge", "params": {}})

    class Down:
        def call(self, *args, **kwargs):
            raise RuntimeError(f"down {SECRET}")

    with pytest.raises(SidecarUnavailableError) as e:
        sidecar_transport(SPEC, Down())(
            {"space_id": "sp1", "method": "judge", "params": {}})
    assert SECRET not in str(e.value)

    class Refuses:
        def call(self, *args, **kwargs):
            raise RuntimeError("ProbeError[bad]: nope")

    refused = sidecar_transport(SPEC, Refuses())(
        {"space_id": "sp1", "method": "judge", "params": {}})
    assert refused["error"]["reason"] == "bad"
