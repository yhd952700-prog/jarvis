"""policy-check-b guards (docs/POLICY-CHECK-B-20261226.md)."""
import os
os.environ.setdefault("AUDIT_DB_PATH", "/tmp/policyb-guard-audit.db")
from unittest.mock import patch

import pytest

from src.kernels.policy import (
    PolicyAction, PolicyCondition, PolicyDecision, PolicyEffect,
    PolicyEngine, PolicyOperator, PolicyRule,
)


def _engine():
    e = PolicyEngine(); e.initialize(); return e


def _allow(e, rid, name, prec=500, **kw):
    r = PolicyRule(id=rid, name="x", description="",
                   conditions=[PolicyCondition("action.name", PolicyOperator.EQ, name)],
                   action=PolicyAction.ALLOW, precedence=prec, **kw)
    assert e.register_rule(r)
    return r


def test_policy_set_resolves_current_registry():
    e = _engine(); _allow(e, "allow_x", "x")
    e.create_policy_set("s1", "s", "", ["allow_x", "default_deny"])
    assert e._evaluate_decision({"action": {"name": "x"}}, policy_set_id="s1").decision is PolicyEffect.ALLOW
    assert e.unregister_rule("allow_x")
    # unregistered rule must not keep allowing via a stale set snapshot
    assert e._evaluate_decision({"action": {"name": "x"}}, policy_set_id="s1").decision is PolicyEffect.DENY
    assert [r.id for r in e.get_policy_set("s1").rules] == ["default_deny"]


def test_agent_verified_never_caller_supplied():
    e = _engine()
    r = PolicyRule(id="allow_av", name="x", description="",
                   conditions=[PolicyCondition("agent.verified", PolicyOperator.EQ, True),
                               PolicyCondition("action.name", PolicyOperator.EQ, "y")],
                   action=PolicyAction.ALLOW, precedence=500)
    assert e.register_rule(r)
    for ctx in ({"agent": {"verified": True}, "action": {"name": "y"}},
                {"actor": "human", "agent": {"verified": True}, "action": {"name": "y"}},
                {"actor": {"type": "human"}, "agent": {"verified": True}, "action": {"name": "y"}}):
        assert e._evaluate_decision(ctx).decision is PolicyEffect.DENY


def test_decision_and_effect_shape():
    d = PolicyDecision(decision="allow", matched_rules=[], denied_rules=[],
                       abstained_rules=[], traceability=[], context={})
    assert d.is_allowed is False and d.is_denied is False
    e = _engine()
    bad = PolicyRule(id="eff", name="x", description="",
                     conditions=[PolicyCondition("action.name", PolicyOperator.EQ, "z")],
                     action=PolicyAction.ALLOW, effect=PolicyEffect.DENY, precedence=600)
    assert e.register_rule(bad) is False
    deny = PolicyRule(id="eff2", name="x", description="", conditions=[],
                      action=PolicyAction.DENY, precedence=1)
    assert deny.effect is PolicyEffect.DENY


def test_rule_value_bounds_and_list_flag():
    e = _engine()
    huge = PolicyRule(id="huge", name="x", description="",
                      conditions=[PolicyCondition("action.name", PolicyOperator.IN, ["a"] * 5000)],
                      action=PolicyAction.ALLOW, precedence=1,
                      metadata={"a": {"b": "x" * 100000}})
    assert e.register_rule(huge) is False
    _allow(e, "allow_d", "d", enabled=False)
    assert "allow_d" not in [r.id for r in e.list_rules(enabled_only="false")]
    assert "allow_d" in [r.id for r in e.list_rules(enabled_only=False)]


def test_context_alias_and_audit_shape():
    e = _engine()
    ctx = {"action": {"name": "d", "nested": {"v": 1}}}
    dec = e._evaluate_decision(ctx)
    ctx["action"]["nested"]["v"] = 999
    assert dec.context["action"]["nested"]["v"] == 1
    from src.kernels.policy import _audit_safe_action, _audit_safe_actor
    a = _audit_safe_action({"action": {"name": "x\nFAKE", "risk_level": 10 ** 30}})
    assert "\n" not in a["name"] and a.get("risk_level") is None
    actor = _audit_safe_actor({"actor": {"type": "human\nx", "principal": "p\nq", "verified": 1}})
    assert "\n" not in actor["type"] and "\n" not in actor["principal"]
    assert actor["verified"] is False
    r = PolicyRule(id="srcx", name="x", description="", conditions=[],
                   action=PolicyAction.ABSTAIN, precedence=1)
    assert e.register_rule(r, source=["evil\nline"] * 100) is True


def test_enforcement_garbage_shape():
    from src.kernels._enforcement import is_enforced, parse_spec
    with pytest.raises(ValueError):
        parse_spec(["CRITICAL"])
    with pytest.raises(ValueError):
        parse_spec(123)
    assert is_enforced(["x"]) is False
    assert is_enforced("x", tier=["HIGH"]) is False
    assert parse_spec("") == frozenset()


def test_retention_verdict_shape():
    from src.kernels.retention.config import RetentionConfig, parse_policy_spec
    from src.kernels.retention.lifecycle import LifecycleMetadata, RecordClass
    from src.kernels.retention.policy import _core_decide
    meta = LifecycleMetadata(record_id="r1", record_class=RecordClass.DERIVATIVE)
    cfg = RetentionConfig()
    for verdict in (
        {"action": "delete_derivative", "rationale": "x", "next_state": "ACTIVE", "deletable_target": "false"},
        {"action": "bogus", "rationale": "x", "next_state": "ACTIVE", "deletable_target": True},
        {"action": "keep", "rationale": "x" * 100000, "next_state": "ACTIVE", "deletable_target": 1},
        {"action": "delete_derivative", "rationale": "x", "next_state": "NOPE", "deletable_target": True},
    ):
        with patch("src.dual_engine.retention_policy.default_client") as dc:
            dc.return_value.call.return_value = verdict
            d = _core_decide("configurable", meta, cfg, meta.created_at)
            assert d.action == "keep" and d.deletable_target is False
    # garbage inputs never crash, never call core into a delete
    for args in [(None, cfg, 0), (meta, None, 0), (meta, cfg, "x"), (meta, cfg, float("nan"))]:
        d = _core_decide("configurable", *args)
        assert d.action == "keep" and d.deletable_target is False
    # config verdict shape
    for verdict in (
        {"mode": "DELETE_AFTER_DAYS", "delete_after_days": "false", "note": "x"},
        {"mode": "DELETE_AFTER_DAYS", "delete_after_days": -5, "note": "x"},
        {"mode": "BOGUS", "delete_after_days": None, "note": ["x"]},
        {"mode": "NO_DELETE", "delete_after_days": 5, "note": "x" * 100000},
    ):
        with patch("src.dual_engine.retention_planning.default_client") as dc:
            dc.return_value.call.return_value = verdict
            c = parse_policy_spec("DELETE_AFTER_DAYS:5")
            assert c.mode.value == "NO_DELETE" and c.delete_after_days is None
