"""急停七项要求逐项测试（Hughes 2026-12-11 定版）。

正式定义：急停时停止自主执行和工具调用，Owner 纯文本聊天可以继续。
① 阻止新自主任务和工具调用
② 对可取消的在途操作发送取消请求并确认
③ 不可取消的任务显示「停止请求中」，不得提前显示已停止
④ 急停期间不自动恢复排队任务
⑤ 解除急停必须由 Owner 明确操作
⑥ 急停、取消、实际停止和恢复均写入审计
⑦ 尚未接入急停总入口的执行面不得宣称已经受到保护
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.ai import governance_control as gov
from src.ai.governance_control import (
    EXECUTION_SURFACE_COVERAGE,
    GovernanceControl,
    GovernanceError,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def ctl(tmp_path):
    audits = []
    control = GovernanceControl(
        tmp_path / "gov.json",
        audit_fn=lambda action, *, details, outcome="success": audits.append(
            {"action": action, "details": details, "outcome": outcome}
        ),
    )
    control._test_audits = audits  # type: ignore[attr-defined]
    return control


def _actions(ctl):
    return [a["action"] for a in ctl._test_audits]


# ① 阻止新自主任务和工具调用（已接线面）+ Owner 纯文本不拦
def test_req1_new_tool_and_autonomous_work_blocked(ctl, monkeypatch):
    monkeypatch.setattr(gov, "_default", ctl)
    from src.ai.jarvis import JarvisAssistant

    class _Tool:
        name = "echo_tool"
        tool_id = "echo_tool"

    class _Registry:
        calls = 0

        def execute(self, tool_id, args, principal_id=None, correlation_id=None, sensitive_input_keys=None):
            self.calls += 1
            return type("R", (), {"success": True, "output": {"echo": args}, "error": ""})()

    obj = JarvisAssistant.__new__(JarvisAssistant)
    obj._tool_list = [_Tool()]
    obj.allowed_tools = None
    obj.tools = _Registry()
    obj.audit_principal = "owner"
    obj.last_turn_correlation_id = ""

    ctl.trigger_estop(actor="owner", owner=True, reason="req1")
    blocked = obj._execute_tool("echo_tool", {"x": 1})
    assert blocked["status"] == "blocked" and obj.tools.calls == 0
    # 自主面：泵 gate 延后、a2a 派活不领取
    from src.ai.pump_binding import build_governance_gate
    from src.gateway.a2a import DispatchQueue

    gate = build_governance_gate(lambda item: {"allow": True}, control=ctl)
    assert gate({"bot_id": "b", "id": "t"})["allow"] is False
    queue = DispatchQueue()
    queue.submit({"id": "job-1", "title": "queued"})
    assert queue.start_next() is None and queue.start_by_id("job-1") is None
    # Owner 纯文本聊天：chat_generation 为语义定版不拦（非缺口）
    notes = {s: n for s, _st, n in EXECUTION_SURFACE_COVERAGE}
    assert "纯文本聊天可继续" in notes["chat_generation"]


# ② 可取消在途：发取消请求并确认；未确认的留在 pending
def test_req2_cancellable_inflight_cancel_requested_and_confirmed(ctl):
    cancel_calls = []
    ctl.register_inflight("op-ok", surface="tool_dispatch", cancellable=True,
                          cancel_fn=lambda: cancel_calls.append("op-ok") or True)
    ctl.register_inflight("op-async", surface="resident_pump", cancellable=True,
                          cancel_fn=lambda: cancel_calls.append("op-async") or False)
    status = ctl.trigger_estop(actor="owner", owner=True)
    assert cancel_calls == ["op-async", "op-ok"] or set(cancel_calls) == {"op-ok", "op-async"}
    # 已确认的移出 pending，未确认的显示停止请求中
    assert [o["op_id"] for o in status["pending_inflight"]] == ["op-async"]
    assert status["stop_state"] == "stop_requested"
    cancel_audit = [a for a in ctl._test_audits
                    if a["action"] == "governance.estop_cancel_requested"][0]
    assert cancel_audit["details"]["confirmed_count"] == 1
    assert cancel_audit["details"]["pending_count"] == 1
    # 异步取消随后确认 -> 实际停止
    assert ctl.complete_inflight("op-async", outcome="cancel_confirmed") is True
    assert ctl.status()["stop_state"] == "stopped"
    assert "governance.estop_actually_stopped" in _actions(ctl)


def test_req2_cancel_fn_exception_is_unconfirmed_not_stopped(ctl):
    def boom():
        raise RuntimeError("cancel channel down")

    ctl.register_inflight("op-x", surface="routines", cancellable=True, cancel_fn=boom)
    status = ctl.trigger_estop(actor="owner", owner=True)
    assert status["stop_state"] == "stop_requested"
    assert status["pending_inflight"][0]["op_id"] == "op-x"


# ③ 不可取消：停止请求中 ≠ 已停止，直到实际结束
def test_req3_non_cancellable_shows_stop_requested_until_finished(ctl):
    ctl.register_inflight("op-sync", surface="tool_dispatch", cancellable=False)
    status = ctl.trigger_estop(actor="owner", owner=True)
    assert status["stop_state"] == "stop_requested"
    assert "停止请求中" in status["message"]
    assert "已接线执行面停止" not in status["message"]
    assert status["pending_inflight_count"] == 1
    # 另一实例（同路径）读到的也是停止请求中，不提前宣称已停止
    reopened = GovernanceControl(ctl.path, audit_fn=lambda *a, **k: None)
    assert reopened.status()["stop_state"] == "stop_requested"
    ctl.complete_inflight("op-sync")
    status = ctl.status()
    assert status["stop_state"] == "stopped"
    assert "已接线执行面停止" in status["message"]


def test_req3_no_inflight_is_stopped_immediately(ctl):
    status = ctl.trigger_estop(actor="owner", owner=True)
    assert status["stop_state"] == "stopped"
    assert status["pending_inflight"] == []


# ④ 排队不自动恢复：急停期间不领取；重启后仍拦；只有 Owner 解除后才放行
def test_req4_queued_work_not_auto_resumed(ctl, monkeypatch, tmp_path):
    monkeypatch.setattr(gov, "_default", ctl)
    from src.gateway.a2a import DispatchQueue
    from src.tasks.routines import RoutineRunner, RoutineStore

    queue = DispatchQueue()
    queue.submit({"id": "job-q", "title": "queued before estop"})
    ctl.trigger_estop(actor="owner", owner=True)
    assert queue.start_next() is None
    # 例程到点只记 skipped，不执行、不补跑
    store = RoutineStore(str(tmp_path / "routines.db"))
    record = RoutineRunner(store=store).run_once(
        {"routine_id": "r-q", "trigger_type": "schedule", "enabled": True},
        trigger="schedule")
    assert record["status"] == "skipped"
    # 重启（新实例同路径）急停仍在位，排队仍不领取
    reopened = GovernanceControl(ctl.path, audit_fn=lambda *a, **k: None)
    monkeypatch.setattr(gov, "_default", reopened)
    assert reopened.status()["estop_active"] is True
    assert queue.start_next() is None
    # Owner 明确解除后才可领取（不是自动恢复）
    reopened.clear_estop(actor="owner", owner=True)
    item = queue.start_next()
    assert item is not None and item["id"] == "job-q"


# ⑤ 解除必须 Owner 明确操作
def test_req5_clear_requires_explicit_owner(ctl):
    ctl.trigger_estop(actor="owner", owner=True)
    with pytest.raises(GovernanceError):
        ctl.clear_estop(actor="bot-a", owner=False)
    assert ctl.status()["estop_active"] is True
    assert "governance.estop_clear_denied" in _actions(ctl)
    ctl.clear_estop(actor="owner", owner=True)
    assert ctl.status()["stop_state"] == "running"


# ⑥ 审计四事件：急停 / 取消 / 实际停止 / 恢复，顺序如实
def test_req6_audit_four_events_in_order(ctl):
    ctl.register_inflight("op-1", surface="tool_dispatch", cancellable=False)
    ctl.trigger_estop(actor="owner", owner=True, reason="req6")
    ctl.complete_inflight("op-1")
    ctl.clear_estop(actor="owner", owner=True)
    four = [a for a in _actions(ctl) if a in {
        "governance.emergency_stop",
        "governance.estop_cancel_requested",
        "governance.estop_actually_stopped",
        "governance.emergency_stop_cleared",
    }]
    assert four == [
        "governance.emergency_stop",
        "governance.estop_cancel_requested",
        "governance.estop_actually_stopped",
        "governance.emergency_stop_cleared",
    ]


# ⑦ 未接入面不宣称受保护：状态面/控制台/文档文案如实
def test_req7_unwired_surfaces_not_claimed_protected(ctl):
    status = ctl.trigger_estop(actor="owner", owner=True)
    assert set(status["coverage"]["wired"]) == {
        "tool_dispatch", "routines", "resident_pump", "a2a"}
    assert "workflow_engine" in status["coverage"]["exception"]
    assert "不宣称受急停保护" in status["coverage"]["note"]
    assert "不受此闸保护" in status["message"]
    assert "全部" not in status["message"]
    # ci-cj: 旧 GovernancePage 已随 console 整删；ui2 唯一界面
    # 治理面在 settings-island（作者源）+ index 宿主。等价断言：
    # 不宣称全停、急停双确认、后端确认后才报已紧急停止。
    page = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    for surface in (page, host):
        assert "全部助手与任务都停着" not in surface
        assert "全部停下" not in surface
    assert "全局暂停/恢复；紧急停止双确认，解除需确认" in page
    assert "紧急停止" in page and "解除急停" in page
    assert "已紧急停止（后端已确认），解除前自动执行不会恢复。" in host
    gateway = (ROOT / "src/gateway/governance_control.py").read_text(encoding="utf-8")
    assert "一个入口停全部" not in gateway


# ③ 接线实证：工具执行途中触发急停，状态面为停止请求中；返回后转已停止
def test_req3_tool_inflight_wiring_shows_stop_requested(ctl, monkeypatch):
    monkeypatch.setattr(gov, "_default", ctl)
    from src.ai.jarvis import JarvisAssistant

    seen = {}

    class _Tool:
        name = "slow_tool"
        tool_id = "slow_tool"

    class _Registry:
        def execute(self, tool_id, args, principal_id=None, correlation_id=None, sensitive_input_keys=None):
            ctl.trigger_estop(actor="owner", owner=True, reason="mid-tool")
            seen["during"] = ctl.status()
            return type("R", (), {"success": True, "output": {"done": True}, "error": ""})()

    obj = JarvisAssistant.__new__(JarvisAssistant)
    obj._tool_list = [_Tool()]
    obj.allowed_tools = None
    obj.tools = _Registry()
    obj.audit_principal = "owner"
    obj.last_turn_correlation_id = ""

    assert obj._execute_tool("slow_tool", {}) == {"done": True}
    assert seen["during"]["stop_state"] == "stop_requested"
    assert seen["during"]["pending_inflight"][0]["surface"] == "tool_dispatch"
    assert ctl.status()["stop_state"] == "stopped"
    # 急停在位：下一次工具调用被拦
    assert obj._execute_tool("slow_tool", {})["status"] == "blocked"
