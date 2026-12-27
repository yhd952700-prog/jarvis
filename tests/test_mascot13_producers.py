"""吉祥物 13 状态真实生产者 + ui2 前端接线（feature/mascot13-producers）。

生产者（真实发出点，非注入冒充）：
- 工具 needs_clarification -> 轮末 waiting_for_input（prompt=问题），
  用户回复 msg.sent 解除锁定；
- Employee 依赖未满足分派/run_workflow -> blocked（原因+等待对象，
  去重），依赖满足分派 -> 同 task_id resolved；
- a2b 缺材料补齐 -> unblocked 同 task_id；没在等不发事件；
- 前端：左栏/手机名单、空间舞台、右侧控制台、组织图徽标+动画类，
  waiting/blocked 原因（含聚合 blocked_tasks）显示，桌面手机同源。
"""

from __future__ import annotations

import pathlib

import pytest

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    apply_push_event,
    emit_runtime_event,
    get_avatar_engine,
    reset_avatar_engine,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def _employee(name="emp-blocked"):
    from src.ai.employee import Employee

    return Employee(name=name, provider=object(), agent_count=1,
                    enable_observability=False)


# ── Employee 依赖受阻 / 解除 ──────────────────────────────────────────

def test_employee_dependency_blocked_then_resolved():
    from src.ai.employee import EmployeeTaskStatus

    emp = _employee()
    first = emp.add_task("先查数据")
    second = emp.add_task("再写报告", depends_on=[first])
    # 只分派 second：依赖未满足 -> 真实 blocked，原因+等待对象齐全。
    assert emp.distribute_tasks([second]) == {}
    snap = get_avatar_engine().snapshot(emp.name)
    assert snap.state is AvatarState.BLOCKED
    assert snap.locked
    assert [t["task_id"] for t in snap.blocked_tasks] == [second]
    assert "再写报告" in snap.blocked_tasks[0]["reason"]
    assert "先查数据" in snap.blocked_tasks[0]["waiting_on"]
    # 重复分派不重复刷事件（seq 不涨）。
    seq = snap.last_seq
    emp.distribute_tasks([second])
    assert get_avatar_engine().snapshot(emp.name).last_seq == seq
    # 前置完成后再分派：同 task_id resolved 解除，任务真分派出去。
    emp.tasks[first].status = EmployeeTaskStatus.COMPLETED
    distributed = emp.distribute_tasks([second])
    assert list(distributed.values()) == [second]
    snap = get_avatar_engine().snapshot(emp.name)
    assert snap.state is not AvatarState.BLOCKED
    assert snap.blocked_tasks == ()


def test_employee_run_workflow_circular_dependency_blocked():
    emp = _employee("emp-circular")
    # 手工造循环依赖（add_task 顺序建不出自引用，改 depends_on 模拟
    # 真实数据里的环）：run_workflow 无 ready 任务 -> 逐个报受阻。
    a = emp.add_task("任务甲")
    b = emp.add_task("任务乙", depends_on=[a])
    emp.tasks[a].depends_on = [b]
    # run_workflow 会再 add 一批；这里直接走其无-ready 分支等价路径：
    # 用 distribute 验证环上两任务都报 blocked 且等待对象互指。
    assert emp.distribute_tasks([a, b]) == {}
    snap = get_avatar_engine().snapshot(emp.name)
    assert snap.state is AvatarState.BLOCKED
    assert {t["task_id"] for t in snap.blocked_tasks} == {a, b}


def test_employee_missing_dependency_named():
    emp = _employee("emp-missing-dep")
    task = emp.add_task("孤儿任务", depends_on=["task_404"])
    emp.distribute_tasks([task])
    snap = get_avatar_engine().snapshot(emp.name)
    assert snap.state is AvatarState.BLOCKED
    assert "task_404" in snap.blocked_tasks[0]["waiting_on"]


# ── Jarvis 澄清等待输入 ───────────────────────────────────────────────

def test_clarification_question_detection():
    from src.ai.jarvis import _clarification_question

    assert _clarification_question(
        {"status": "needs_clarification", "question": "哪一天？"}) == "哪一天？"
    assert _clarification_question(
        '{"status":"needs_clarification","question":"几点？"}') == "几点？"
    assert _clarification_question({"status": "ok", "message": "已设置"}) == ""
    assert _clarification_question("纯文本") == ""
    assert _clarification_question(None) == ""


def test_turn_end_waiting_for_input_then_user_reply_unlocks():
    from src.ai.jarvis import JarvisAssistant

    bot = object.__new__(JarvisAssistant)
    bot._pending_clarification = ""
    bot.turn = 3
    bot._avatar_agent_id = lambda: "bot-clarify"  # noqa: E731
    emitted = []
    bot._emit_avatar = lambda *a, **k: emitted.append((a, k))  # noqa: E731
    bot._note_tool_output(
        {"status": "needs_clarification", "question": "提醒设在几点？"})
    bot._finish_avatar_turn("completed")
    snap = get_avatar_engine().snapshot("bot-clarify")
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.locked
    assert snap.detail["prompt"] == "提醒设在几点？"
    assert emitted == []  # 不发 task.done 冒充完成
    # 用户在该员工聊天回复 = 真实解除（msg.sent 先发 received）。
    assert emit_runtime_event("bot-clarify", "msg.sent") is True
    snap = get_avatar_engine().snapshot("bot-clarify")
    assert snap.state is AvatarState.THINKING


