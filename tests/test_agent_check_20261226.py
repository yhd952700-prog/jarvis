"""agent-check 20261226 guards: agent bindings + registry shapes fail-closed."""
import pytest

from src.ai.agent_bindings import AgentMemory, AgentPolicy, economy_inputs
from src.workbench.agent_registry import (
    AgentNotFoundError,
    WorkbenchAgentRegistry,
    is_canonical_agent_id,
    require_agent,
)


class _Kernel:
    def __init__(self):
        self.calls = []

    def store(self, *a, **k):
        self.calls.append(("store", a, k))
        return "stored"

    def recall(self, *a, **k):
        self.calls.append(("recall", a, k))
        return "found"

    def stats(self, **k):
        self.calls.append(("stats", k))
        return {"total": 1}


class _Engine:
    def __init__(self, allowed=True):
        self.calls = []
        self.allowed = allowed

    def evaluate_simple(self, **k):
        self.calls.append(k)
        outer = self

        class D:
            is_allowed = outer.allowed

        return D()


@pytest.fixture()
def kernel(monkeypatch):
    k = _Kernel()
    monkeypatch.setattr("src.kernels.memory.get_memory_kernel", lambda: k)
    return k


@pytest.fixture()
def engine(monkeypatch):
    e = _Engine()
    monkeypatch.setattr("src.kernels.policy.get_policy_engine", lambda: e)
    return e


def test_memory_principal_and_space_judged(kernel):
    with pytest.raises(ValueError):
        AgentMemory(principal=["alice"])
    with pytest.raises(ValueError):
        AgentMemory(principal="role:admin")
    with pytest.raises(ValueError):
        AgentMemory(principal="alice", space_id=["s1"])
    with pytest.raises(ValueError):
        AgentMemory(principal="alice", default_tier=["x"])
    mem = AgentMemory(principal=" alice ", space_id=" s1 ")
    assert mem.principal == "alice"
    assert mem.space_id == "s1"
    # mutated garbage never rides into the kernel
    mem.principal = ["alice"]
    with pytest.raises(ValueError):
        mem.store("k", "v")
    assert mem.recall("k") is None
    assert kernel.calls == []


def test_memory_tags_key_tier_scope_judged(kernel):
    mem = AgentMemory(principal="alice")
    mem.store("k", "v", tags="mytag")
    _, _, kw = kernel.calls[-1]
    assert kw["tags"] == {"agent:alice", "mytag"}  # bare string is ONE tag
    mem.store("k", "v", tags=[["x"], "ok", 7, ""])
    assert kernel.calls[-1][2]["tags"] == {"agent:alice", "ok"}
    with pytest.raises(ValueError):
        mem.store(["k"], "v")
    with pytest.raises(ValueError):
        mem.store("k", "v", tier=["x"])
    with pytest.raises(ValueError):
        mem.store("k", "v", ttl=float("nan"))
    assert mem.recall(["k"]) is None
    assert mem.recall("k", space_id=["s"]) is None
    mem.space_id = ["s"]
    assert mem.stats() == {}


def test_policy_capabilities_and_authorize_judged(engine):
    with pytest.raises(ValueError):
        AgentPolicy(principal=["bob"])
    pol = AgentPolicy(principal="bob", capabilities="kernel.write")
    assert pol.capabilities == ["kernel.write"]  # never character-split
    pol2 = AgentPolicy(principal="bob", capabilities=[["x"], "read", "read", 7])
    assert pol2.capabilities == ["read"]
    pol.authorize("read", risk_level="high")
    call = engine.calls[-1]
    assert call["action"]["risk_level"] == "HIGH"
    assert call["actor"]["capabilities"] == ["kernel.write"]
    for bad in (
        lambda: pol.authorize(["read"]),
        lambda: pol.authorize("read", risk_level=["HIGH"]),
        lambda: pol.authorize("read", estimated_cost=float("nan")),
        lambda: pol.authorize("read", required_scope=["L7"]),
        lambda: pol.authorize("read", required_capability=["x"]),
        lambda: pol.authorize("read", resource="junk"),
    ):
        with pytest.raises(ValueError):
            bad()
    pol.scope = ["L9"]
    with pytest.raises(ValueError):
        pol.authorize("read")


def test_policy_is_allowed_only_true_bool(engine):
    engine.allowed = "false"
    pol = AgentPolicy(principal="bob", capabilities=["read"])
    assert pol.is_allowed("read") is False
    engine.allowed = True
    assert pol.is_allowed("read") is True


def test_economy_inputs_garbage_omitted_not_fabricated(monkeypatch):
    class Meta:
        estimated_cost_per_1k = 2.0

    class Reg:
        def get_model(self, model):
            return Meta()

    monkeypatch.setattr("src.models.registry.get_model_registry", lambda: Reg())
    ok = economy_inputs("alice", "m1", 1000, 0)
    assert ok["estimated_cost"] == pytest.approx(2.0)
    for tin, tout in [(float("nan"), 0), (float("inf"), 0), ("5", 0),
                      (True, 0), (-1, 0), (0, ["x"])]:
        out = economy_inputs("alice", "m1", tin, tout)
        assert "estimated_cost" not in out
    out = economy_inputs(["alice"], "m1", 1000, 0)
    assert "resource" not in out  # garbage principal gets no system quota
    out = economy_inputs("alice", ["m1"], 1000, 0)
    assert "estimated_cost" not in out


def test_registry_shapes_fail_closed(tmp_path):
    class Evil:
        def __str__(self):
            return "jarvis"

    assert is_canonical_agent_id("jarvis") is True
    assert is_canonical_agent_id(" bot-0123456789ab ") is True
    assert is_canonical_agent_id(Evil()) is False
    assert is_canonical_agent_id(["jarvis"]) is False
    reg = WorkbenchAgentRegistry(db_path=str(tmp_path / "none.db"))
    assert reg.exists("jarvis") is True
    assert reg.exists(Evil()) is False
    assert reg.exists(["jarvis"]) is False
    assert WorkbenchAgentRegistry(db_path=["x"]).exists("jarvis") is True
    assert isinstance(WorkbenchAgentRegistry(db_path=["x"]).db_path, str)
    with pytest.raises(AgentNotFoundError):
        require_agent("ghost", checker=lambda v: "false")
    with pytest.raises(AgentNotFoundError):
        require_agent(Evil(), checker=lambda v: True)
    assert require_agent(" jarvis ", checker=lambda v: True) == "jarvis"
    assert AgentNotFoundError(["a"]).agent_id == ""
