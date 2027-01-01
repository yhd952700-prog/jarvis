"""ttl-check-e: direct-duration TTL faces, |= bypass, tampered cache.

Probes before fix: confirm/avatar/host/context/rate/inbox TTLs
went straight to duration_value, whose float() probe accepted
fullwidth/Arabic digits, underscores, signs, exponents and evil
float/str subclass hooks -- the shadow spellings ttl-check-d
rejected at the TTL authority. Auth TTL env read shadow digits
via int(float()). BoundedTtlDict |= bypassed __setitem__ (no
stamp, expired leak, key/max judgement skipped) and tampered
_ttl=inf kept entries forever while _ttl=str/_stamps garbage
crashed reads.
"""
import os

import pytest


class _EvilFloat(float):
    def __float__(self):
        return 30.0


def test_clamped_and_default_ttl_canonical_only():
    from src.common.ttl_value import clamped_ttl, ttl_or_default

    for shadow in ("３０", "٣٠", "1_000", "+30", "030", "1e3",
                   " 30 ", "30.", _EvilFloat(999), True, None,
                   float("nan"), float("inf")):
        assert clamped_ttl(shadow, default=10.0, low=1.0,
                           high=30.0) == 10.0, shadow
        assert ttl_or_default(shadow, 10.0, low=1.0,
                              high=30.0) == 10.0, shadow
    assert clamped_ttl("30", default=10.0, low=1.0, high=30.0) == 30.0
    assert clamped_ttl(999, default=10.0, low=1.0, high=30.0) == 30.0
    assert clamped_ttl(0, default=10.0, low=1.0, high=30.0) == 1.0
    assert ttl_or_default("30.5", 10.0, low=1.0, high=60.0) == 30.5
    assert ttl_or_default(999, 10.0, low=1.0, high=30.0) == 10.0
    # Garbage default/window never rides or crashes.
    assert clamped_ttl("x", default=float("inf"), low=1.0,
                       high=30.0) == 1.0
    assert ttl_or_default("x", "junk", low=1.0, high=30.0) == 1.0


def test_direct_ttl_faces_reject_shadow_and_evil(tmp_path):
    from src.avatar_state.engine import AvatarStateEngine
    from src.ai.host_command.approval import ApprovalInterface
    from src.automation.confirm import SqliteConfirmationBroker

    for shadow in ("３", "1_0", _EvilFloat(999)):
        with pytest.raises(ValueError):
            AvatarStateEngine(clock=lambda: 1000.0,
                              completed_ttl_seconds=shadow)
        with pytest.raises(ValueError):
            AvatarStateEngine(clock=lambda: 1000.0,
                              event_ttl_seconds=shadow)
    engine = AvatarStateEngine(clock=lambda: 1000.0,
                               completed_ttl_seconds="3")
    assert engine._completed_ttl == 3.0

    for shadow in ("３０", _EvilFloat(999)):
        with pytest.raises(ValueError):
            ApprovalInterface(ttl_seconds=shadow)
    assert ApprovalInterface(ttl_seconds="30")._ttl == 30.0

    broker = SqliteConfirmationBroker(
        str(tmp_path / "c.db"), clock=lambda: 1000.0,
        max_ttl="３０")
    # Shadow max_ttl reads the shipped default window, and a
    # shadow issue TTL gets the short safe window, never 30.
    assert broker._max_ttl == 30.0
    ticket = broker.issue(
        principal="alice", principal_kind="human", session_id="s1",
        step_no=1, action_fingerprint="a" * 64, preview="x",
        ttl_seconds="３０")
    assert ticket.expires_at == 1010.0
    ticket = broker.issue(
        principal="alice", principal_kind="human", session_id="s1",
        step_no=2, action_fingerprint="b" * 64, preview="x",
        ttl_seconds="30")
    assert ticket.expires_at == 1030.0


def test_context_rate_inbox_ttl_shadow_reads_default():
    from src.ai.context_compression import SpaceOriginalStore
    from src.gateway.rate_limiter import RateLimiter
    from src.gateway.inbox_store import _entry_live

    assert SpaceOriginalStore(
        base=None, ttl_seconds="３６００")._ttl == 24 * 3600
    assert SpaceOriginalStore(
        base=None, ttl_seconds="3600")._ttl == 3600.0
    assert RateLimiter(idle_ttl_seconds="３６００")._idle_ttl == 600.0
    assert RateLimiter(idle_ttl_seconds="3600")._idle_ttl == 3600.0
    # Stored dedupe ttl shadow spelling reads the default window:
    # a committed row seen 400s ago with shadow ttl "１" must not
    # shrink the anti-replay block to 1s.
    entry = {"seen_at": 1000.0, "state": "committed", "ttl": "１"}
    assert _entry_live(entry, 1400.0) is True
    entry = {"seen_at": 1000.0, "state": "committed", "ttl": "1"}
    assert _entry_live(entry, 1400.0) is False


def test_auth_ttl_env_shadow_reads_default(monkeypatch):
    from src.gateway.auth import _refresh_ttl_seconds, _ttl_seconds

    monkeypatch.setenv("JARVIS_AUTH_TTL_SECONDS", "９００")
    assert _ttl_seconds() == 900
    monkeypatch.setenv("JARVIS_AUTH_TTL_SECONDS", "1_000")
    assert _ttl_seconds() == 900
    monkeypatch.setenv("JARVIS_AUTH_TTL_SECONDS", "1e3")
    assert _ttl_seconds() == 900
    monkeypatch.setenv("JARVIS_AUTH_TTL_SECONDS", "1000")
    assert _ttl_seconds() == 1000
    monkeypatch.setenv("JARVIS_AUTH_TTL_SECONDS", "30")
    assert _ttl_seconds() == 60  # finite clamps to minimum
    monkeypatch.setenv("JARVIS_AUTH_REFRESH_TTL_SECONDS", "９００００")
    assert _refresh_ttl_seconds() == 7 * 24 * 3600
    monkeypatch.delenv("JARVIS_AUTH_TTL_SECONDS")
    assert _ttl_seconds() == 900


def test_bounded_ttl_dict_ior_judged_and_stamped():
    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: now[0])
    cache["a"] = 1
    now[0] += 100  # a expired
    cache |= {"b": 2}
    assert dict(cache) == {"b": 2}
    assert cache["b"] == 2
    cache |= [("c", 3), ("d", 4)]
    assert len(cache) == 2  # max_entries still enforced
    with pytest.raises(TypeError):
        cache |= {("bad", object()): 1}
    with pytest.raises((TypeError, ValueError)):
        cache |= 42


def test_bounded_ttl_dict_tampered_internals():
    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                           clock=lambda: now[0])
    cache["a"] = 1
    cache._ttl = float("inf")  # tampered: never permanent
    now[0] += 10 ** 9
    assert "a" not in cache
    cache._ttl = "x"  # tampered: never crash
    assert len(cache) == 0
    now[0] = 1000.0
    cache2 = BoundedTtlDict(ttl_seconds=10, max_entries=2,
                            clock=lambda: now[0])
    cache2._max_entries = 10 ** 9
    for i in range(5):
        cache2[f"k{i}"] = i
    assert len(cache2) <= 1024
    # 2026-12-31 OSS face swap: storage is cachetools.TTLCache,
    # hand-written _stamps table deleted. Tampered _cache fails
    # closed empty; dict-base bypass writes never leak.
    cache2._cache = "junk"
    assert len(cache2) == 0
    dict.__setitem__(cache2, "raw", 1)  # bypass write, no TTL entry
    assert "raw" not in cache2
    assert dict(cache2) == {}
    assert os.environ.get("TTL_CHECK_E") is None