def test_turn_end_without_clarification_keeps_done():
    from src.ai.jarvis import JarvisAssistant

    bot = object.__new__(JarvisAssistant)
    bot._pending_clarification = ""
    bot.turn = 1
    bot._avatar_agent_id = lambda: "bot-done"  # noqa: E731
    emitted = []
    bot._emit_avatar = lambda *a, **k: emitted.append(a)  # noqa: E731
    bot._note_tool_output({"status": "ok"})
    bot._finish_avatar_turn("completed")
    assert emitted == [("task.done",)]


# ── a2b 缺材料补齐解除 ────────────────────────────────────────────────

def test_missing_material_supplied_unblocks(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "a2b.json"))
    monkeypatch.setenv("JARVIS_A2B_STATE", str(tmp_path / "a2b.json"))
    from src.gateway import a2b

    events = []
    monkeypatch.setattr(a2b, "_emit", lambda t, d: events.append((t, d)))
    monkeypatch.setattr("src.gateway.a2a.report_stuck",
                        lambda *a, **k: {"id": "n1"})
    a2b.report_missing_material("t7", "合同扫描件", owner="alice",
                                bot_id="bot-mat")
    kind, data = events[-1]
    assert apply_push_event(get_avatar_engine(),
                            {"type": kind, "data": data}) is True
    snap = get_avatar_engine().snapshot("bot-mat")
    assert snap.state is AvatarState.BLOCKED
    assert snap.detail["waiting_on"] == "Hughes"

    result = a2b.resolve_missing_material("t7", owner="alice")
    assert result["status"] == "material_supplied"
    assert result["bot_id"] == "bot-mat"
    kind, data = events[-1]
    assert data["event"] == "unblocked"
    assert data["task_id"] == "t7"
    assert apply_push_event(get_avatar_engine(),
                            {"type": kind, "data": data}) is True
    snap = get_avatar_engine().snapshot("bot-mat")
    assert snap.state is not AvatarState.BLOCKED
    assert snap.blocked_tasks == ()

    # 没在等材料：老实 not_waiting，不发解除事件冒充。
    before = len(events)
    assert a2b.resolve_missing_material("t7")["status"] == "not_waiting"
    assert a2b.resolve_missing_material("nope")["status"] == "not_waiting"
    assert len(events) == before


# ── 前端接线（静态核查：徽标/动画类/原因/同源） ───────────────────────

def test_ui2_frontend_13states_wiring():
    html = (ROOT / "ui2-workbench" / "index.html").read_text(
        encoding="utf-8")
    adapter = _adapter_text()  # index 内嵌段（F-02）
    # 13 状态齐全 + waiting/blocked 动画类区分（左栏 av-anim / 舞台 mascot-anim）
    for state in ("idle", "listening", "thinking", "planning", "working",
                  "tool_running", "awaiting_approval", "waiting_for_input",
                  "blocked", "completed", "error", "paused", "offline"):
        assert f"{state}:{{" in html, state
    assert ".av-anim-waiting_for_input" in html
    assert ".av-anim-blocked" in html
    assert ".mascot-anim-waiting-input" in html
    assert "mascot-anim-waiting_for_input" not in html
    assert ".mascot-anim-blocked" in html
    # 状态徽标唯一权威 cards-island StateBadge（第四批语义合并）：
    # org-stage island 直接复用组件，名单/舞台/控制台走 roster
    # island 同源快照；旧 HTML helper 与占位符挂载均已删。
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    org = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
        encoding="utf-8")
    assert "export function StateBadge" in cards
    assert "<StateBadge" in org
    assert "stateBadgeHTML" not in html
    assert ".state-badge-waiting_for_input" in html
    assert ".state-badge-blocked" in html
    # 左栏/手机名单：动画类 + 原因行（React island 结构化快照同源；
    # 原因文本经 React 文本节点渲染自动转义，不再拼 HTML 字符串）
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text(encoding="utf-8")
    assert '"face av-anim-" + employee.status' in islands
    assert 'stateDetailText(e)?" · "+stateDetailText(e)' in html
    assert "{e.preview}" in islands
    # 只渲当前端（双 DOM 清理后）：同一 _rh 按端写入 phList/roster。
    assert "renderRosterIsland" in html
    assert 'renderRosterIsland(_m?"phList":"roster")' in html
    # 聚合 blocked/waiting 任务原因不藏
    assert "e.blockedTasks" in html
    assert "有任务受阻" in html
    assert "e.waitingTasks" in html
    assert "有任务等待输入" in html
    # 桌面+手机同源 SSE：单 avatarStream + 单 liveStartAvatarSSE
    # （fe25 删 connectAvatarSSE 转换包装，宿主直消费 avatarStream）
    assert adapter.count("function avatarStream") == 1
    assert "connectAvatarSSE" not in adapter
    assert html.count("function liveStartAvatarSSE") == 1
    assert "blockedTasks" in adapter
    assert "waitingTasks" in adapter
