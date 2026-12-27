"""dispatch-check-b guards: governance dispatch contract + dispatch views."""
import pytest

from src.dual_engine.governance_dispatch import (
    GovernanceDispatchClient, GovernanceDispatchContractError,
    GovernanceDispatchRefusalError, build_request, envelope_space_id,
    sidecar_transport, unwrap_response)
from src.dual_engine.computer import SidecarUnavailableError
from src.integrations.paperclip.task_dispatch import (
    DispatchError, TaskDispatchStore)

SECRET = {"api_key": "SECRET"}


def test_envelope_and_build_request_judged():
    assert envelope_space_id(SECRET) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(GovernanceDispatchContractError):
        build_request(["classify_dispatch"], "global_legacy")
    with pytest.raises(GovernanceDispatchContractError):
        build_request("classify_dispatch", "global_legacy", "abc")
    req = build_request("classify_dispatch", "global_legacy",
                        {"api_key": "SECRET", "level": "x"})
    assert "api_key" not in req["params"] and req["params"]["level"] == "x"


def test_unwrap_judged():
    with pytest.raises(GovernanceDispatchContractError):
        unwrap_response("junk")
    with pytest.raises(GovernanceDispatchContractError) as ei:
        unwrap_response({"ok": False, "error": {"name": SECRET,
                                                "message": SECRET}})
    assert "SECRET" not in str(ei.value)
    with pytest.raises(GovernanceDispatchContractError):
        unwrap_response({"ok": False, "error": "junk"})
    with pytest.raises(GovernanceDispatchRefusalError):
        unwrap_response({"ok": False, "error": {
            "name": "GovernanceDispatchCoreError", "reason": "nope",
            "message": "refused"}})
    assert unwrap_response({"ok": True, "result": 3}) == 3


def test_transport_exc_not_echoed():
    def boom(_req):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as ei:
        GovernanceDispatchClient(boom).call(
            "classify_dispatch", "global_legacy")
    assert "SECRET" not in str(ei.value)
    with pytest.raises(SidecarUnavailableError):
        GovernanceDispatchClient(None).call(
            "classify_dispatch", "global_legacy")


def test_sidecar_transport_judged():
    class BadOutcome:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(BadOutcome())(
            {"space_id": "global_legacy",
             "method": "classify_dispatch", "params": {}})

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as ei:
        sidecar_transport(Boom())(
            {"space_id": SECRET, "method": "classify_dispatch",
             "params": {"api_key": "SECRET"}})
    assert "SECRET" not in str(ei.value)


def test_dispatch_error_and_views_judged():
    err = DispatchError(SECRET, SECRET, SECRET)
    assert err.status_code == 500
    assert "SECRET" not in str(err.detail())
    wake = {"wake_id": str(SECRET), "space_id": "", "agent_id": "",
            "task_id": "t", "source": "", "reason": "",
            "idempotency_key": None, "status": "queued",
            "coalesced_count": "x", "run_id": None, "actor": "",
            "error": str(SECRET), "requested_at": 1.0,
            "claimed_at": None, "finished_at": None}
    view = TaskDispatchStore._wake_view(wake)
    assert view["coalesced_count"] == 0 and "SECRET" not in str(view)
    claim = {"claim_id": "c", "space_id": "", "task_id": "t",
             "wake_id": None, "run_id": "r", "agent_id": "",
             "attempt": "x", "claimed_at": 1.0, "heartbeat_at": 1.0,
             "lease_expires_at": 2.0, "settled_at": None,
             "outcome": None, "error": str(SECRET)}
    cview = TaskDispatchStore._claim_view(claim)
    assert cview["attempt"] == 0 and "SECRET" not in str(cview)
