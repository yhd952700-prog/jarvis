"""lifecycle-check 20261226 guards: Agent lifecycle shapes fail-closed."""
import math
import pytest
from src.ai.employee import Agent, AgentStatus

class _Provider:
    def __init__(self): self.calls = []
    def generate_with_retry(self, prompt, **kw):
        self.calls.append((prompt, kw)); return "ok"

def _mk(provider=None, **kw):
    d = dict(id="a1", agent_type="general", name="A",
             provider=provider or _Provider())
    d.update(kw); return Agent(**d)

def test_paused_stopped_execute_refused():
    for st in (AgentStatus.PAUSED, AgentStatus.STOPPED, "paused", " stopped "):
        p = _Provider(); a = _mk(p, status=st)
        r = a.execute("hi")
        assert r["status"] == "failed" and p.calls == []
        assert a.completed_tasks == 0 and a.failed_tasks == 0
    a = _mk(); a.status = ["paused"]  # mutated garbage
    p = a.provider; r = a.execute("hi")
    assert r["status"] == "failed" and p.calls == []

def test_string_status_normalized_transitions():
    a = _mk(status="paused"); assert a.status is AgentStatus.PAUSED
    assert a.resume() is True and a.status is AgentStatus.IDLE
    a = _mk(status="idle"); assert a.pause() is True
    assert a.checkpoint()["status"] == "paused"
    with pytest.raises(ValueError):
        _mk(status="banana")

def test_recover_garbage_and_terminal():
    for cs in (["x"], "junk", 42):
        a = _mk(); a.checkpoint_state = cs
        assert a.recover() is False
    # 既有契约: checkpoint->stop->recover 是离线恢复路径, 保留;
    # STOPPED 期间 execute 拒绝见首测。
    a = _mk(); a.checkpoint(); a.stop()
    assert a.recover() is True and a.status is AgentStatus.IDLE
    a = _mk(); a.checkpoint_state = {
        "current_task": ["t"],
        "metadata": {"token": "SECRET", "bot_key": "b"}}
    assert a.recover() is True and a.current_task is None
    assert "token" not in a.metadata and a.metadata["bot_key"] == "b"

def test_checkpoint_clean_counts_alias():
    a = _mk(metadata={"token": "SECRET", "nested": {"x": 1}},
            completed_tasks=float("nan"), total_latency_ms=float("inf"))
    snap = a.checkpoint()
    assert "token" not in snap["metadata"]
    assert snap["completed_tasks"] == 0
    assert math.isfinite(snap["total_latency_ms"])
    snap["metadata"]["nested"]["x"] = 99
    assert a.metadata["nested"]["x"] == 1

def test_execute_task_shape_and_kwargs():
    p = _Provider(); a = _mk(p)
    r = a.execute(123)
    assert r["status"] == "failed" and p.calls == []
    r = a.execute("hi", approval_id="X", token="SECRET", temperature=0.5)
    assert r["status"] == "completed"
    assert p.calls[0][1] == {"temperature": 0.5}
