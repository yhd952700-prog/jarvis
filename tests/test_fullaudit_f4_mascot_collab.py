"""F4 吉祥物与公司协作诚实性：13 状态真事件、协作不推导、假冒修复。

覆盖：
- 基线集成 E 线 13 状态引擎（单引擎，不建第二套）；
- Collaborating 只由真实 collaboration 事件产生，working 不推导；
- team_service delegate 真执行发协作开始/结束（双向）；
- a2b 缺材料带 bot_id -> blocked（原因+等待对象），不带丢弃；
- 等人拍板带 bot_id -> awaiting_approval；派子任务审批 -> 派活者等待审批；
- 用户聊天回复解除 waiting_for_input；工具失败后同轮完成解除 error；
- 无真实事件员工 API 呈现 offline/no_runtime_event_yet，不冒充待命；
- D4/D5 永久关闭 env 不能打开；
- 前端：协作只认 activity、原型模拟回复明示、sendCore 单份、
  reduced-motion 降级、14 rig x 13 状态资产/姿态齐全、工位点击进聊天。
"""

from __future__ import annotations

import json
import pathlib
import re

import pytest

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    apply_push_event,
    emit_runtime_event,
    get_avatar_engine,
    get_feature_config,
    notify_collaboration_ended,
    notify_collaboration_started,
    notify_user_input_required,
    reset_avatar_engine,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()


def test_thirteen_states_single_engine():
    assert len(list(AvatarState)) == 13
    assert AvatarState.WAITING_FOR_INPUT.value == "waiting_for_input"
    assert AvatarState.BLOCKED.value == "blocked"


def test_working_does_not_imply_collaborating():
    engine = get_avatar_engine()
    emit_runtime_event("bot-a", "plan.done")
    snap = engine.snapshot("bot-a")
    assert snap.state is AvatarState.WORKING
    assert not snap.activity
    notify_collaboration_started("bot-a", collaborators=["bot-b"], step="对齐")
    snap = engine.snapshot("bot-a")
    assert snap.state is AvatarState.WORKING
    assert snap.activity["type"] == "collaborating"
    assert snap.activity["collaborators"] == ["bot-b"]
    notify_collaboration_ended("bot-a")
    assert not engine.snapshot("bot-a").activity


def test_multi_employee_different_states_simultaneously():
    engine = get_avatar_engine()
    emit_runtime_event("a", "msg.sent")                 # thinking
    emit_runtime_event("b", "agent.paused")             # paused
    notify_user_input_required("c", prompt="预算上限？")
    from src.avatar_state_adapters import notify_dependency_blocked

    notify_dependency_blocked("d", reason="缺发票", waiting_on="Hughes")
    emit_runtime_event("e", "process.exit")             # offline
    states = {k: engine.snapshot(k).state for k in "abcde"}
    assert states == {
        "a": AvatarState.THINKING,
        "b": AvatarState.PAUSED,
        "c": AvatarState.WAITING_FOR_INPUT,
        "d": AvatarState.BLOCKED,
        "e": AvatarState.OFFLINE,
    }
    assert engine.snapshot("c").detail["prompt"] == "预算上限？"
    assert engine.snapshot("d").detail["reason"] == "缺发票"


def test_chat_reply_unlocks_waiting_and_completion_unlocks_tool_error():
    engine = get_avatar_engine()
    notify_user_input_required("bot-a", prompt="选哪个方案？")
    assert engine.snapshot("bot-a").state is AvatarState.WAITING_FOR_INPUT
    emit_runtime_event("bot-a", "msg.sent")
    assert engine.snapshot("bot-a").state is AvatarState.THINKING
    # 工具失败 -> error 锁定；同轮 Runtime 完成 -> completed，不卡异常。
    emit_runtime_event("bot-a", "tool.error")
    assert engine.snapshot("bot-a").state is AvatarState.ERROR
    emit_runtime_event("bot-a", "task.done")
    assert engine.snapshot("bot-a").state is AvatarState.COMPLETED


def test_missing_material_blocked_only_with_bot_id():
    engine = get_avatar_engine()
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"task_id": "t1", "event": "waiting_material",
                 "missing": "营业执照", "waiting_on": "Hughes"},
    }) is False  # 无 bot_id 不猜员工
    assert apply_push_event(engine, {
        "type": "task.lifecycle",
        "data": {"task_id": "t1", "event": "waiting_material",
                 "bot_id": "bot-a", "missing": "营业执照",
                 "waiting_on": "Hughes"},
    }) is True
    snap = engine.snapshot("bot-a")
    assert snap.state is AvatarState.BLOCKED
    assert snap.detail["reason"] == "营业执照"
    assert snap.detail["waiting_on"] == "Hughes"


