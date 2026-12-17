"""waiting-persist-recover: 纯文本提问窄检测 + 重启恢复组合回归。

覆盖：末句明确索取问句进 waiting（带 task/run/session）、结构化
澄清优先、反问/引用/代码/泛泛收尾/无问号不猜；重启后 waiting
锁定不丢、回复逐作用域解除（异会话不解、只解本会话作用域）、
waiting 与 blocked 重启后仍互不解锁。
"""

from __future__ import annotations

import pytest

from src import avatar_state_adapters as adapters
from src.ai.jarvis import JarvisAssistant, _plain_text_question
from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    emit_runtime_event,
    get_avatar_engine,
    notify_dependency_blocked,
    notify_dependency_resolved,
    notify_user_input_received,
    notify_user_input_required,
    reset_avatar_engine,
)

EMP = "bot-wait-recover"


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


# ── 纯文本提问窄检测 ──────────────────────────────────────────────

@pytest.mark.parametrize(("reply", "expected"), [
    ("材料齐了。请问会议定在几点？", "请问会议定在几点？"),
    ("两个方案都在上面，你想选哪个？", "两个方案都在上面，你想选哪个？"),
    ("需要先确认预算上限是多少？", "需要先确认预算上限是多少？"),
    ("Ready. Please confirm the deadline?", "Please confirm the deadline?"),
    ("**请告诉我收件地址？**", "**请告诉我收件地址？"),
])
def test_plain_text_question_hits(reply, expected):
    assert _plain_text_question(reply) == expected


@pytest.mark.parametrize("reply", [
    "已经处理完了。",                      # 普通完成
    "请提供会议日期。",                    # 无问号祈使：边界不检测
    "你想选哪个？方案细节如下。",          # 非末句提问
    "这难道不是最好的结果吗？",            # 反问
    "还有其他问题吗？",                    # 泛泛收尾
    "> 他问：你想选哪个？",                # 引用块
    "示例：\n```\nprint('几点？')\n```",   # 代码块
    "为什么会这样？",                      # 讲解式疑问无索取标记
    "方案 A 还是方案 B？",                 # 无索取标记：不猜
    "",
    None,
])
def test_plain_text_question_misses(reply):
    assert _plain_text_question(reply) == ""


def _bare_bot(agent_id):
    bot = object.__new__(JarvisAssistant)
    bot._pending_clarification = ""
    bot._pending_clarification_meta = {}
    bot.turn = 5
    bot.principal = "jarvis-owner-workbench-" + agent_id
    bot.last_turn_correlation_id = "corr-plain"
    bot._avatar_agent_id = lambda: agent_id  # noqa: E731
    bot._emit_avatar = lambda *a, **k: None  # noqa: E731
    return bot


def test_plain_text_turn_end_enters_waiting_with_ids():
    bot = _bare_bot("bot-plain")
    bot._finish_avatar_turn("completed", "都查好了，请问发到哪个邮箱？")
    snap = get_avatar_engine().snapshot("bot-plain")
    assert snap.state is AvatarState.WAITING_FOR_INPUT
    assert snap.locked
    assert snap.detail["prompt"] == "都查好了，请问发到哪个邮箱？"
    assert snap.detail["task_id"] == (
        "chat:jarvis-owner-workbench-bot-plain:turn:5")
    assert snap.detail["run_id"] == "corr-plain"
    assert snap.detail["session_id"] == (
        "jarvis-owner-workbench-bot-plain")


def test_structured_clarification_wins_over_plain_text():
    bot = _bare_bot("bot-structured")
    bot._note_tool_output(
        {"status": "needs_clarification", "question": "工具问：哪一天？"})
    bot._finish_avatar_turn("completed", "请问几点？")
    snap = get_avatar_engine().snapshot("bot-structured")
    assert snap.detail["prompt"] == "工具问：哪一天？"


