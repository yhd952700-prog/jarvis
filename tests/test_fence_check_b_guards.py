"""Fence-check-b guards (20261227): residual fence presentation/cache.

Fence-check judged identity/token/stored rows. This batch covers the
faces around it: default-fence install status (tampered "false" read
as installed in readiness), failure-record secret riding, attach
config echo, process-lease cache scope, and garbage counters/era.
"""
import pytest

from src.kernels.execution import fence as F
from src.kernels.execution.fence import (
    ExecutorFence,
    ExecutorFenceDenied,
    InMemoryExecutorLease,
)


@pytest.fixture(autouse=True)
def _clean():
    F.reset_default_fence_status()
    F.reset_process_executor_lease_for_testing()
    yield
    F.reset_default_fence_status()
    F.reset_process_executor_lease_for_testing()


def test_install_status_tampered_reads_not_installed():
    F._DEFAULT_FENCE_STATUS.update({
        "attached": "false", "error": {"secret": "sk-123"},
        "failed_at": "banana", "attached_at": float("inf")})
    status = F.get_default_fence_status()
    assert status["attached"] is False
    assert status["error"] is None
    assert status["failed_at"] is None
    assert status["attached_at"] is None
    F._DEFAULT_FENCE_STATUS.update({"attached": 1, "error": "x" * 5000})
    status = F.get_default_fence_status()
    assert status["attached"] is False
    assert status["error"] is None or len(status["error"]) <= 512


def test_failure_record_never_rides_secret_or_garbage():
    F.record_default_fence_failure(RuntimeError("token=sk-secret-" + "x" * 5000))
    status = F.get_default_fence_status()
    assert status["attached"] is False
    assert "sk-secret" not in (status["error"] or "")
    assert len(status["error"] or "") <= 512
    F.record_default_fence_failure({"secret": "sk-9"})
    status = F.get_default_fence_status()
    assert "sk-9" not in (status["error"] or "")


def test_attach_config_garbage_not_echoed():
    for kw in (dict(backend={"secret": "sk-1"}),
               dict(backend="bogus-secret-xyz")):
        with pytest.raises(ValueError) as exc:
            F.attach_default_executor_fence(**kw)
        assert "sk-1" not in str(exc.value)
        assert "bogus-secret-xyz" not in str(exc.value)


def test_process_cache_scope_and_tamper():
    fence = ExecutorFence(InMemoryExecutorLease())
    F.set_executor_fence(fence)
    ctx1 = F._acquire_process_executor_lease(
        fence, "exec-1", "owner-a", ("admin", "read"), 30)
    # A narrower session must not inherit the broad cached grant.
    ctx2 = F._acquire_process_executor_lease(
        fence, "exec-1", "owner-a", ("read",), 30)
    assert ctx2.granted_capabilities == ("read",)
    # A different executor must not inherit exec-1's identity.
    ctx3 = F._acquire_process_executor_lease(
        fence, "exec-2", "owner-b", ("read",), 30)
    assert ctx3.executor_id == "exec-2"
    assert ctx1.executor_id == "exec-1"
    # Tampered cache is dropped, never returned as a context.
    F._PROC_EXECUTOR_CTX = {"secret": 1}
    ctx4 = F._acquire_process_executor_lease(
        fence, "exec-3", "owner-c", (), 30)
    assert ctx4.executor_id == "exec-3"


def test_counters_era_and_garbage_faces_fail_closed():
    F._FENCE_DENIALS = "false"
    try:
        assert F.get_executor_fence_total() == 0
    finally:
        F._FENCE_DENIALS = 0

    class BadLease(InMemoryExecutorLease):
        def force_new_era(self):
            return {"secret": "sk-2"}

    with pytest.raises(ExecutorFenceDenied):
        ExecutorFence(BadLease()).force_new_era()
    with pytest.raises(ExecutorFenceDenied):
        F.require_executor_lease({"secret": 1}, None, "act")
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        F.unbind_executor_fence({"secret": 1})
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        ExecutorFence({"secret": 1})
