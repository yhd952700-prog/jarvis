"""OmniRoute audit guard: tier cascade fallback judgement.

Design learned from cheaper-inference/OmniRoute (MIT): 4-tier cascade
Subscription -> API -> Cheap -> Free; subscription-only routing never
silently falls to a billed tier; terminal connection states (banned /
expired / credits exhausted) are not cooldowns.
"""
from src.common.model_value import (
    judged_connection_state,
    judged_fallback_tier,
)


def test_cascade_only_moves_down():
    assert judged_fallback_tier("subscription", "api") == "api"
    assert judged_fallback_tier("api", "free") == "free"
    assert judged_fallback_tier("cheap", "free") == "free"
    # never climb back up, never stay
    assert judged_fallback_tier("free", "api") is None
    assert judged_fallback_tier("api", "subscription") is None
    assert judged_fallback_tier("api", "api") is None


def test_subscription_only_never_billed_fallback():
    assert judged_fallback_tier(
        "subscription", "api", subscription_only=True) is None
    assert judged_fallback_tier(
        "subscription", "cheap", subscription_only=True) is None
    assert judged_fallback_tier(
        "subscription", "free", subscription_only=True) is None
    # garbage flag never widens or narrows silently: refuse
    assert judged_fallback_tier(
        "subscription", "api", subscription_only="yes") is None
    assert judged_fallback_tier(
        "subscription", "api", subscription_only=1) is None


def test_garbage_tiers_refused():
    for bad in ("Subscription", "SUBSCRIPTION", " subscription",
                "sub", "", None, 1, True, "ｓubscription"):
        assert judged_fallback_tier(bad, "api") is None
        assert judged_fallback_tier("subscription", bad) is None


def test_terminal_states_are_not_cooldowns():
    for state in ("banned", "expired", "credits_exhausted"):
        assert judged_connection_state(state) == "terminal"
    for state in ("rate_limited", "cooldown", "healthy"):
        assert judged_connection_state(state) == "transient"
    for bad in ("Banned", " banned", "", None, 0, "unknown"):
        assert judged_connection_state(bad) is None
