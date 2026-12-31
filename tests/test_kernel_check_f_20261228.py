"""kernel-check-f: shadow vocab / spaced identity / shadow action."""
from src.common import kernel_value as k


def test_lifecycle_shadow_vocab_reads_true_word():
    for v in ("【paused】", "[paused]", "pau5ed", "p.aused",
              "pau/sed", "【ready】", "r3ady", "st0pped"):
        assert k.lifecycle_state(v) in ("paused", "ready", "stopped"), v
    assert k.lifecycle_state("【paused】") == "paused"
    for v in ("pau sed", "paused member", "superuser", "%70aused"):
        assert k.lifecycle_state(v) == "", v


def test_risk_and_authority_shadow_vocab_reads_true_word():
    assert k.risk_tier_or_none("【HIGH】") == "HIGH"
    assert k.risk_tier_or_none("H1GH") == "HIGH"
    assert k.risk_tier_or_none("h.igh") == "HIGH"
    assert k.risk_tier_or_none("【CRITICAL】") == "CRITICAL"
    assert k.risk_tier_or_none("CR1TICAL") == "CRITICAL"
    assert k.judged_authority_mode("【full】") == "full"
    assert k.judged_authority_mode("fu11") == "full"
    assert k.judged_authority_mode("【standard】") == "standard"
    for v in ("superuser", "high tier", "%48IGH"):
        assert k.risk_tier_or_none(v) is None, v


def test_spaced_token_identity_never_echoes():
    for v in ("teacher account:alice", "lead human密alice",
              "team nu11", "team gl0bal_legacy", "lead alice•bob"):
        assert k.safe_text(v) == "invalid", v
        assert not k._reason_ok(v), v
        assert k.enforcement_text_echo(v, 200, "FB") == "FB", v
    for v in ("Alice Smith", "read:docs guide", "café ★",
              "modern • calm", "Team: Alpha", "token count 5"):
        assert k.safe_text(v) == v, v
        assert k._reason_ok(v), v


def test_shadow_tier_spec_echo_and_action_refused():
    assert k.spec_echo("【HIGH】") == "HIGH"
    assert k.spec_echo("H1GH") == "HIGH"
    assert k.spec_echo("h.igh") == "HIGH"
    assert k.spec_echo("HIGH,【high】") == "HIGH"
    assert k.spec_echo("capability.retire") == "capability.retire"
    for a in ("h.igh", "c.ritical", "p.aused", "nu11.retire",
              "capability.nu11"):
        assert k.action_name_or_none(a) is None, a
        assert k.judged_enforced_actions([a]) == (), a
    assert k.action_name_or_none("oauth2.refresh") == "oauth2.refresh"
    assert k.action_name_or_none("account.retire") == "account.retire"
    # Registered policy actions are identifiers, not labelled
    # text (baseline collection crash on integration).
    assert k.action_name_or_none(
        "policy.register_rule") == "policy.register_rule"
    assert k.action_name_or_none(
        "policy.unregister_rule") == "policy.unregister_rule"
    assert k.action_name_or_none("sk-" + "a" * 24 + ".retire") is None
