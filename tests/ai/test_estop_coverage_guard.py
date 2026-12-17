"""V1.0 封版必修：急停单点闸 + 覆盖清单守卫（架构建议 §3.2）。

语义定版：停自主执行 + 工具调用（副作用面），Owner 纯文本聊天可继续。
守卫：EXECUTION_SURFACE_COVERAGE 标 wired 的入口代码含急停检查调用；
标 exception 的如实登记（有记录例外，V2.0 前补）；清单与代码漂移即红。
行为：急停在位 _execute_tool 返回 blocked 且工具未被调用；解除后恢复；
全局暂停同路径。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.ai import governance_control as gov
from src.ai.governance_control import EXECUTION_SURFACE_COVERAGE, GovernanceControl

ROOT = Path(__file__).resolve().parents[2]

_WIRED_FILES = {
    "tool_dispatch": "src/ai/jarvis.py",
    "routines": "src/tasks/routines.py",
    "resident_pump": "src/ai/pump_binding.py",
    "a2a": "src/gateway/a2a.py",
}


def test_coverage_list_wired_surfaces_have_gate_calls():
    for surface, status, _note in EXECUTION_SURFACE_COVERAGE:
        if status != "wired":
            continue
        path = ROOT / _WIRED_FILES[surface]
        text = path.read_text(encoding="utf-8")
        assert "execution_blocked" in text or "check_execution" in text, (
            f"{surface} 标 wired 但 {path} 无急停检查调用（清单与代码漂移）"
        )


def test_coverage_list_exceptions_are_recorded():
    exceptions = [s for s, st, _ in EXECUTION_SURFACE_COVERAGE if st == "exception"]
    # 有记录例外不得静默消失：删例外须先接线并改标 wired
    assert set(exceptions) == {
        "workflow_engine", "local_scheduler", "agent_runtime",
        "team_service", "selfmod_apply", "desktop_automation",
        "chat_generation",
    }
    for _surface, status, note in EXECUTION_SURFACE_COVERAGE:
        assert status in ("wired", "exception")
        assert note.strip(), "每项须有接线点或例外说明"


def test_status_wording_matches_actual_coverage(tmp_path):
    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    ctl.trigger_estop(actor="owner", reason="test")
    message = ctl.status()["message"]
    assert "全部 Bot 与任务停止" not in message, "文案不得超出实际覆盖"
    assert "已接线执行面" in message


class _FakeTool:
    name = "echo_tool"
    tool_id = "echo_tool"


class _FakeRegistry:
    def __init__(self):
        self.calls = 0

    def execute(self, tool_id, args, principal_id=None, correlation_id=None, sensitive_input_keys=None):
        self.calls += 1

        class _Result:
            success = True
            output = {"echo": args}
            error = ""

        return _Result()


@pytest.fixture()
def assistant(tmp_path, monkeypatch):
    from src.ai.jarvis import JarvisAssistant

    ctl = GovernanceControl(tmp_path / "gov.json", audit_fn=lambda *a, **k: None)
    monkeypatch.setattr(gov, "_default", ctl)
    obj = JarvisAssistant.__new__(JarvisAssistant)
    obj._tool_list = [_FakeTool()]
    obj.allowed_tools = None
    obj.tools = _FakeRegistry()
    obj.audit_principal = "owner"
    obj.last_turn_correlation_id = ""
    return obj, ctl


def test_estop_blocks_tool_dispatch_and_recovers(assistant):
    obj, ctl = assistant
    ok = obj._execute_tool("echo_tool", {"x": 1})
    assert ok == {"echo": {"x": 1}}
    assert obj.tools.calls == 1

    ctl.trigger_estop(actor="owner", reason="封版测试")
    blocked = obj._execute_tool("echo_tool", {"x": 2})
    assert blocked["success"] is False
    assert blocked["status"] == "blocked"
    assert obj.tools.calls == 1, "急停后工具函数不得被调用"

    ctl.clear_estop(actor="owner", owner=True)
    ok2 = obj._execute_tool("echo_tool", {"x": 3})
    assert ok2 == {"echo": {"x": 3}}
    assert obj.tools.calls == 2


def test_global_pause_blocks_tool_dispatch(assistant):
    obj, ctl = assistant
    ctl.pause(scope="all", actor="owner", reason="暂停测试")
    blocked = obj._execute_tool("echo_tool", {"x": 1})
    assert blocked["status"] == "blocked"
    assert obj.tools.calls == 0
    ctl.resume(scope="all", actor="owner", owner=True)
    assert obj._execute_tool("echo_tool", {"x": 1}) == {"echo": {"x": 1}}
