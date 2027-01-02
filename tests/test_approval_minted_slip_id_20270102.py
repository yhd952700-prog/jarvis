"""Minted approval slip ids must pass their own judge.

CI 53344758491 shard 31: the second probation dispatch in
test_assign_verify_20261226 minted apr_018932031122.  The
all-digit hex tail contains a phone-shaped run, so the
labelled-PII scan refused the system-minted id, probation
raised "invalid approval slip shape", and assign surfaced
that ValueError as a bogus 404 (employee not found).
"""
from types import SimpleNamespace

from src.common.approval_value import approval_id_or_none
from src.common.probation_value import slip_id_or_none

# Exact CI slip plus other phone-shaped minted tails.
PHONE_SHAPED_SLIPS = [
    "apr_018932031122",
    "apr_046343510612",
    "apr_081476763484",
    "apr_044141894598",
    "apr_087337153266",
    "apr_087017681500",
]


def test_phone_shaped_minted_slips_are_valid_ids():
    for slip in PHONE_SHAPED_SLIPS:
        assert approval_id_or_none(slip) == slip
        assert slip_id_or_none(slip) == slip


def test_labelled_phone_value_still_refused():
    # Only the exact minted shape exempts; a labelled phone
    # value posing as an approval id still refuses.
    assert approval_id_or_none("phone_18932031122") is None
    assert approval_id_or_none("apr-018932031122") is None
    assert approval_id_or_none("APR_018932031122") is None


def test_submit_mints_judgeable_slip_and_status_reads_it(monkeypatch):
    import src.ai.approval as approval_mod

    fake_uuid = SimpleNamespace(
        uuid4=lambda: SimpleNamespace(
            hex="018932031122" + "0" * 20))
    monkeypatch.setattr(approval_mod, "uuid", fake_uuid)
    workflow = approval_mod.ApprovalWorkflow(
        audit_store=SimpleNamespace())
    req = workflow.submit(
        subject="Bot action approval",
        action="task_execute",
        requester="复验成员",
        risk_level="MEDIUM",
    )
    assert req.id == "apr_018932031122"
    assert approval_id_or_none(req.id) == req.id
    assert workflow.status(req.id) == "pending"
    assert workflow.get_request(req.id) is req
