"""Principal 归一扫查第二批: 判定/键/账本面异拼写必须同一主体.

第一批 (b51b7d568) 归一了 identity/company_space/legacy spaces 入口与
查找. 残留面仍按字面 principal 建键/比较: casbin 主体、幂等作用域、
自动化确认票据、用量账本 actor/key_owner、加成员验存、审批
requester/decided_by. ``human:alice`` 与 ``alice`` 在这些面互不可见:
casbin 误拒成员、幂等同键换拼写双执行、票据换拼写消费失败、
用量记到影子账、本人加自己验存不过.
"""
from types import SimpleNamespace

import pytest

from src.automation.confirm import SqliteConfirmationBroker
from src.company_space.casbin_decision import casbin_decide
from src.company_space.roles import SPACE_ROLES
from src.gateway import account_usage
from src.gateway.company_space_api import _principal_exists
from src.gateway.idempotency import IdempotencyStore


def test_casbin_subject_canonical():
    memberships = [{"space_id": "s1", "principal_id": "alice",
                    "role": "member"}]
    assert casbin_decide(memberships, "s1", " human:alice ", None,
                         SPACE_ROLES)
    shadow = [{"space_id": "s1", "principal_id": " human:alice",
               "role": "member"}]
    # member-check-b: a stored non-canonical (shadow) row never
    # grants or merges; only the subject spelling canonicalizes.
    assert not casbin_decide(shadow, "s1", "alice", None, SPACE_ROLES)
    assert not casbin_decide(memberships, "s1", "human:bob", None,
                             SPACE_ROLES)


def test_idempotency_scope_canonical(tmp_path):
    store = IdempotencyStore(str(tmp_path / "idem.db"))
    calls = []
    try:
        def fn():
            calls.append(1)
            return {"n": len(calls)}

        first = store.execute("alice", "k1", "fp", "POST /x", 201, fn)
        replay = store.execute(" human:alice ", "k1", "fp", "POST /x",
                               201, fn)
        assert first[1] == replay[1] == {"n": 1}
        assert replay[2] is True
        assert len(calls) == 1
    finally:
        store.close()


def test_confirmation_ticket_principal_canonical(tmp_path):
    broker = SqliteConfirmationBroker(str(tmp_path / "confirm.db"))
    try:
        ticket = broker.issue(
            principal=" human:alice ", principal_kind="human",
            session_id="s", step_no=1, action_fingerprint="fp",
            preview="p")
        assert ticket.principal == "alice"
        result = broker.consume(
            ticket=ticket.ticket, principal="alice", session_id="s",
            step_no=1, action_fingerprint="fp")
        assert result.ok
    finally:
        broker.close()


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB",
                       str(tmp_path / "usage.sqlite3"))
    account_usage._initialised.clear()
    yield tmp_path
    account_usage._initialised.clear()


def test_usage_ledger_principal_canonical(usage_db):
    assert account_usage.record_usage(
        actor=" human:alice ", key_owner="human:alice", model="m",
        tokens_in=10, tokens_out=5)
    view = account_usage.usage_summary(
        "alice", include_callers=True, owners=[" human:alice "])
    assert view["calls"] == 1
    assert {b["actor"] for b in view["by_actor"]} == {"alice"}
    assert {b["key_owner"] for b in view["by_key_owner"]} == {"alice"}
    member = account_usage.usage_summary(" human:alice ")
    assert member["calls"] == 1
    events = account_usage.usage_events(
        "alice", include_callers=True, actor="human:alice")
    assert events["total"] == 1


def test_principal_exists_self_canonical():
    ctx = SimpleNamespace(principal="alice")
    assert _principal_exists(ctx, " human:alice ")
    assert not _principal_exists(ctx, "human:")
    assert not _principal_exists(ctx, "   ")


def test_approval_requester_decider_canonical(tmp_path):
    from src.ai.approval import ApprovalWorkflow

    class _Audit:
        def __init__(self):
            self.events = []

        def log_event(self, **kwargs):
            self.events.append(kwargs)

    audit = _Audit()
    wf = ApprovalWorkflow(audit_store=audit,
                          persist_path=str(tmp_path / "wf.db"))
    req = wf.submit("subj", "act", " human:alice ")
    assert req.requester == "alice"
    decided = wf.approve(req.id, " human:boss ")
    assert decided is not None
    assert decided.decided_by == "boss"
    assert audit.events[0]["principal_id"] == "boss"
