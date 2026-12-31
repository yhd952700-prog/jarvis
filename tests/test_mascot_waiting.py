"""吉祥物 waiting 真生产者（feature/mascot-waiting）。

覆盖：USER_INPUT_REQUIRED 带 employee_id/task_id/run_id/session_id/
所等信息/seq；Hughes 同会话回复 USER_INPUT_RECEIVED 退出锁定；
等输入 vs 等依赖（blocked）通道互不解除；其他任务真在执行时不误报
waiting（waiting_tasks 仍暴露），仅排队不抑制；乱序/重复/过期丢弃；
本地提醒澄清与工具澄清两条真触发点带 id；前端等待区桌面/手机同源。
"""

from __future__ import annotations

import pathlib

import pytest

from src.avatar_state import AvatarState, AvatarStateEngine, AvatarEvent, AvatarTaskStatus
from src.avatar_state.engine import ApplyReason
from src.avatar_state_adapters import (
    emit_runtime_event,
    get_avatar_engine,
    notify_dependency_blocked,
    notify_dependency_resolved,
    notify_user_input_received,
    notify_user_input_required,
    reset_avatar_engine,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
EMP = "bot-waiting"


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def test_required_carries_ids_prompt_and_seq_then_reply_unlocks():
    assert notify_user_input_required(
        EMP, "提醒设在几点？", task_id="chat:s1:turn:2", run_id="corr-1",
        session_id="s1") is True
    snap = get_avatar_engine().snapshot(EMP)
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.locked
    assert snap.detail["employee_id"] == EMP
    assert snap.detail["task_id"] == "chat:s1:turn:2"
    assert snap.detail["run_id"] == "corr-1"
    assert snap.detail["session_id"] == "s1"
    assert snap.detail["prompt"] == "提醒设在几点？"
    assert snap.detail["seq"] == snap.last_seq > 0
    item = snap.waiting_tasks[0]
    assert item["employee_id"] == EMP
    assert item["waiting_for"] == "提醒设在几点？"
    assert item["seq"] == snap.last_seq
    # Hughes 在同会话回复：逐作用域 USER_INPUT_RECEIVED 退出锁定，
    # 聊天澄清轮任务层关闭，不留 running 僵尸。
    assert emit_runtime_event(EMP, "msg.sent", session_id="s1") is True
    snap = get_avatar_engine().snapshot(EMP)
    assert snap.state is AvatarState.THINKING
    assert snap.waiting_tasks == ()
    assert snap.task_states["chat:s1:turn:2"].status is AvatarTaskStatus.COMPLETED


def test_reply_in_other_session_does_not_unlock():
    notify_user_input_required(
        EMP, "选哪个方案？", task_id="chat:s1:turn:1", session_id="s1")
    assert emit_runtime_event(EMP, "msg.sent", session_id="s-other")
    snap = get_avatar_engine().snapshot(EMP)
    # 员工级 msg.sent 进 thinking 作用域，但等待作用域仍锁定暴露。
    assert len(snap.waiting_tasks) == 1
    assert snap.waiting_tasks[0]["prompt"] == "选哪个方案？"
    # 回到原会话回复才解除。
    assert emit_runtime_event(EMP, "msg.sent", session_id="s1")
    assert get_avatar_engine().snapshot(EMP).waiting_tasks == ()


def test_waiting_suppressed_while_other_task_executing():
    engine = get_avatar_engine()
    engine.emit(EMP, "plan.done", task_id="t-work")
    notify_user_input_required(
        EMP, "预算上限？", task_id="t-ask", run_id="r-ask")
    snap = engine.snapshot(EMP)
    # 其他任务真在执行：不误报 waiting，等待明细仍暴露。
    assert snap.state is AvatarState.WORKING
    assert snap.locked is False
    assert [t["task_id"] for t in snap.waiting_tasks] == ["t-ask"]
    assert snap.waiting_tasks[0]["prompt"] == "预算上限？"
    # 回复仍能解锁（不看聚合态），等待任务回 working 继续。
    assert emit_runtime_event(EMP, "msg.sent") is True
    snap = engine.snapshot(EMP)
    assert snap.waiting_tasks == ()
    assert snap.task_states["t-ask"].status is AvatarTaskStatus.RUNNING


def test_waiting_not_suppressed_by_own_chat_thinking():
    """本轮聊天 thinking（员工级作用域）不算其他可执行任务：
    live 实跑抓到它会把 waiting 永远抑制。"""
    engine = get_avatar_engine()
    assert emit_runtime_event(EMP, "msg.sent", session_id="s1")
    notify_user_input_required(
        EMP, "几点？", task_id="chat:s1:turn:1", session_id="s1")
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.detail["prompt"] == "几点？"


def test_waiting_not_suppressed_by_queued_only():
    engine = get_avatar_engine()
    engine.emit(EMP, "task.queued", task_id="t-next")
    notify_user_input_required(EMP, "几点？", task_id="t-ask")
    snap = engine.snapshot(EMP)
    # 仅排队不抑制：等 Hughes 输入是瓶颈，须显形。
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.locked


def test_waiting_shows_after_executing_task_finishes():
    engine = get_avatar_engine()
    engine.emit(EMP, "plan.done", task_id="t-work")
    notify_user_input_required(EMP, "几点？", task_id="t-ask")
    assert engine.snapshot(EMP).state is AvatarState.WORKING
    engine.emit(EMP, "task.done", task_id="t-work")
    snap = engine.snapshot(EMP)
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.detail["prompt"] == "几点？"


def test_waiting_and_blocked_channels_do_not_cross_unlock():
    # 等依赖（缺材料）不能被 USER_INPUT_RECEIVED 解除。
    notify_dependency_blocked(
        EMP, reason="缺报价表", waiting_on="Hughes", task_id="t-mat")
    assert notify_user_input_received(EMP, task_id="t-mat") is False
    assert get_avatar_engine().snapshot(EMP).state is AvatarState.BLOCKED
    assert notify_dependency_resolved(EMP, task_id="t-mat") is True
    get_avatar_engine().emit(EMP, "task.done", task_id="t-mat")
    # 等输入不能被 dependency.resolved 解除。
    notify_user_input_required(EMP, "几点？", task_id="t-ask")
    assert notify_dependency_resolved(EMP, task_id="t-ask") is False
    assert get_avatar_engine().snapshot(EMP).state is (
        AvatarState.WAITING_FOR_INPUT)
    assert notify_user_input_received(EMP, task_id="t-ask") is True


def test_duplicate_stale_expired_waiting_events_dropped():
    engine = AvatarStateEngine(clock=lambda: 1000.0, event_ttl_seconds=10)
    event = AvatarEvent(
        agent_id=EMP, type="USER_INPUT_REQUIRED", seq=5, task_id="t1",
        run_id="r1", session_id="s1", timestamp=1000.0,
        payload={"prompt": "?"})
    assert engine.apply(event).applied
    assert engine.apply(event).reason is ApplyReason.DUPLICATE
    stale = engine.apply(AvatarEvent(
        agent_id=EMP, type="USER_INPUT_RECEIVED", seq=3, task_id="t1",
        timestamp=1000.0))
    assert stale.reason is ApplyReason.STALE
    assert engine.state(EMP) is AvatarState.WAITING_FOR_INPUT
    expired = engine.apply(AvatarEvent(
        agent_id=EMP, type="USER_INPUT_RECEIVED", seq=9, task_id="t1",
        timestamp=989.0))
    assert expired.reason is ApplyReason.EXPIRED
    assert engine.state(EMP) is AvatarState.WAITING_FOR_INPUT
    fresh = engine.apply(AvatarEvent(
        agent_id=EMP, type="USER_INPUT_RECEIVED", seq=9, task_id="t1",
        timestamp=1000.0))
    assert fresh.applied
    assert engine.state(EMP) is AvatarState.WORKING


def test_unattributed_waiting_never_guesses_employee():
    assert notify_user_input_required("", "几点？", task_id="t1") is False
    assert notify_user_input_required(None, "几点？") is False
    assert get_avatar_engine().snapshot_all() == {}


def _bare_bot(agent_id):
    from src.ai.jarvis import JarvisAssistant

    bot = object.__new__(JarvisAssistant)
    bot._pending_clarification = ""
    bot._pending_clarification_meta = {}
    bot.turn = 2
    bot.principal = "jarvis-owner-workbench-" + agent_id
    bot.last_turn_correlation_id = "corr-42"
    bot._avatar_agent_id = lambda: agent_id  # noqa: E731
    bot._emit_avatar = lambda *a, **k: None  # noqa: E731
    return bot


def test_tool_clarification_producer_carries_ids():
    bot = _bare_bot("bot-tool-ask")
    bot._note_tool_output(
        {"status": "needs_clarification", "question": "哪一天？"})
    bot._finish_avatar_turn("completed")
    snap = get_avatar_engine().snapshot("bot-tool-ask")
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.detail["task_id"] == (
        "chat:jarvis-owner-workbench-bot-tool-ask:turn:2")
    assert snap.detail["run_id"] == "corr-42"
    assert snap.detail["session_id"] == (
        "jarvis-owner-workbench-bot-tool-ask")
    assert snap.detail["prompt"] == "哪一天？"


def test_local_reminder_clarification_producer(monkeypatch):
    """本地无模型提醒反问是真触发点：等补时间 -> waiting。"""
    from src.ai.providers import MockProvider
    from src.tasks import reminders as reminders_mod
    from src.tasks.reminder_time import NeedsClarification

    bot = _bare_bot("bot-reminder-ask")
    bot.provider = MockProvider(name="mock", model="mock-model")
    bot.audit_principal = "owner"

    class _Svc:
        def create(self, user_id, text, tz=None):
            raise NeedsClarification("你想什么时候提醒你？请补具体时间。")

    monkeypatch.setattr(reminders_mod, "get_reminder_service", lambda: _Svc())
    monkeypatch.setattr(
        reminders_mod, "read_account_timezone", lambda user_id: "UTC")
    reply = bot._local_no_model_reply("提醒我开会")
    assert "什么时候" in reply
    bot._finish_avatar_turn("completed")
    snap = get_avatar_engine().snapshot("bot-reminder-ask")
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert "什么时候" in snap.detail["prompt"]
    assert snap.detail["run_id"] == "corr-42"
    # Hughes 回复补时间（同会话）退出锁定。
    assert emit_runtime_event(
        "bot-reminder-ask", "msg.sent",
        session_id="jarvis-owner-workbench-bot-reminder-ask") is True
    assert get_avatar_engine().snapshot(
        "bot-reminder-ask").waiting_tasks == ()


def test_frontend_waiting_section_same_source_desktop_mobile():
    index = (ROOT / "ui2-workbench" / "index.html").read_text(
        encoding="utf-8")
    adapter = _adapter_text()  # index 内嵌段（F-02）
    # ci-i: waiting section in computer-island (desktop+mobile
    # same component), before the blocked section.
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx") \
        .read_text(encoding="utf-8")
    assert "snap.waiting.map" in comp
    assert comp.index("snap.waiting.map") < comp.index("snap.blocked.map")
    assert "等待输入" in comp
    assert "在该员工聊天里回复/补信息后自动退出等待" in comp
    # 数据经既有 avatar_state SSE/快照 waiting_tasks，不另造通道。
    assert "waitingTasks: Array.isArray(x.waiting_tasks)" in adapter
    assert "e.waitingTasks=d.waiting_tasks" in index  # ci-i lsApplyState path
