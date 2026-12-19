"""后端融合第六批 B：agent_factory / MessageBus 删旧负测。

- src.ai.agent_factory 整模块退役：承重绑定迁 src.ai.agent_bindings，
  AgentFactory/角色目录/AgentSpec/AgentRuntimeService 删除（生产引用 0）；
- collaboration 第二总线 MessageBus/AgentMessage/MessageKind/Collaborator
  删除，事件唯一权威 kernels/event EventBus；MultiAgentTeam 邮箱内化，
  delegate_async 登记唯一面与跨 Space fail-closed 不回退；
- facade agent/realtime 改指唯一权威（identity，非副本）。
"""

from __future__ import annotations

import importlib
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _EchoProvider:
    def __init__(self):
        self.prompts = []

    def generate_with_retry(self, prompt, **kwargs):
        self.prompts.append(prompt)
        return f"OUT({prompt})"


def test_agent_factory_module_retired_bindings_moved():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("src.ai.agent_factory")
    bindings = importlib.import_module("src.ai.agent_bindings")
    for name in ("AgentMemory", "AgentPolicy", "economy_inputs",
                 "DEFAULT_MAX_OUTPUT_TOKENS", "MAX_OUTPUT_TOKENS_CEILING"):
        assert hasattr(bindings, name), name
    for name in ("AgentFactory", "AgentRole", "ROLE_PROFILES",
                 "AgentSpec", "AgentRuntimeService"):
        assert not hasattr(bindings, name), name


def test_collaboration_second_bus_retired():
    collab = importlib.import_module("src.ai.collaboration")
    for name in ("MessageBus", "AgentMessage", "MessageKind", "Collaborator"):
        assert not hasattr(collab, name), name
    team = collab.MultiAgentTeam(name="six6", provider=_EchoProvider())
    assert not hasattr(team, "bus")


def test_collaboration_delegate_still_executes_and_registers():
    from src.ai.collaboration import MultiAgentTeam, Role
    from src.ai.delegation_registry import REGISTRY

    provider = _EchoProvider()
    team = MultiAgentTeam(name="six6", provider=provider)
    manager = team.hire(Role.MANAGER)
    team.hire(Role.RESEARCHER)
    result = team.delegate_async(manager, Role.RESEARCHER, "查资料")
    assert result["status"] == "accepted"
    assert result.get("delegation_id")
    import time

    for _ in range(100):
        recent = {r.delegation_id: r for r in REGISTRY.list_recent()}
        if result["delegation_id"] in recent:
            break
        time.sleep(0.05)
    assert recent[result["delegation_id"]].status == "completed"
    assert provider.prompts


def test_collaboration_cross_space_still_rejected_not_executed():
    from src.ai.collaboration import MultiAgentTeam, Role

    provider = _EchoProvider()
    team = MultiAgentTeam(name="six6", provider=provider)
    manager = team.hire(Role.MANAGER)
    team.hire(Role.RESEARCHER)
    result = team.delegate_async(
        manager, Role.RESEARCHER, "查资料",
        space_id="space-a", child_space_id="space-b",
    )
    assert result["status"] == "failed"
    assert "跨 Space" in result["error"]
    assert provider.prompts == []


def test_facades_point_at_sole_authorities():
    lhx = os.path.join(ROOT, "Jarvis-O")
    if lhx not in sys.path:
        sys.path.insert(0, lhx)
    os.environ.setdefault("JRX_POSTGRES_DSN", "postgresql://test:test@localhost:5432/test")
    os.environ.setdefault("JRX_REDIS_DSN", "redis://localhost:6379")
    os.environ.setdefault("JRX_SECRET_KEY", "test-secret-key")
    agent_pkg = importlib.import_module("packages.agent")
    bindings = importlib.import_module("src.ai.agent_bindings")
    assert agent_pkg.AgentMemory is bindings.AgentMemory
    assert not hasattr(agent_pkg, "AgentFactory")
    realtime_pkg = importlib.import_module("packages.realtime")
    event_kernel = importlib.import_module("src.kernels.event")
    assert realtime_pkg.EventBus is event_kernel.EventBus
    assert not hasattr(realtime_pkg, "MessageBus")
    runtime_pkg = importlib.import_module("packages.runtime")
    assert not hasattr(runtime_pkg, "AgentRuntimeService")


def test_examples_do_not_import_retired_surfaces():
    examples = os.path.join(ROOT, "examples")
    if not os.path.isdir(examples):
        pytest.skip("examples not in sparse checkout")
    offenders = []
    for dirpath, _dirs, files in os.walk(examples):
        for fname in files:
            if not fname.endswith(".py"):
                continue
            path = os.path.join(dirpath, fname)
            with open(path, encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
            if "agent_factory" in text or "AgentFactory" in text \
                    or "MessageBus" in text or "factory.create_agent" in text:
                offenders.append(os.path.relpath(path, ROOT))
    assert offenders == []
