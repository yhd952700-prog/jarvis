"""semaphore-check-d guards (20261228): residual shapes --
ideographic dot/colon scope second identities, Tiered bucket
key collision, ExportPool tamper widening past built caps,
AttemptLimiter shadow rows/future events/tampered table,
garbage-prefix hiding in tiers/call-slot grants."""
import time

import pytest

from src.common import semaphore_value as sv


def test_scope_ideographic_dot_colon_one_bucket():
    assert sv.scope_id_or_none("alice。bob") == "alice.bob"
    assert sv.scope_id_or_none("alice｡bob") == "alice.bob"
    assert sv.scope_id_or_none("activate∶alice") == "activate:alice"
    assert sv.scope_id_or_none("activate꞉alice") == "activate:alice"
    assert sv.scope_id_or_none("a。。b") is None
    assert sv.scope_id_or_none("alice.bob") == "alice.bob"
    assert sv.scope_id_or_none("llama3:8b") == "llama3:8b"
    assert sv.scope_id_or_none("café") == "café"


def test_tiered_bucket_key_no_collision():
    from src.security.platform20 import TieredRateLimiter

    limiter = TieredRateLimiter({"free": {"limit": 1, "window": 3600}})
    assert limiter.check("a:b", "c", "free", "tool")["allowed"] is True
    # A different (space, bot) pair must not share that bucket.
    assert limiter.check("a", "b:c", "free", "tool")["allowed"] is True
    assert limiter.check("a:b", "c", "free", "tool")["allowed"] is False


def test_export_pool_tamper_never_widens_built_caps():
    from src.gateway.export_pool import ExportPool

    pool = ExportPool(max_workers=1, max_tasks_per_thread=1,
                      max_queue=1)
    try:
        pool._max_workers = 64
        pool._max_tasks = 100000
        pool._max_queue = None
        assert pool.run(lambda: 42) == 42
        assert pool.max_workers == 1
        assert pool.max_queue == 1
        assert pool._max_tasks == 1
        pool._max_workers = "garbage"
        pool._max_queue = "garbage"
        assert pool.run(lambda: 7) == 7
        assert pool.max_workers == 1
        assert pool.max_queue == 1
    finally:
        pool.shutdown(wait=True)
    assert sv.pool_history_judged(
        ["jarvis-export-1", "jarvis-export-١٢٣", "jarvis-export-²",
         "jarvis-export-007", "jarvis-export-0",
         "jarvis-export-9999999999999"]) == ["jarvis-export-1"]


def test_attempt_limiter_shadow_future_tampered():
    from src.kernels.identity._accounts import AccountError, AttemptLimiter

    now = time.monotonic()
    limiter = AttemptLimiter()
    limiter._events = {"Alice": [now, now], "alice": []}
    with pytest.raises(AccountError):
        limiter.check("alice", limit=2, window=60)
    # Future-dated stock events never lock the key forever.
    limiter._events = {"alice": [now + 100000]}
    limiter.check("alice", limit=1, window=60)
    # Tampered table/lock never crash the check/register faces.
    limiter._events = ["alice"]
    limiter._lock = "garbage"
    limiter.check("alice", limit=1, window=60)
    limiter.register("alice")
    with pytest.raises(AccountError):
        limiter.check("alice", limit=1, window=60)
    limiter.reset("ALICE")
    limiter.check("alice", limit=1, window=60)


def test_garbage_prefix_never_hides_tier_or_grants():
    tiers = {f"junk{i}!": {"limit": 1, "window": 60}
             for i in range(20000)}
    tiers["free"] = {"limit": 5, "window": 60}
    assert sv.tiers_snapshot(tiers) == {
        "free": {"limit": 5, "window": 60}}
    real = {object() for _ in range(5)}
    grants = {f"garbage token {i}!" for i in range(20000)} | real
    in_use, judged = sv.call_slot_ledger(0, grants, cap=48)
    assert in_use == 5
    assert judged == real
