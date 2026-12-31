"""ABAC check 2026-12-26 guards (docs/ABAC-CHECK-20261226.md)."""
from src.kernels.policy import (
    PolicyAction, PolicyCondition, PolicyEffect, PolicyEngine,
    PolicyOperator, PolicyRule, PolicyScope)
from src.kernels.security import (
    ABATCondition, AccessDecision, SecurityEngine)


def _rule(rid, action, conditions, precedence=10, **kw):
    return PolicyRule(id=rid, name=rid, description=rid,
                      conditions=conditions, action=action,
                      precedence=precedence, **kw)


def _cond(attr, op, value, negate=False):
    return PolicyCondition(attr, op, value, negate)


def test_condition_strict_types_and_missing_refs():
    assert _cond("x", PolicyOperator.EQ, True).evaluate({"x": 1}) is False
    assert _cond("x", PolicyOperator.EQ, False).evaluate({"x": 0}) is False
    assert _cond("x", PolicyOperator.IN, [True]).evaluate({"x": 1}) is False
    assert _cond("x", PolicyOperator.GT, 0).evaluate({"x": True}) is False
    assert _cond("x", PolicyOperator.GT, 10).evaluate(
        {"x": float("inf")}) is False
    assert _cond("x", PolicyOperator.NEQ, "$y").evaluate({"x": "a"}) is False
    assert _cond("x", PolicyOperator.NOT_IN, "$y").evaluate(
        {"x": "a"}) is False
    assert _cond("x", PolicyOperator.NOT_IN, "eng").evaluate(
        {"x": "eng"}) is False
    assert _cond("x", PolicyOperator.EQ, "a", negate="false").evaluate(
        {"x": "b"}) is False
    assert _cond("x", "bogus", "a", negate=True).evaluate({"x": "a"}) is False
    assert _cond("x", PolicyOperator.EQ, [1, True]).evaluate(
        {"x": [1, 1]}) is False
    assert _cond("x", PolicyOperator.EQ, [1, True]).evaluate(
        {"x": [1, True]}) is True


def test_contains_and_regex_never_substring_or_repr():
    cap = _cond("agent.capabilities", PolicyOperator.CONTAINS,
                "$action.required_capability", negate=True)
    ctx = {"agent": {"capabilities": "admin"},
           "action": {"required_capability": "min"}}
    assert cap.evaluate(ctx) is True  # not held -> deny rule applies
    assert _cond("x", PolicyOperator.CONTAINS, True).evaluate(
        {"x": [1]}) is False
    assert _cond("x", PolicyOperator.CONTAINS, "admin").evaluate(
        {"x": {"admin": 0}}) is False
    assert _cond("x", PolicyOperator.CONTAINS, "core").evaluate(
        {"x": ["core"]}) is True
    assert _cond("x", PolicyOperator.REGEX, "[").evaluate({"x": "a"}) is False
    assert _cond("x", PolicyOperator.REGEX, ".*").evaluate(
        {"x": {"a": 1}}) is False
    assert _cond("x", PolicyOperator.REGEX, r"user-\d+").evaluate(
        {"x": "user-42"}) is True


def test_rule_shape_and_enabled_judged():
    e = PolicyEngine()
    bad = _rule("bad_prec", PolicyAction.ALLOW, [], precedence="high")
    assert e.register_rule(bad) is False
    assert e.get_rule("bad_prec") is None
    bad2 = _rule("bad_enabled", PolicyAction.ALLOW, [], enabled="false")
    assert e.register_rule(bad2) is False
    bad3 = _rule(["x"], PolicyAction.ALLOW, [])
    assert e.register_rule(bad3) is False
    off = _rule("off", PolicyAction.ALLOW,
                [_cond("x", PolicyOperator.EQ, 1)], enabled=False)
    assert e.register_rule(off) is True
    assert e._evaluate_decision({"action": {}, "x": 1}).decision \
        is PolicyEffect.DENY
    # stored garbage enabled (direct insertion) never applies
    e._rules["off"].enabled = "false"
    assert e._evaluate_decision({"action": {}, "x": 1}).decision \
        is PolicyEffect.DENY
    assert e.stats()["enabled_rules"] == 6


def test_live_aliases_cannot_mutate_engine():
    e = PolicyEngine()
    prot = e.get_rule("default_deny")
    prot.action = PolicyAction.ALLOW
    prot.precedence = 9999
    prot.conditions = []
    assert e._evaluate_decision({"action": {"name": "x"}}).decision \
        is PolicyEffect.DENY
    mine = _rule("mine", PolicyAction.ALLOW,
                 [_cond("x", PolicyOperator.EQ, 1)], precedence=500)
    assert e.register_rule(mine) is True
    mine.conditions = []
    mine.precedence = 9999
    assert e._evaluate_decision({"action": {}, "x": 2}).decision \
        is PolicyEffect.DENY
    listed = e.list_rules()
    listed[0].action = PolicyAction.ALLOW
    assert e._evaluate_decision({"action": {"name": "x"}}).decision \
        is PolicyEffect.DENY


def test_unknown_set_scope_and_tie_fail_closed():
    e = PolicyEngine()
    e.register_rule(_rule("allow1", PolicyAction.ALLOW,
                          [_cond("x", PolicyOperator.EQ, 1)]))
    assert e._evaluate_decision(
        {"action": {}, "x": 1}, policy_set_id="nope").decision \
        is PolicyEffect.DENY
    assert e._evaluate_decision(
        {"action": {}, "x": 1}, policy_set_id=["x"]).decision \
        is PolicyEffect.DENY
    assert e._evaluate_decision(
        {"action": {}, "x": 1}, scope="bogus").decision \
        is PolicyEffect.DENY
    assert e._evaluate_decision(
        {"action": {}, "x": 1}, scope=PolicyScope.L0).decision \
        is PolicyEffect.ALLOW
    e.register_rule(_rule("deny1", PolicyAction.DENY,
                          [_cond("x", PolicyOperator.EQ, 1)]))
    # equal precedence: DENY wins regardless of registration order
    assert e._evaluate_decision({"action": {}, "x": 1}).decision \
        is PolicyEffect.DENY
    assert e._evaluate_decision(["not-a-dict"]).decision \
        is PolicyEffect.DENY
    assert e.unregister_rule(["x"]) is False
    assert e.get_rule(["x"]) is None


def test_policy_set_copies_and_duplicate_refused():
    e = PolicyEngine()
    e.register_rule(_rule("set_allow", PolicyAction.ALLOW,
                          [_cond("x", PolicyOperator.EQ, 1)]))
    ps = e.create_policy_set("ps1", "PS1", "d", ["set_allow", "nope", 7])
    assert [r.id for r in ps.rules] == ["set_allow"]
    ps.rules[0].conditions = []
    got = e.get_policy_set("ps1")
    assert got is not ps
    assert e._evaluate_decision(
        {"action": {}, "x": 2}, policy_set_id="ps1").decision \
        is not PolicyEffect.ALLOW
    try:
        e.create_policy_set("ps1", "again", "d", [])
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_security_abac_returned_rule_is_copy():
    e = SecurityEngine()
    e.initialize()
    rule = e.set_abac_rule("doc:read", "dept", ABATCondition.EQUALS, "eng")
    e.set_principal_attributes("p1", {"dept": "sales"})
    assert e.check_abac("p1", "doc:read") is AccessDecision.DENY
    rule.condition_value = "sales"
    rule.enabled = False
    assert e.check_abac("p1", "doc:read") is AccessDecision.DENY
    e.set_principal_attributes("p1", {"dept": "eng"})
    assert e.check_abac("p1", "doc:read") is AccessDecision.ALLOW
