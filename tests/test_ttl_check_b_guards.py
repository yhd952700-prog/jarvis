"""TTL residual guards b (ttl-check-b 20261227).

First batch judged prompt/performance/storage/env TTLs. Residual:
memory-kernel TTL crashed on numeric seconds (the shape
agent_bindings sends), negative/huge timedeltas were born
expired/near-permanent, timedelta(0) read tier default; workflow
approval timeout_seconds crashed int() on garbage and huge values
minted near-permanent approvals; toast container title/body rode
repr (with secrets) to screen and a huge clock made expires==now.
"""
import math
from datetime import timedelta

import pytest

GARBAGE = [math.nan, math.inf, -5, True, {"token": "secret"}, [60], "false"]


def test_memory_kernel_ttl_shapes(tmp_path):
    from src.kernels.memory import MemoryKernel, MemoryTier

    kernel = MemoryKernel(db_path=str(tmp_path / "m.db"))
    kernel.initialize()
    # Numeric seconds (agent_bindings shape) work, judged.
    entry = kernel.store("a", "v", tier=MemoryTier.MID_TERM, ttl=60,
                         space_id="s1")
    assert entry.expires_at is not None
    entry = kernel.store("b", "v", tier=MemoryTier.MID_TERM,
                         ttl=timedelta(seconds=60), space_id="s1")
    assert entry.expires_at is not None
    # Zero expires now, never tier default.
    entry = kernel.store("c", "v", tier=MemoryTier.MID_TERM,
                         ttl=timedelta(0), space_id="s1")
    assert entry.expires_at <= entry.created_at
    for ttl in GARBAGE + [timedelta(seconds=-5), timedelta(days=36500),
                          10 ** 18]:
        with pytest.raises(ValueError) as exc:
            kernel.store("d", "v", tier=MemoryTier.MID_TERM, ttl=ttl,
                         space_id="s1")
        assert "secret" not in str(exc.value)


def test_agent_binding_ttl_bounded():
    from src.ai.agent_bindings import AgentMemory

    binding = AgentMemory.__new__(AgentMemory)
    binding.principal = "alice"
    binding.space_id = "s1"
    from src.kernels.memory import MemoryTier
    binding.default_tier = MemoryTier.MID_TERM

    class FakeKernel:
        def store(self, key, value, **kw):
            return kw

    binding._kernel = FakeKernel()
    out = binding.store("k", "v", ttl=60)
    assert out["ttl"] == 60
    for ttl in (10 ** 18, math.inf, {"token": "secret"}):
        with pytest.raises(ValueError) as exc:
            binding.store("k", "v", ttl=ttl)
        assert "secret" not in str(exc.value)


def test_workflow_approval_timeout_judged(tmp_path):
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "w.db"))
    base = dict(run_id="r", step_id="s", node_id="n", def_id="d",
                title="t", operation="op", reason="r",
                approvers=["alice"], submitted_by="bob",
                owner_account_id="alice")
    ok = store.create_approval(timeout_seconds=3600, **base)
    assert ok["expires_at"] > ok["created_at"]
    none = store.create_approval(timeout_seconds=0, **base)
    assert none["expires_at"] is None
    for timeout in GARBAGE + [10 ** 18]:
        with pytest.raises(ValueError) as exc:
            store.create_approval(timeout_seconds=timeout, **base)
        assert "secret" not in str(exc.value)


def test_toast_container_shapes_never_ride():
    from src.common.toast_spec import make_toast

    with pytest.raises(ValueError) as exc:
        make_toast("info", {"token": "secret"})
    assert "secret" not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        make_toast(["info"], "t")
    assert "info" not in str(exc.value)
    toast = make_toast("info", "t", body={"token": "secret"},
                       dedupe_key={"token": "secret"})
    assert "secret" not in toast["body"]
    assert toast["dedupe_key"] is None
    with pytest.raises(ValueError):
        make_toast("info", "t", now=1e308)
    ok = make_toast("info", "t", now=1700000000)
    assert ok["expires_at"] == 1700000005