def test_plain_text_question_not_on_error_or_ordinary_done():
    bot = _bare_bot("bot-err")
    bot._finish_avatar_turn("error", "请问几点？")
    assert get_avatar_engine().snapshot("bot-err").waiting_tasks == ()
    bot2 = _bare_bot("bot-ordinary")
    emitted = []
    bot2._emit_avatar = lambda *a, **k: emitted.append(a)  # noqa: E731
    bot2._finish_avatar_turn("completed", "已经处理完了。")
    assert get_avatar_engine().snapshot("bot-ordinary").waiting_tasks == ()
    assert emitted == [("task.done",)]


# ── 重启恢复组合：逐作用域解除 + 互不解锁 ─────────────────────────

def _simulate_restart():
    """模拟网关重启：关落盘 store、清单例，下次 get 走恢复路径。"""
    store = adapters._persist_store  # noqa: SLF001
    if store is not None:
        store.close()
    adapters._persist_store = None  # noqa: SLF001
    adapters._engine = None  # noqa: SLF001
    return get_avatar_engine()


def test_waiting_restart_recovery_scoped_reply_and_no_cross_unlock(
        tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_AVATAR_STATE_DB", str(tmp_path / "avatar_state.db"))
    monkeypatch.setenv("JARVIS_AVATAR_STATE_PERSIST", "1")
    _simulate_restart()  # 首启：单例挂持久化（空库）
    assert notify_user_input_required(
        EMP, "几点开会？", task_id="chat:s1:turn:1",
        run_id="run-1", session_id="s1")
    assert notify_user_input_required(
        EMP, "选哪个方案？", task_id="chat:s2:turn:1",
        run_id="run-2", session_id="s2")
    assert notify_dependency_blocked(
        EMP, reason="缺报价表", waiting_on="Hughes", task_id="t-mat")
    seq_before = get_avatar_engine().snapshot(EMP).last_seq

    engine = _simulate_restart()
    snap = engine.snapshot(EMP)
    # 锁定态不丢：两条 waiting + 一条 blocked 全在，明细/seq 不回退。
    assert {t["task_id"] for t in snap.waiting_tasks} == {
        "chat:s1:turn:1", "chat:s2:turn:1"}
    assert {t["prompt"] for t in snap.waiting_tasks} == {
        "几点开会？", "选哪个方案？"}
    assert [t["task_id"] for t in snap.blocked_tasks] == ["t-mat"]
    assert snap.last_seq == seq_before
    restore = adapters.avatar_persistence_status()["restore"]
    assert restore["locked_kept"] >= 1

    # 异会话回复不解锁任何作用域。
    assert emit_runtime_event(EMP, "msg.sent", session_id="s-other")
    assert len(engine.snapshot(EMP).waiting_tasks) == 2
    # s1 回复只解 s1 作用域，s2 waiting 与 blocked 原样保留。
    assert emit_runtime_event(EMP, "msg.sent", session_id="s1")
    snap = engine.snapshot(EMP)
    assert [t["task_id"] for t in snap.waiting_tasks] == [
        "chat:s2:turn:1"]
    assert [t["task_id"] for t in snap.blocked_tasks] == ["t-mat"]

    # 重启后通道仍互不解锁：dependency 不解 waiting，
    # user_input 不解 blocked。
    assert notify_dependency_resolved(
        EMP, task_id="chat:s2:turn:1") is False
    assert notify_user_input_received(EMP, task_id="t-mat") is False
    snap = engine.snapshot(EMP)
    assert len(snap.waiting_tasks) == 1
    assert len(snap.blocked_tasks) == 1

    # 各走各的解除通道才清。
    assert emit_runtime_event(EMP, "msg.sent", session_id="s2")
    assert engine.snapshot(EMP).waiting_tasks == ()
    assert notify_dependency_resolved(EMP, task_id="t-mat") is True
    assert engine.snapshot(EMP).blocked_tasks == ()

    # 再重启：已解除的不复活，seq 继续单调。
    engine2 = _simulate_restart()
    snap = engine2.snapshot(EMP)
    assert snap.waiting_tasks == ()
    assert snap.blocked_tasks == ()
    assert snap.last_seq >= seq_before
