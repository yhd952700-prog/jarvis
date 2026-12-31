"""MCP approval-flow residual guards (mcp-check 20261227 续批).

Registration: docs/MCP-CHECK-B-20261227.md
Probe-proven: decide approved="false" read approved, container
identities repr-ride into the approval record, tampered status
rows ride containers / executed bool("false"), reusable-match
crashes on tampered candidate rows.
"""
import time

import pytest

from src.mcp_client import approval_flow as af


class FakeStore:
    def __init__(self, approval=None, run=None):
        self.created = None
        self.decided = None
        self.claimed = None
        self._approval = approval
        self._run = run

    def create_decision_approval_once(self, **kw):
        self.created = kw
        return True, {"approval_id": "ap1", "run_id": "run1",
                      "status": "pending"}

    def get_approval(self, aid):
        if self._approval is not None:
            return self._approval
        return {"def_id": af.MCP_WRITE_DEF_ID, "run_id": "run1",
                "status": "approved",
                "expires_at": time.time() + 3600}

    def get_run(self, rid):
        if self._run is not None:
            return self._run
        return {"inputs": {"mcp_server": "srv", "mcp_tool": "write_it",
                           "mcp_arguments": {"a": 1}},
                "variables": {}}

    def decide_approval(self, aid, **kw):
        self.decided = kw
        return {"status": kw["decision"]}

    def claim_run_variable(self, rid, key, val, approval_id=None):
        self.claimed = val
        return "claimed"

    def release_run_variable_claim(self, *a):
        pass


def test_decide_false_string_never_approves():
    for bad in ("false", "true", 1, 0, None, [], "approved"):
        store = FakeStore()
        out = af.decide_write_call("ap1", approver="owner",
                                   approved=bad, store=store)
        assert out["ok"] is False
        assert store.decided is None  # zero store call
    store = FakeStore()
    out = af.decide_write_call("ap1", approver=["SECRET"],
                               approved=True, reason=["SECRET"],
                               store=store)
    assert out["ok"] is False and store.decided is None
    store = FakeStore()
    out = af.decide_write_call("ap1", approver="owner",
                               approved=False, store=store)
    assert out == {"ok": True, "approval_id": "ap1",
                   "status": "rejected"}
    assert store.decided["decision"] == "rejected"


def test_request_container_identities_never_stored():
    for kw in (
        {"server": ["SECRET"]}, {"tool": {"k": "SECRET"}},
        {"arguments": "ab"}, {"arguments": [("a", "SECRET")]},
        {"arguments": {"a": float("nan")}},
        {"submitted_by": ["SECRET"]}, {"bot_id": ["SECRET"]},
        {"agent_id": {"k": 1}}, {"space_id": ["SECRET"]},
        {"vault_approval_request_id": ["SECRET"]},
    ):
        store = FakeStore()
        base = {"server": "srv", "tool": "write_it",
                "arguments": {"a": 1}, "submitted_by": "owner",
                "store": store}
        base.update(kw)
        with pytest.raises(ValueError) as exc:
            af.request_write_call(**base)
        assert "SECRET" not in str(exc.value)
        assert store.created is None  # zero store call
    store = FakeStore()
    rec = af.request_write_call(
        server="srv", tool="write_it", arguments={"a": [1, "x"]},
        submitted_by="owner", bot_id="bot1", agent_id="bot1",
        space_id="sp1", store=store)
    assert rec["server"] == "srv" and rec["reused"] is False
    assert store.created["inputs"]["mcp_arguments"] == {"a": [1, "x"]}
    assert store.created["approvers"] == ["owner"]


def test_status_tampered_row_cleaned():
    store = FakeStore(
        approval={"def_id": af.MCP_WRITE_DEF_ID, "run_id": "run1",
                  "status": "approved", "submitted_by": ["SECRET"],
                  "owner_account_id": {"k": "SECRET"},
                  "decided_by": ["SECRET"]},
        run={"inputs": {"mcp_server": ["SECRET"],
                        "mcp_tool": {"k": "SECRET"},
                        "mcp_arguments": "notdict",
                        "bot_id": ["SECRET"],
                        "mcp_agent_id": ["SECRET"],
                        "mcp_space_id": ["SECRET"],
                        "mcp_vault_approval_request_id": ["SECRET"]},
             "variables": {"mcp_write_claim": "false"}})
    status = af.write_call_status("ap1", store=store)
    assert status["server"] == "" and status["tool"] == ""
    assert status["arguments"] == {}
    assert status["executed"] is False
    assert "SECRET" not in repr(status)
    # non-dict approval/run rows never crash
    assert af.write_call_status(
        "ap1", store=FakeStore(approval="junk")) is None
    status = af.write_call_status(
        "ap1", store=FakeStore(run="junk"))
    assert status["server"] == "" and status["executed"] is False
    assert af.write_call_status(["SECRET"], store=FakeStore()) is None


def test_reusable_match_tampered_candidates_skipped():
    match = af._match_reusable_write_call
    kw = {"server": "srv", "tool": "write_it", "arguments": {"a": 1},
          "submitted_by": "owner", "owner_account_id": "owner",
          "bot_id": "", "agent_id": "", "space_id": None}
    assert match(["junk", None, {"status": "approved",
                                 "inputs": "x", "variables": "y"}],
                 **kw) is None
    good = {"status": "approved", "approval_id": "ap9",
            "submitted_by": "owner", "owner_account_id": "owner",
            "inputs": {"mcp_server": "srv", "mcp_tool": "write_it",
                       "mcp_arguments": {"a": 1}},
            "variables": {}}
    assert match([good], **kw) == "ap9"
    # container identity in stored row never matches a real one
    bad = dict(good, submitted_by=["owner"])
    assert match([bad], **kw) is None


def test_execute_garbage_never_burns_claim(monkeypatch):
    # expiry sidecar unavailable in sparse trees reads expired;
    # pin the not-expired judgement for this guard only.
    import src.common.expiry as expiry
    monkeypatch.setattr(expiry, "epoch_expired",
                        lambda *a, **k: False)
    for executor, actor, pause in (
        ("nope", "owner", ()),
        (lambda *a: "ok", ["SECRET"], ()),
        (lambda *a: "ok", "owner", "nope"),
        (lambda *a: "ok", "owner", (42,)),
    ):
        store = FakeStore()
        out = af.execute_write_call("ap1", executor=executor,
                                    store=store, actor=actor,
                                    pause_exceptions=pause)
        assert out["executed"] is False
        assert store.claimed is None  # claim not burned
        assert "SECRET" not in repr(out)
    store = FakeStore()
    out = af.execute_write_call(
        "ap1", executor=lambda s, t, a: {"k": "SECRET"},
        store=store, actor="owner")
    assert out["executed"] is True and out["result"] == ""
