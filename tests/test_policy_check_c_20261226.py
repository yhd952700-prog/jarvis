"""policy-check-c guards: gateway pending/write shapes + update
policy contract shapes fail closed, never crash, never widen."""
import time

import pytest

import src.gateway.audit as ga
import src.gateway.policy as gp
from src.dual_engine.computer import ComputerContractError
from src.dual_engine.update_policy import (
    UpdatePolicyContractError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)


def _pending(monkeypatch, events, grants=()):
    monkeypatch.setattr(ga, "_read_events", lambda **k: events)
    monkeypatch.setattr(gp, "list_grants", lambda **k: list(grants))
    return gp._pending_items(time.time())


def test_pending_garbage_rows_never_crash_or_ride(monkeypatch):
    events = [
        "junk",
        {"details": "junk", "action": "a", "seq": 1},
        {"details": {"policy_decision": "defer", "action": ["x"]}, "seq": 2},
        {"details": {"policy_decision": "defer", "action": "a"},
         "seq": {"x": 1}},
        {"details": {"policy_decision": "defer", "action": "a",
                     "risk_level": ["HIGH"]},
         "seq": 4, "correlation_id": ["c"]},
    ]
    items = _pending(monkeypatch, events)
    assert len(items) == 1
    assert items[0]["pending_id"] == "pending:4"
    assert items[0]["risk_level"] == "UNKNOWN"
    assert items[0]["remote_approvable"] is False
    assert items[0]["correlation_id"] is None


def test_pending_bare_string_grant_actions_cover_one(monkeypatch):
    class Grant:
        actions = "kernel.write"
        grant_id = "g1"

    events = [{"details": {"policy_decision": "defer", "action": "k"},
               "seq": 5}]
    assert len(_pending(monkeypatch, events, [Grant()])) == 1
    events[0]["details"]["action"] = "kernel.write"
    assert _pending(monkeypatch, events, [Grant()]) == []


def test_rejected_garbage_rows_never_crash(monkeypatch):
    monkeypatch.setattr(
        ga, "_read_events",
        lambda **k: ["junk", {"details": "junk"},
                     {"details": {"policy_decision": "reject",
                                  "pending_id": ["pending:1"]}}])
    assert gp._rejected_pending_ids(time.time()) == set()


def test_principal_may_write_shapes_fail_closed(monkeypatch):
    import src.kernels.identity as ident

    class Node:
        is_root = "false"

        def held_scopes(self):
            return "account:grant"

    class Mgr:
        def get_account(self, principal):
            return Node()

        def account_nodes(self):
            return [Node()]

    monkeypatch.setattr(ident, "get_identity_manager", lambda: Mgr())
    # "false" is not root; a bare-string scope is one scope, held.
    assert gp.principal_may_write("alice") is True

    class CrashNode:
        is_root = False

        def held_scopes(self):
            raise RuntimeError("boom")

    class CrashMgr(Mgr):
        def get_account(self, principal):
            return CrashNode()

    monkeypatch.setattr(ident, "get_identity_manager", lambda: CrashMgr())
    assert gp.principal_may_write("alice") is False
    assert gp.principal_may_write(["alice"]) is False


def test_update_policy_contract_shapes():
    assert envelope_space_id(["x"]) == "global_legacy"
    assert envelope_space_id({"a": 1}) == "global_legacy"
    assert envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(UpdatePolicyContractError):
        build_request(["normalize"], "global_legacy")
    with pytest.raises(UpdatePolicyContractError):
        build_request("normalize", "global_legacy", params="abc")
    with pytest.raises(UpdatePolicyContractError):
        unwrap_response("junk")
    with pytest.raises(UpdatePolicyContractError):
        unwrap_response({"ok": False, "error": "junk"})
    assert unwrap_response({"ok": True, "result": 3}) == 3


def test_update_policy_sidecar_garbage_outcome():
    class Sidecar:
        def call(self, *args, **kwargs):
            return "junk"

    transport = sidecar_transport(Sidecar())
    with pytest.raises(ComputerContractError):
        transport({"space_id": "s", "method": "normalize", "params": {}})
