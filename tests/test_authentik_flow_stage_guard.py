"""authentik audit guard: flow stage policy skip judgement."""
from src.common.auth_value import (
    flow_stage_may_skip,
    judged_flow_stage,
)

BASE = dict(stage_kind="mfa", policy_bound=True, policy_evaluated=True,
            policy_result="skip", policy_mode="enforce",
            owner_approved=True, audit_recorded=True)


def test_owner_approved_audited_policy_may_skip_mfa_stage():
    assert judged_flow_stage(**BASE) == "skip_stage"
    assert flow_stage_may_skip(judged_flow_stage(**BASE)) is True


def test_policy_alone_never_skips_critical_stage():
    for kind in ("password", "mfa", "consent"):
        args = dict(BASE, stage_kind=kind, owner_approved=False)
        assert judged_flow_stage(**args) == "refuse_no_owner_approval"
        args = dict(BASE, stage_kind=kind, audit_recorded=False)
        assert judged_flow_stage(**args) == "refuse_no_audit"


def test_dry_run_policy_never_skips():
    args = dict(BASE, policy_mode="dry_run")
    assert judged_flow_stage(**args) == "run_stage_dry_run"


def test_unbound_or_unevaluated_policy_runs_stage():
    assert judged_flow_stage(**dict(BASE, policy_bound=False)) == "run_stage"
    assert judged_flow_stage(
        **dict(BASE, policy_evaluated=False)) == "run_stage"
    assert judged_flow_stage(**dict(BASE, policy_result="run")) == "run_stage"


def test_noncritical_stage_skip_still_needs_audit():
    args = dict(BASE, stage_kind="prompt", owner_approved=False)
    assert judged_flow_stage(**args) == "skip_stage"
    args = dict(BASE, stage_kind="prompt", audit_recorded=False)
    assert judged_flow_stage(**args) == "refuse_no_audit"


def test_garbage_reads_none_never_skips():
    for patch in (dict(stage_kind="root"), dict(stage_kind=None),
                  dict(policy_bound="yes"), dict(policy_result="maybe"),
                  dict(policy_mode="off"), dict(owner_approved=1),
                  dict(audit_recorded=None)):
        outcome = judged_flow_stage(**dict(BASE, **patch))
        assert outcome is None
        assert flow_stage_may_skip(outcome) is False
