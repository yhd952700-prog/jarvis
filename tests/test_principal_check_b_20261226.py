"""principal-check-b 2026-12-26: actor/decider residual judgement."""
from src.common.owner_value import decider_allowed
from src.common.principal_names import principals_or_empty


def test_decider_garbage_never_decides():
    for bad in ("role:admin", "human:role:admin", "alice\nbob",
                "alice\u202e", "x" * 129, "", "  ", ["alice"], None, True):
        assert decider_allowed("bot1", bad) is False, bad
    assert decider_allowed("bot1", "human:hughes") is True
    assert decider_allowed("bot1", "alice") is True
    assert decider_allowed("alice", "human:ALICE") is False
    assert decider_allowed("owner", "owner") is True


def test_principals_dict_bytes_not_a_set():
    assert principals_or_empty({"alice": 1}) == frozenset()
    assert principals_or_empty(b"alice") == frozenset()
    assert principals_or_empty(["alice", "role:admin", 1]) == frozenset({"alice"})


def test_approval_garbage_approver_stays_pending(tmp_path):
    from src.ai.approval import ApprovalWorkflow
    wf = ApprovalWorkflow(audit_store=_Audit(), persist_path=str(tmp_path / "a.db"))
    req = wf.submit("s", "act", "bot1")
    assert wf.approve(req.id, "role:admin") is None
    assert wf.approve(req.id, "alice\nbob") is None
    got = wf.approve(req.id, " human:hughes ")
    assert got is not None and got.decided_by == "hughes"


def test_host_garbage_by_never_grants(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    from src.ai.host_command.approval import ApprovalInterface
    from src.ai.host_command.models import HostCommandRequest
    iface = ApprovalInterface(persist_path=str(tmp_path / "h.db"))
    ar = iface.request(HostCommandRequest(command="echo hi", actor="bot1"), "test")
    assert iface.grant(ar.approval_id, by="role:admin") is False
    assert iface.grant(ar.approval_id, by=" human:hughes ") is True


class _Audit:
    def log_event(self, **kw):
        return True
