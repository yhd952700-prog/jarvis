"""LiteLLM audit guard: virtual-key grant judgement.

Design learned from BerriAI/litellm (MIT outside litellm/enterprise/,
enterprise directory commercial, not touched): a virtual key carries
its own model allowlist, max_budget, expiry and blocked flag, checked
before any provider call; issuance above an upperbound is refused,
never silently clamped or widened.
"""
from src.common.model_value import (
    judged_virtual_key_issue,
    judged_virtual_key_use,
    virtual_key_may_call,
)

GRANT = {
    "models": ["deepseek-chat"],
    "max_budget": 5.0,
    "spent": 1.25,
    "expires_at": 2_000_000_000,
    "blocked": False,
}


def test_allowlisted_model_within_budget_and_expiry_allows():
    assert judged_virtual_key_use(
        GRANT, "deepseek-chat", now_epoch=1_900_000_000) == "allow"
    assert virtual_key_may_call(
        GRANT, "deepseek-chat", now_epoch=1_900_000_000) is True


def test_model_budget_expiry_blocked_each_deny_before_call():
    assert judged_virtual_key_use(
        GRANT, "gpt-5", now_epoch=1_900_000_000) == "deny_model"
    spent = dict(GRANT, spent=5.0)
    assert judged_virtual_key_use(
        spent, "deepseek-chat", now_epoch=1_900_000_000) == "deny_budget"
    assert judged_virtual_key_use(
        GRANT, "deepseek-chat", now_epoch=2_000_000_000) == "deny_expired"
    blocked = dict(GRANT, blocked=True)
    assert judged_virtual_key_use(
        blocked, "deepseek-chat", now_epoch=1_900_000_000) == "deny_blocked"
    assert virtual_key_may_call(
        blocked, "deepseek-chat", now_epoch=1_900_000_000) is False


def test_issue_above_upperbound_refused_never_clamped():
    assert judged_virtual_key_issue(5.0, 5.0) == 5.0
    assert judged_virtual_key_issue(2.5, 5.0) == 2.5
    assert judged_virtual_key_issue(5.01, 5.0) is None
    assert judged_virtual_key_issue(0, 5.0) is None
    assert judged_virtual_key_issue(-1, 5.0) is None


def test_garbage_grants_refused_never_allow():
    bad_grants = (
        None, "key", {},
        dict(GRANT, models="deepseek-chat"),
        dict(GRANT, models=[]),
        dict(GRANT, models=["deepseek-chat", "deepseek-chat"]),
        dict(GRANT, max_budget="5"),
        dict(GRANT, max_budget=True),
        dict(GRANT, spent=-0.01),
        dict(GRANT, spent=float("nan")),
        dict(GRANT, expires_at="tomorrow"),
        dict(GRANT, blocked="no"),
        dict(GRANT, extra="x"),
    )
    for bad in bad_grants:
        assert judged_virtual_key_use(
            bad, "deepseek-chat", now_epoch=1_900_000_000) is None
        assert virtual_key_may_call(
            bad, "deepseek-chat", now_epoch=1_900_000_000) is False
    assert judged_virtual_key_use(
        GRANT, " deepseek-chat", now_epoch=1_900_000_000) is None
    assert judged_virtual_key_use(
        GRANT, "deepseek-chat", now_epoch="now") is None
    assert judged_virtual_key_issue("5", 5.0) is None
    assert judged_virtual_key_issue(5.0, float("inf")) is None
