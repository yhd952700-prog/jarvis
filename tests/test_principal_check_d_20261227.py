"""principal-check-d guards (2026-12-27): workflow approval
principal surfaces + token subject judgement.

Probe-proven defects: bare-string approvers char-split, container
approver/submitted_by crash or ride, list/delete owners bare string
char-membership leaking another owner's card, approver human:
spelling invisible, container/role: actor disposing approvals with
repr decided_by/deleted_by, container/role:/unnormalised token sub
accepted as human principal.
"""
from types import SimpleNamespace

import pytest

from src.workflow.store import StoreError, WorkflowStore


def _store(tmp_path):
    return WorkflowStore(str(tmp_path / "w.db"))


def _mk(store, **kw):
    base = dict(run_id="", step_id="", node_id="", def_id="", title="t",
                operation="op", reason="r", approvers=["alice"],
                submitted_by="alice", owner_account_id="a",
                timeout_seconds=3600)
    base.update(kw)
    return store.create_approval(**base)


def test_create_approval_principal_shapes(tmp_path):
    s = _store(tmp_path)
    a = _mk(s, approvers="human:alice", submitted_by=" human:alice ",
            owner_account_id="human:a", proposer="human:alice")
    assert a["approvers"] == ["alice"]
    assert a["submitted_by"] == "alice"
    assert a["owner_account_id"] == "a"
    assert a["proposer"] == "alice"
    # Empty approvers = owner-fallback contract, allowed.
    assert _mk(s, approvers=[])["approvers"] == []
    for kw in (dict(approvers=[{"k": "SECRET"}]),
               dict(approvers=["role:admin"]),
               dict(submitted_by=["SECRET"]),
               dict(owner_account_id="role:admin"),
               dict(owner_account_id={"k": "SECRET"}),
               dict(proposer={"k": "SECRET"})):
        with pytest.raises(StoreError) as ei:
            _mk(s, **kw)
        assert "SECRET" not in str(ei.value)


def test_list_approvals_visibility_shapes(tmp_path):
    s = _store(tmp_path)
    a = _mk(s)
    # bare-string owners is ONE owner, never its characters:
    # owner "a" must not leak to owners="alice"
    assert s.list_approvals(owners="alice") == []
    assert [x["approval_id"] for x in s.list_approvals(owners="a")] == [
        a["approval_id"]]
    # approver spelling canonicalises
    assert [x["approval_id"] for x in
            s.list_approvals(approver=" human:alice ")] == [a["approval_id"]]
    # garbage approver reads empty, fail-closed
    assert s.list_approvals(approver={"k": "SECRET"}) == []
    assert s.list_approvals(owners={"k": "SECRET"}) == []


def test_dispose_actor_and_owners_shapes(tmp_path):
    s = _store(tmp_path)
    a = _mk(s)
    for actor in ({"k": "SECRET"}, "role:admin", "bad\nactor", "", None):
        with pytest.raises(StoreError) as ei:
            s.delete_approval(a["approval_id"], actor=actor)
        assert "SECRET" not in str(ei.value)
    # owners bare string must not char-match owner "a"
    with pytest.raises(StoreError):
        s.delete_approval(a["approval_id"], actor="alice", owners="alice")
    snap = s.delete_approval(a["approval_id"], actor=" human:alice ",
                             owners="a", reason={"k": "SECRET"})
    assert snap["deleted_by"] == "alice"
    assert "SECRET" not in str(snap.get("delete_reason"))
    b = _mk(s)
    r = s.invalidate_approval(b["approval_id"], actor="human:alice",
                              reason=["SECRET"])
    assert r["status"] == "invalidated"
    assert r["decided_by"] == "alice"
    assert "SECRET" not in str(r.get("comment"))
    c = _mk(s)
    with pytest.raises(StoreError):
        s.decide_approval(c["approval_id"], decision="approved",
                          decided_by={"k": "SECRET"})
    r = s.decide_approval(c["approval_id"], decision="approved",
                          decided_by=" human:alice ", comment=["SECRET"])
    assert r["decided_by"] == "alice"
    assert "SECRET" not in str(r.get("comment"))


def test_token_subject_judgement():
    from fastapi import HTTPException

    from src.gateway.policy import require_human_principal

    ok = SimpleNamespace(sub=" human:alice ", metadata={"kind": "human"})
    # Identity form human:<principal> is preserved (grant/admin
    # surfaces compare against identity ids); bare stays bare.
    assert require_human_principal(ok) == "human:alice"
    bare = SimpleNamespace(sub=" alice ", metadata={"kind": "human"})
    assert require_human_principal(bare) == "alice"
    for sub in ({"k": "SECRET"}, "role:admin", "bad\nsub", "x" * 200, 123):
        p = SimpleNamespace(sub=sub, metadata={"kind": "human"})
        with pytest.raises(HTTPException) as ei:
            require_human_principal(p)
        assert "SECRET" not in str(ei.value.detail)