def test_a2b_producers_carry_bot_id(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE", str(tmp_path / "a2b.json"))
    from src.gateway import a2b

    events = []
    monkeypatch.setattr(a2b, "_emit", lambda t, d: events.append((t, d)))
    monkeypatch.setattr(
        "src.gateway.a2a.report_needs_decision",
        lambda *a, **k: {"id": "n1"},
    )
    a2b.report_missing_material("t9", "合同扫描件", owner="alice",
                                bot_id="bot-a")
    kind, data = events[-1]
    assert kind == "task.lifecycle"
    assert data["bot_id"] == "bot-a" and data["event"] == "waiting_material"


def test_collaboration_delegate_emits_real_activity(monkeypatch, tmp_path):
    from src.ai.team_service import TeamService
    from src.ai.team_store import TeamStore

    class FakeProvider:
        def generate_with_retry(self, prompt, **kwargs):
            # 执行中应能看到协作活动（真实执行点，非推导）。
            snap = get_avatar_engine().snapshot(worker_id)
            seen.append(snap.activity)
            return "done"

    service = TeamService(
        provider=FakeProvider(),
        store=TeamStore(str(tmp_path / "team.db")))
    manager_id = service.manager_id
    worker_id = service._members["researcher"].id
    seen = []
    result = service.dispatch("principal-1", "researcher", "调研")
    assert result["status"] == "accepted"
    import time as _time
    # 结束通知双向顺序发出（先 worker 后 manager，两次独立 emit）：
    # 只等 worker 清空会在 manager 清除前撞中断言（CI shard17 实证）。
    # 等双方都清空；manager 若真不清除，超时后下方断言仍失败。
    for _ in range(100):
        if (seen
                and not get_avatar_engine().snapshot(worker_id).activity
                and not get_avatar_engine().snapshot(manager_id).activity):
            break
        _time.sleep(0.05)
    assert seen and seen[0]["type"] == "collaborating"
    assert seen[0]["collaborators"] == [manager_id]
    # 结束后活动清除。
    assert not get_avatar_engine().snapshot(worker_id).activity
    assert not get_avatar_engine().snapshot(manager_id).activity


def test_no_event_employee_presented_offline_not_idle():
    from src.api.avatar_state_api import _employee_item

    item = _employee_item({"id": "bot-new", "name": "新员工",
                           "avatar_id": "jarvis-family-03"})
    assert item["state"] == "offline"
    assert item["detail"]["source"] == "no_runtime_event_yet"
    emit_runtime_event("bot-new", "task.done")
    item = _employee_item({"id": "bot-new", "name": "新员工",
                           "avatar_id": "jarvis-family-03"})
    assert item["state"] == "completed"


def test_d4_d5_permanently_off_env_cannot_open(monkeypatch):
    monkeypatch.setenv("JARVIS_AVATAR_ASSETS_BUNDLED", "1")
    monkeypatch.setenv("JARVIS_AVATAR_TELEMETRY_ENABLED", "true")
    config = get_feature_config()
    assert config.assets_bundled is False
    assert config.telemetry_enabled is False
    assert config.to_dict()["permanently_off"]


def test_frontend_honesty_contract():
    # 清理版现行锚点（等强退役）：lsActivityOf/badgeOf/stage 只认
    # activity.type，内嵌 adapter 透传 activity/blocked_tasks。
    index = (ROOT / "ui2-workbench" / "index.html").read_text()
    start = index.index("/* adapter.js 内嵌")
    adapter = index[index.rindex("<script>", 0, start):
                    index.index("</script>", start)]
    # 协作只认真实 activity，不再 working+汇报对象推导。
    assert 'var a=id==="jarvis"?jarvisLiveActivity:(emp(id)||{}).activity;' in index
    assert ('if(a.type==="collaborating")return{type:"collaborating",'
            'collaborators:a.collaborators||[]};') in index
    assert 'var collab=!!(act&&act.type==="collaborating");' in index  # ci-i
    assert "汇报对象同在舞台" not in index
    assert "activity: it.activity || null," in adapter
    assert "blocked_tasks: Array.isArray(it.blocked_tasks)" in adapter
    # 非 live 不造模拟回复、明示未执行；live 走真 Runtime 流。
    assert "消息先帮你记下了。连接一个模型后，它就能回复你、开始干活。" in index
    assert "if(LIVE){liveSend(t);return}" in index
    assert 'rawFetch("/v1/chat/stream"' in adapter
    # sendCore 单份（重复定义已删，监听不重复注册）。
    assert index.count("function sendCore(t)") == 1
    # 工位点击进独立聊天（175ea7702 起经 pick 包装：先记 picked
    # 吉祥物跳跃反馈，再 bridge.onPick 进聊天；两段都须在位）。
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text()
    assert "onClick={() => pick(e.id)}" in islands
    assert "const pick = (id: string) => { setPickedId(id); bridge.onPick(id); };" in islands
    # reduced-motion：CSS 全关动画 + rig 关闭整图降级 + 变化监听。
    assert "prefers-reduced-motion:reduce" in index
    # fe9: reduced-motion 保证在 guarantees 顶层，无 important 优先级
    assert "animation:none;transition:none;scroll-behavior:auto" in index
    assert 'matchMedia("(prefers-reduced-motion: reduce)")' in index
    # 13 状态前端齐全（含 av-anim 两新态）。
    for state in AvatarState:
        assert state.value in index
    assert ".av-anim-waiting_for_input" in index
    assert ".av-anim-blocked" in index


def test_rig_assets_14_mascots():
    rig = ROOT / "ui2-workbench" / "rig" / "assets"
    for i in range(1, 15):
        folder = rig / ("rig-%02d" % i)
        assert folder.is_dir(), folder
        meta = json.loads((folder / "rig.json").read_text())
        assert meta
        for layer in ("base.png", "eyeL.png", "eyeR.png", "mouth.png"):
            assert (folder / layer).stat().st_size > 0
    engine_js = (ROOT / "ui2-workbench" / "rig" / "rig-engine.js").read_text()
    for state in AvatarState:
        assert re.search(r"\b%s\b" % state.value, engine_js), state
