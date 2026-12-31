"""vocabulary-check: docs/VOCABULARY-CHECK-20261226.md

Unknown vocabulary values must not silently upgrade/downgrade:
remote approval risk, provider honesty, inbox channel/source,
a3m inbox status, confirmation re-decide.
"""
import pytest


def test_remote_approval_unknown_or_padded_risk_refused(monkeypatch):
    from fastapi import HTTPException
    from src.gateway import policy

    req = policy.PolicyApprovalRequest(
        actions=["x"], target="*", pending_id="pending:1")
    for risk in (" HIGH ", "bogus", "UNKNOWN", "", None, ["HIGH"]):
        monkeypatch.setattr(
            policy, "_pending_items",
            lambda now, r=risk: [
                {"pending_id": "pending:1", "risk_level": r}])
        with pytest.raises(HTTPException):
            policy._refuse_remote_approval(req)
    for risk in ("LOW", " medium "):
        monkeypatch.setattr(
            policy, "_pending_items",
            lambda now, r=risk: [
                {"pending_id": "pending:1", "risk_level": r}])
        policy._refuse_remote_approval(req)  # no raise


def test_provider_mode_unknown_is_not_real():
    from src.ai.providers import provider_mode_for

    for value in ("bogus", "mockk", "openaii", ["openai"], 123):
        assert provider_mode_for(value) == "mock", value
    assert provider_mode_for("openai") == "real"
    assert provider_mode_for(" DeepSeek ") == "real"
    assert provider_mode_for("mock") == "mock"
    assert provider_mode_for(None) == "mock"


def test_inbox_channel_source_unknown_422():
    from fastapi import HTTPException
    from src.gateway.inbox import build_router

    router = build_router()
    route = next(r for r in router.routes
                 if getattr(r, "path", "") == "/v1/inbox/messages")
    handler = route.endpoint
    for kwargs in ({"channel": "bogus"}, {"source": "bogus"},
                   {"channel": "x" * 2000}):
        with pytest.raises(HTTPException) as exc:
            handler(viewer=None, channel=kwargs.get("channel"), source=kwargs.get("source"), space_id=None, limit=50, offset=0)
        assert exc.value.status_code == 422
    # known / empty / case-whitespace keep working
    for kwargs in ({}, {"channel": ""}, {"channel": " A2A "},
                   {"source": "Notification"}, {"channel": "email"}):
        assert "messages" in handler(viewer=None, channel=kwargs.get("channel"), source=kwargs.get("source"), space_id=None, limit=50, offset=0)


def test_a3m_inbox_status_unknown_raises_and_empty_is_pending(monkeypatch):
    from src.gateway import a3m

    class Ctx:
        is_root = True
        standalone = False
        principal = "boss"
        subtree = ("boss",)

    seen = {}

    class Store:
        def list_approvals(self, *, status, owners, limit):
            seen["status"] = status
            return []

    monkeypatch.setattr(
        "src.workflow.store.get_workflow_store", lambda: Store())
    monkeypatch.setattr(a3m, "load_state", lambda: {
        "pending_confirmations": [
            {"id": "1", "status": "pending",
             "source_account_id": "boss"},
            {"id": "2", "status": "approved",
             "source_account_id": "boss"}]})
    with pytest.raises(ValueError):
        a3m.list_inbox(Ctx(), status="bogus")
    out = a3m.list_inbox(Ctx(), status="")
    assert seen["status"] == "pending"
    assert [i["id"] for i in out["items"]] == ["1"]
    out = a3m.list_inbox(Ctx(), status=" Approved ")
    assert seen["status"] == "approved"
    assert [i["id"] for i in out["items"]] == ["2"]


def test_confirmation_cannot_be_redecided(monkeypatch):
    from src.gateway import a3m

    class Ctx:
        is_root = True
        principal = "boss"

    state = {"pending_confirmations": [
        {"id": "1", "status": "approved",
         "source_account_id": "boss"},
        {"id": "2", "status": "pending",
         "source_account_id": "boss"},
        {"id": "3", "status": "bogus",
         "source_account_id": "boss"}]}
    monkeypatch.setattr(a3m, "load_state", lambda: state)
    monkeypatch.setattr(a3m, "save_state", lambda s: None)
    for cid in ("1", "3"):
        with pytest.raises(Exception):
            a3m.decide_pending_confirmation(Ctx(), cid, "rejected")
    assert state["pending_confirmations"][0]["status"] == "approved"
    out = a3m.decide_pending_confirmation(Ctx(), "2", "approved")
    assert out["status"] == "approved"
