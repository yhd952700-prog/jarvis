"""member-check-d 2026-12-27: dual-engine member policy contract
+ company_space adapter residual shapes fail closed.

Probe-proven before fix: container space str()-rode (secret repr)
into the sidecar IPC envelope, huge space/params rode unbounded,
unhashable method / bare-string params / non-mapping response or
sidecar outcome crashed, secret-named params rode into the
request, container error name/message repr and transport/sidecar
exception text echoed, adapter container space_id became a repr
space and huge existing_role rode params.  Judgement extends the
sole authority src/common/member_value.py delegating
failure_value; member authorization keeps NO global_legacy bucket
(garbage space refuses before IPC).  Stock bad rows untouched.
"""
from __future__ import annotations

import pytest

from src.company_space import member_policy as adapter
from src.dual_engine import member_policy as mp
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError

SECRET = "SECRETXYZ"
GRANT = "validate_member_grant"


def test_build_request_judges_shapes():
    req = mp.build_request(GRANT, "sp1", {"actor_role": "owner"})
    assert req == {"method": GRANT, "space_id": "sp1",
                   "params": {"actor_role": "owner"}}
    # secret-named params drop, never ride IPC
    req = mp.build_request(GRANT, "sp1",
                           {"api_key": SECRET, "actor_role": "owner"})
    assert SECRET not in repr(req)
    # garbage space refuses before IPC, no global bucket, no echo
    for bad in ({"api_key": SECRET}, ["sp1"], "x" * 100000, "a b", "", None):
        with pytest.raises((MissingSpaceError, mp.MemberPolicyContractError)) as ei:
            mp.build_request(GRANT, bad, {})
        assert SECRET not in str(ei.value)
    # unhashable / unknown method: neutral, no echo, no TypeError
    for bad in (["x"], {"k": SECRET}, "nope" + SECRET):
        with pytest.raises(mp.MemberPolicyContractError) as ei:
            mp.build_request(bad, "sp1", {})
        assert SECRET not in str(ei.value)
    # bare-string / container params refuse, never char-split/crash
    for bad in ("abc", [("a", 1)], 42):
        with pytest.raises(mp.MemberPolicyContractError):
            mp.build_request(GRANT, "sp1", bad)


def test_unwrap_response_judges_shapes():
    assert mp.unwrap_response({"ok": True, "result": {"allowed": True}}) == {
        "allowed": True}
    for bad in ("junk", None, 42, {"ok": False, "error": "junk" + SECRET},
                {"ok": False, "error": {"name": {"k": SECRET},
                                        "message": {"k": SECRET}}}):
        with pytest.raises(mp.MemberPolicyContractError) as ei:
            mp.unwrap_response(bad)
        assert SECRET not in str(ei.value)
    # typed refusal still typed, reason/message judged
    with pytest.raises(mp.MemberPolicyRefusalError) as ei:
        mp.unwrap_response({"ok": False, "error": {
            "name": "MemberPolicyCoreError", "reason": "space_mismatch",
            "message": "space mismatch"}})
    assert ei.value.reason == "space_mismatch"


def test_client_transport_fail_closed_no_echo():
    def boom(req):
        raise RuntimeError("boom " + SECRET)
    with pytest.raises(SidecarUnavailableError) as ei:
        mp.MemberPolicyClient(boom).call(GRANT, "sp1", {})
    assert SECRET not in str(ei.value)
    # non-mapping response: contract error, not AttributeError
    with pytest.raises(mp.MemberPolicyContractError):
        mp.MemberPolicyClient(lambda req: "junk").call(GRANT, "sp1", {})
    # non-callable transport fails closed typed
    with pytest.raises((SidecarUnavailableError, mp.MemberPolicyContractError)):
        mp.MemberPolicyClient(None).call(GRANT, "sp1", {})


def test_sidecar_transport_judges_shapes():
    seen = {}

    class SC:
        def call(self, method, payload, space_id=None):
            seen.update(method=method, payload=payload, space_id=space_id)
            return {"outcome": {"allowed": True}}

    t = mp.sidecar_transport(SC())
    out = t({"method": GRANT, "space_id": "sp1",
             "params": {"api_key": SECRET, "actor_role": "owner"}})
    assert out == {"ok": True, "result": {"allowed": True}}
    assert SECRET not in repr(seen)
    # container/huge space never reaches sidecar
    seen.clear()
    for bad in ({"k": SECRET}, "x" * 100000, "", None):
        with pytest.raises(SidecarUnavailableError) as ei:
            t({"method": GRANT, "space_id": bad, "params": {}})
        assert SECRET not in str(ei.value)
    assert seen == {}
    # bare params / container method refuse before sidecar, no ride
    seen.clear()
    for bad_req in ({"method": {"k": SECRET}, "space_id": "sp1", "params": {}},
                    {"method": GRANT, "space_id": "sp1", "params": "abc"}):
        with pytest.raises(SidecarUnavailableError) as ei:
            t(bad_req)
        assert SECRET not in str(ei.value)
    assert seen == {}

    class SCJunk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        mp.sidecar_transport(SCJunk())(
            {"method": GRANT, "space_id": "sp1", "params": {}})

    class SCDown:
        def call(self, *a, **k):
            raise RuntimeError("down " + SECRET)

    with pytest.raises(SidecarUnavailableError) as ei:
        mp.sidecar_transport(SCDown())(
            {"method": GRANT, "space_id": "sp1", "params": {}})
    assert SECRET not in str(ei.value)


def test_adapter_judges_space_and_existing_role(monkeypatch):
    seen = {}

    class Fake:
        def call(self, method, space, params):
            seen.update(method=method, space=space, params=params)
            return {"allowed": True}

    monkeypatch.setattr(adapter, "_core_client", lambda: Fake())
    adapter.validate_member_removal(
        "owner", "alice", space_id="sp1", existing_role="member")
    assert seen["space"] == "sp1"
    assert seen["params"]["existing_role"] == "member"
    # container/huge space refuses 503 before core, no repr space
    seen.clear()
    for bad in ({"k": SECRET}, "x" * 100000, ["sp1"]):
        with pytest.raises(adapter.MemberPolicyError) as ei:
            adapter.validate_company_delete("owner", space_id=bad)
        assert ei.value.status == 503
        assert SECRET not in str(ei.value)
    assert seen == {}
    # huge/container existing_role refuses fail-closed (never reads
    # as None = new member, which would bypass existing-owner guard)
    seen.clear()
    with pytest.raises(adapter.MemberPolicyError) as ei:
        adapter.validate_member_removal(
            "owner", "alice", space_id="sp1", existing_role="x" * 100000)
    assert ei.value.status == 503
    with pytest.raises(adapter.MemberPolicyError) as ei:
        adapter.validate_member_grant(
            "owner", "alice", "member", space_id="sp1", target_exists=True,
            existing_role={"k": SECRET})
    assert ei.value.status == 503
    assert SECRET not in str(ei.value)
    assert seen == {}
