"""TTL residual guards (ttl-check 20261227).

Expiry/clock batches judged epoch/ISO and injected clocks; residual
TTL surfaces still turned garbage TTL into never-expire entries,
crashed on numeric strings/containers, returned expired values, or
let env TTL make one-time tokens effectively permanent.
"""
import math


def test_env_ttl_cannot_make_tokens_permanent(monkeypatch):
    from src.gateway import local_proof, recovery_handoff

    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "1" + "0" * 100)
    assert 0 < local_proof.ttl_seconds() <= 3600
    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "nan")
    assert local_proof.ttl_seconds() == local_proof.DEFAULT_PROOF_TTL_SECONDS
    monkeypatch.setenv(local_proof.PROOF_TTL_ENV, "0")
    assert local_proof.ttl_seconds() == 0  # documented test contract

    monkeypatch.setenv(
        recovery_handoff.FALLBACK_TTL_ENV, "1" + "0" * 100)
    assert 0 < recovery_handoff._fallback_ttl_seconds() <= 3600
    monkeypatch.setenv(recovery_handoff.FALLBACK_TTL_ENV, "-999999")
    assert recovery_handoff._fallback_ttl_seconds() >= 0
    monkeypatch.setenv(recovery_handoff.FALLBACK_TTL_ENV, "nan")
    assert recovery_handoff._fallback_ttl_seconds() == \
        recovery_handoff.DEFAULT_FALLBACK_TTL_SECONDS


def test_activation_code_ttl_env_and_seconds(monkeypatch):
    from src.kernels.identity import _accounts

    monkeypatch.setenv(_accounts.ACTIVATION_TTL_ENV, "inf")
    assert _accounts.activation_ttl_seconds() == \
        _accounts.DEFAULT_ACTIVATION_TTL_SECONDS
    monkeypatch.setenv(_accounts.ACTIVATION_TTL_ENV, "1e308")
    assert _accounts.activation_ttl_seconds() <= 30 * 24 * 3600
    # Direct seconds: garbage/huge must not crash or mint permanent
    # codes; judged into the same bounded window.
    for seconds in (math.nan, math.inf, {"token": "secret"}, 10 ** 30):
        stamp = _accounts.expires_at(seconds)
        assert isinstance(stamp, str) and stamp


def test_avatar_event_ttl_and_clock_judged():
    from src.avatar_state.engine import AvatarEvent, AvatarStateEngine

    # Numeric-string TTL judged at construct, stored as a number:
    # an old event is expired, not a TypeError.
    engine = AvatarStateEngine(clock=lambda: 1000.0, event_ttl_seconds="5")
    result = engine.apply(
        AvatarEvent(agent_id="a", type="task.started", timestamp=900.0))
    assert result.applied is False
    assert result.reason.value == "expired"
    # Garbage clock cannot bypass event TTL (falls back to real
    # wall clock, so the ancient event is expired) nor crash.
    for clock in (lambda: math.nan, lambda: True, lambda: "x"):
        engine = AvatarStateEngine(clock=clock, event_ttl_seconds=5)
        result = engine.apply(
            AvatarEvent(agent_id="a", type="task.started", timestamp=900.0))
        assert result.applied is False
        assert result.reason.value == "expired"
        engine.snapshot_all()  # no crash on garbage clock
