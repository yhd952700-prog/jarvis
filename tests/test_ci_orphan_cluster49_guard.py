"""orphan cluster49 guard: fence correlation key + signum enum.

CI 52942131630 FAILED303: decorator gate denied a valid identity
when the label:value consume key read secret-shaped for a uuid
correlation id; physical-pause signal never installed because
signum judgement refused the canonical signal.Signals enum.
"""
import signal

import pytest

from src.common.signal_value import signum_or_none
from src.kernels.execution.fence import (
    ExecutorFence,
    InMemoryExecutorLease,
    ReplayDetectedError,
)

# uuid whose "test.fence.demo:<hex>" consume key is refused by
# correlation judgement as a labelled secret (probe-proven).
SECRET_SHAPED_CID = "da6858f313f74e9a8a95142b40f33324"


def test_fence_secret_shaped_correlation_key_allows_then_replay_denied():
    fence = ExecutorFence(InMemoryExecutorLease())
    ctx = fence.acquire_for("e1", "owner", ["cap.a"], ttl_sec=30.0)
    fence.enforce(ctx, "test.fence.demo", (), correlation_id=SECRET_SHAPED_CID)
    with pytest.raises(ReplayDetectedError):
        fence.enforce(ctx, "test.fence.demo", (),
                      correlation_id=SECRET_SHAPED_CID)


def test_signum_accepts_canonical_signal_enum_only():
    if hasattr(signal, "SIGUSR1"):
        assert signum_or_none(signal.SIGUSR1) == int(signal.SIGUSR1)
    assert signum_or_none(2) == 2
    assert signum_or_none(True) is None
    assert signum_or_none(type("E", (int,), {})(2)) is None
    assert signum_or_none(9999) is None
