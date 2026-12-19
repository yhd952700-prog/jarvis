"""Agent 绑定面 tests（agent_factory 已退役，见 test_orch_retire_six6）。

Agent 本体生命周期在 employee.Agent；AgentMemory/AgentPolicy 为
agent-scoped 绑定（src.ai.agent_bindings 唯一面）。
"""
import uuid

from src.ai.agent_bindings import AgentMemory, AgentPolicy
from src.ai.employee import Agent, AgentStatus


class _StubProvider:
    def generate_with_retry(self, prompt, **kwargs):
        return "stub-response"


def _make_agent() -> Agent:
    return Agent(id="a1", agent_type="general", name="a1",
                 provider=_StubProvider())


class TestAgentStatusLifecycle:
    def test_status_has_lifecycle_states(self):
        assert AgentStatus.PAUSED.value == "paused"
        assert AgentStatus.STOPPED.value == "stopped"
        assert AgentStatus.RECOVERING.value == "recovering"

    def test_pause_resume(self):
        agent = _make_agent()
        assert agent.pause() is True
        assert agent.status == AgentStatus.PAUSED
        assert agent.resume() is True
        assert agent.status == AgentStatus.IDLE

    def test_stop_is_terminal_and_not_resumable(self):
        agent = _make_agent()
        assert agent.stop() is True
        assert agent.resume() is False
        assert agent.status == AgentStatus.STOPPED

    def test_checkpoint_and_recover(self):
        agent = _make_agent()
        agent.status = AgentStatus.RUNNING
        agent.current_task = "task-x"
        agent.completed_tasks = 3
        snap = agent.checkpoint()
        assert snap["status"] == "running"
        agent.stop()
        agent.completed_tasks = 0
        assert agent.recover() is True
        assert agent.current_task == "task-x"
        assert agent.completed_tasks == 3

    def test_recover_without_checkpoint_returns_false(self):
        assert _make_agent().recover() is False


class TestAgentMemoryBinding:
    def test_store_and_recall_roundtrip(self):
        name = f"test-{uuid.uuid4().hex[:8]}"
        mem = AgentMemory(principal=name)
        mem.store("fact", "value-1")
        entry = mem.recall("fact")
        assert entry is not None
        assert entry.value == "value-1"
        assert f"agent:{name}" in entry.tags

    def test_cross_agent_isolation(self):
        a = AgentMemory(principal=f"a-{uuid.uuid4().hex[:8]}")
        b = AgentMemory(principal=f"b-{uuid.uuid4().hex[:8]}")
        a.store("a-key", "A")
        b.store("b-key", "B")
        assert a.recall("a-key").value == "A"
        assert a.recall("b-key") is None
        assert b.recall("b-key").value == "B"
        assert b.recall("a-key") is None


class TestAgentPolicyBinding:
    def test_authorize_returns_real_decision(self):
        policy = AgentPolicy(principal=f"test-{uuid.uuid4().hex[:8]}",
                             capabilities=["read"])
        decision = policy.authorize("read")
        assert decision is not None
        assert decision.is_allowed is False  # default-deny
        assert isinstance(decision.traceability, list)


class TestEndToEnd:
    def test_minimal_closed_loop(self):
        """Agent 直构 → execute → memory store/recall → policy authorize。"""
        name = f"test-{uuid.uuid4().hex[:8]}"
        agent = Agent(id=name, agent_type="worker", name=name,
                      provider=_StubProvider())
        result = agent.execute("produce a report")
        assert result["status"] == "completed"
        assert result["result"] == "stub-response"
        memory = AgentMemory(principal=name)
        memory.store("last_result", result["result"])
        assert memory.recall("last_result").value == "stub-response"
        decision = AgentPolicy(principal=name, capabilities=["write"]).authorize("write")
        assert decision.is_allowed is False
