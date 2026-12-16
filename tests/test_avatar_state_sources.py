"""E 线四类真实事件源集成测试：真实发出点 -> 11 状态引擎。

不用 Mock 代替发出点：工具走 JarvisAssistant._execute_tool 真分发 +
ToolRegistry 真执行；聆听走 VoiceSession 真状态机；暂停/离线走
Agent 真生命周期迁移。断言只更新对应员工、多员工互不影响。
"""

from __future__ import annotations

import pytest

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    get_avatar_engine,
    reset_avatar_engine,
)


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def _state(agent_id):
    return get_avatar_engine().snapshot(agent_id).state


def _assistant_with_real_tool(agent_id, fn):
    from src.ai import governance_control as gov
    from src.ai.jarvis import JarvisAssistant
    from src.ai.tool_registry import Tool, ToolRegistry

    registry = ToolRegistry()
    tool = Tool(
        tool_id="echo_tool", name="echo_tool", version="1",
        description="echo", capability="echo",
        schema={"type": "object", "properties": {"x": {"type": "integer"}}},
        fn=fn,
    )
    registry.register(tool)
    assert registry.validate("echo_tool")
    assert registry.approve("echo_tool")
    assert registry.activate("echo_tool")

    obj = JarvisAssistant.__new__(JarvisAssistant)
    obj._tool_list = [tool]
    obj.allowed_tools = None
    obj.tools = registry
    obj.audit_principal = "owner"
    obj.last_turn_correlation_id = ""
    obj.agent_id = agent_id
    return obj, gov


def test_tool_running_real_dispatch(tmp_path, monkeypatch):
    from src.ai.governance_control import GovernanceControl

    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    seen = {}

    def echo(x=0):
        seen["during"] = _state("bot-a")
        seen["other"] = _state("bot-b")
        return {"echo": x}

    obj, gov = _assistant_with_real_tool("bot-a", echo)
    monkeypatch.setattr(gov, "_default", ctl)
    out = obj._execute_tool("echo_tool", {"x": 1})
    assert out == {"echo": 1}
    assert seen["during"] is AvatarState.TOOL_RUNNING
    assert seen["other"] is AvatarState.IDLE
    # tool.end 员工级作用域且无活跃任务 -> 回待命（引擎定版语义）
    assert _state("bot-a") is AvatarState.IDLE


def test_tool_error_real_dispatch(tmp_path, monkeypatch):
    from src.ai.governance_control import GovernanceControl

    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)

    def boom(x=0):
        raise RuntimeError("boom")

    obj, gov = _assistant_with_real_tool("bot-a", boom)
    monkeypatch.setattr(gov, "_default", ctl)
    out = obj._execute_tool("echo_tool", {"x": 1})
    assert out["success"] is False
    assert _state("bot-a") is AvatarState.ERROR


def test_listening_real_voice_session():
    from src.voice.session import VoiceSession

    session = VoiceSession(agent_id="bot-voice")
    states = []
    orig = session._set_state

    def spy(state, turn=None):
        orig(state, turn)
        states.append(_state("bot-voice"))

    session._set_state = spy
    session.run_stream([])
    assert AvatarState.LISTENING in states
    assert _state("bot-voice") is AvatarState.IDLE
    assert _state("bot-other") is AvatarState.IDLE


def _agent(agent_id="emp-a-a0", bot_key="emp-a"):
    from src.ai.employee import Agent

    return Agent(
        id=agent_id, agent_type="general", name=agent_id,
        provider=None, metadata={"bot_key": bot_key},
    )


def test_paused_resumed_real_lifecycle():
    agent = _agent()
    assert agent.pause() is True
    assert _state("emp-a") is AvatarState.PAUSED
    assert _state("emp-b") is AvatarState.IDLE
    # 重复暂停不迁移、不重发
    assert agent.pause() is False
    assert agent.resume() is True
    assert _state("emp-a") is AvatarState.IDLE


def test_offline_restored_real_lifecycle():
    agent = _agent()
    agent.checkpoint()
    assert agent.stop() is True
    assert _state("emp-a") is AvatarState.OFFLINE
    assert agent.recover() is True
    assert _state("emp-a") is AvatarState.IDLE


def test_multi_employee_concurrent_isolation():
    a, b = _agent("emp-a-a0", "emp-a"), _agent("emp-b-a0", "emp-b")
    a.pause()
    b.stop()
    assert _state("emp-a") is AvatarState.PAUSED
    assert _state("emp-b") is AvatarState.OFFLINE
    a.resume()
    assert _state("emp-a") is AvatarState.IDLE
    assert _state("emp-b") is AvatarState.OFFLINE


def test_governance_and_ops_pause_resume(tmp_path):
    from src.ai.governance_control import GovernanceControl
    from src.ai.ops_console import OpsStateStore, control_bot

    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    ctl.pause(scope="bot", target="bot-gov", actor="owner")
    assert _state("bot-gov") is AvatarState.PAUSED
    ctl.resume(scope="bot", target="bot-gov", actor="owner", owner=True)
    assert _state("bot-gov") is AvatarState.IDLE

    store = OpsStateStore(tmp_path / "ops.json")
    control_bot("bot-ops", "pause", store=store, pumps={})
    assert _state("bot-ops") is AvatarState.PAUSED
    control_bot("bot-ops", "resume", store=store, pumps={})
    assert _state("bot-ops") is AvatarState.IDLE


def test_wake_listener_real_entry():
    from src.voice import wake

    assert wake.start_listener(audio_source=iter([])) is True
    try:
        assert _state("jarvis") is AvatarState.LISTENING
    finally:
        assert wake.stop_listener() is True
    assert _state("jarvis") is AvatarState.IDLE
