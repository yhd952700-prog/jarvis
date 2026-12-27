"""JARVIS 2.0 集成波 W1 后端对齐测试。

覆盖：
1. Agent ID 契约：绑定/权限/审批写入校验权威注册表
   （workbench bots.id + 固定 jarvis），不存在明确报错；
2. 内核事件 agent_id 发出点：聊天 thinking/working、工具
   tool_running、暂停 paused、审批 awaiting_approval 真实接通；
3. Runtime 工具闸：evaluate 双轴拦截/审批暂停/保留边界必批，
   未配置员工 compat 不锁死，enforce/off 开关；
4. 创建 avatar_id -> 落库 -> 列表回读 -> 绑定/权限/状态同 id。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    SOURCE_STATUS,
    emit_runtime_event,
    get_avatar_engine,
    reset_avatar_engine,
)
from src.model_hub.service import ModelHubService, NotFoundError as MHNotFound
from src.model_hub.store import ModelHubStore
from src.permission_center.runtime_gate import (
    _reset_gate_service,
    check_tool,
    map_tool,
)
from src.permission_center.service import (
    PermissionNotFoundError as PCNotFound,
    PermissionCenterService,
)
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import InMemorySecretStore
from src.workbench.agent_registry import (
    WorkbenchAgentRegistry,
    is_canonical_agent_id,
)
from src.workbench.store import WorkbenchStore


@pytest.fixture()
def wb(tmp_path):
    """临时 workbench 库 + 一名真实员工，返回 (store, registry, bot)。"""
    db = str(tmp_path / "workbench.db")
    store = WorkbenchStore(db)
    bot = store.create_bot("alice", {
        "name": "对齐员工", "job": "测试", "avatar_id": "jarvis-family-03",
    })
    return store, WorkbenchAgentRegistry(db), bot


@pytest.fixture(autouse=True)
def _fresh_engine():
    reset_avatar_engine()
    yield
    reset_avatar_engine()
    _reset_gate_service()


def _perm_service(tmp_path, registry):
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=registry.exists)


# --------------------------------------------------------------------- #
# 1. Agent ID 契约
# --------------------------------------------------------------------- #
def test_registry_jarvis_and_bot_existence(wb, tmp_path):
    _store, registry, bot = wb
    assert bot["id"].startswith("bot-") and len(bot["id"]) == 16
    assert is_canonical_agent_id(bot["id"])
    assert is_canonical_agent_id("jarvis")
    assert registry.exists("jarvis")
    assert registry.exists(bot["id"])
    assert not registry.exists("bot-000000000000")
    assert not registry.exists("agent-1")
    assert not registry.exists("")
    # 库尚不存在：无员工，不抛底层异常（jarvis 仍存在）。
    missing = WorkbenchAgentRegistry(str(tmp_path / "nope.db"))
    assert missing.exists("jarvis") is True
    assert missing.exists(bot["id"]) is False


def test_model_binding_requires_existing_agent(wb, tmp_path):
    _store, registry, bot = wb
    svc = ModelHubService(
        store=ModelHubStore(str(tmp_path / "mh.db")),
        secret_store=InMemorySecretStore(),
        agent_exists=registry.exists)
    try:
        with pytest.raises(MHNotFound) as exc:
            svc.set_binding("bot-000000000000", mode="inherit_global")
        assert exc.value.code == "agent_not_found"
        with pytest.raises(MHNotFound):
            svc.resolve("ghost")
        # 真实员工与固定 jarvis 都可绑定。
        assert svc.set_binding(bot["id"])["agent_id"] == bot["id"]
        assert svc.set_binding("jarvis")["agent_id"] == "jarvis"
    finally:
        svc.close()


def test_permission_writes_require_existing_agent(wb, tmp_path):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    ghost = "bot-000000000000"
    for write in (
        lambda: svc.set_agent_permission(ghost, "readonly"),
        lambda: svc.grant_all(ghost, confirm=False),
        lambda: svc.grant_all(ghost, confirm=True),
        lambda: svc.revoke_all(ghost),
        lambda: svc.set_paused(ghost, True),
        lambda: svc.set_agent_approval(ghost, mode="auto_all"),
        lambda: svc.create_approval_request(ghost, "标题"),
    ):
        with pytest.raises(PCNotFound) as exc:
            write()
        assert exc.value.code == "agent_not_found"
    # evaluate 不抛：明确 denied + agent_exists=False。
    r = svc.evaluate(ghost, "filesystem", "read")
    assert r["allowed"] is False and r["agent_exists"] is False
    # 真实员工/jarvis 写入正常，读视图带存在性。
    assert svc.set_agent_permission(bot["id"], "readonly")["agent_exists"]
    assert svc.set_agent_permission("jarvis", "readonly")["agent_exists"]


# --------------------------------------------------------------------- #
# 2. 事件发出点
# --------------------------------------------------------------------- #
def test_runtime_events_thinking_working_tool_completed(wb):
    _store, _registry, bot = wb
    engine = get_avatar_engine()
    seen = []
    engine.subscribe(lambda snap, event: seen.append(snap.state))
    emit_runtime_event(bot["id"], "msg.sent")
    assert engine.snapshot(bot["id"]).state is AvatarState.THINKING
    emit_runtime_event(bot["id"], "plan.done")
    assert engine.snapshot(bot["id"]).state is AvatarState.WORKING
    emit_runtime_event(bot["id"], "tool.start", payload={"tool": "read_file"})
    assert engine.snapshot(bot["id"]).state is AvatarState.TOOL_RUNNING
    emit_runtime_event(bot["id"], "tool.end",
                       payload={"has_active_task": True})
    # 员工级作用域 tool.end 回 idle（引擎规格）；生成继续时
    # _execute_tool 紧跟 plan.done 回 working。
    assert engine.snapshot(bot["id"]).state is AvatarState.IDLE
    emit_runtime_event(bot["id"], "plan.done")
    assert engine.snapshot(bot["id"]).state is AvatarState.WORKING
    emit_runtime_event(bot["id"], "task.done")
    assert engine.snapshot(bot["id"]).state is AvatarState.COMPLETED
    assert AvatarState.TOOL_RUNNING in seen
    # 无归属丢弃，不猜员工。
    assert emit_runtime_event("", "msg.sent") is False


def test_pause_and_approval_events(wb, tmp_path):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    engine = get_avatar_engine()
    svc.set_paused(bot["id"], True)
    assert engine.snapshot(bot["id"]).state is AvatarState.PAUSED
    svc.set_paused(bot["id"], False)
    assert engine.snapshot(bot["id"]).state is AvatarState.IDLE
    req = svc.create_approval_request(
        bot["id"], "付款审批", operation_type="payment")
    assert engine.snapshot(bot["id"]).state is AvatarState.AWAITING_APPROVAL
    svc.decide_approval_request(req["request_id"], approve=True)
    assert engine.snapshot(bot["id"]).state is AvatarState.WORKING


def test_source_status_honest_unconnected():
    by_source = {s["source"]: s["status"] for s in SOURCE_STATUS}
    assert by_source["tool execution (ai.jarvis _execute_tool + kernel action)"] == "connected"
    assert by_source["chat runtime (ai.jarvis JarvisAssistant)"] == "connected"
    assert by_source["permission_center pause/approval"] == "connected"
    # listening connected；offline 生产者 = stop/recover + 员工
    # 创建/归档/恢复/删除生命周期（mascot-producers）-> connected；
    # kernel/workflow 审批仍 partial（无归属 goal 不冒充）。
    assert by_source["voice session (voice.session VoiceSession + wake)"] == "connected"
    assert by_source["agent stop/recover + bot lifecycle (workbench)"] == "connected"
    assert by_source["kernels.execution / workflow.engine (EventBus)"] == "partial"
    assert by_source["workflow approval decided/expired (workflow.engine)"] == "partial"
    assert by_source["team delegate (ai.team_service via TeamOrchestrator)"] == "connected"
    # D4/D5 Hughes 2026-12-16 永久关闭。
    assert by_source["D4 打包管线 / D5 埋点 sink"] == "permanently_off"


def _fake_assistant(bot_id):
    from src.ai.jarvis import JarvisAssistant

    assistant = object.__new__(JarvisAssistant)
    assistant.bot_row = {"id": bot_id}
    assistant.principal = "alice"
    assistant.turn = 1
    assistant.audit_principal = "alice"
    assistant.allowed_tools = None
    assistant.last_turn_correlation_id = "corr-1"
    return assistant


def test_chat_thinking_working_chain(wb):
    """真实 JarvisAssistant.chat 方法发出 thinking->working->completed。"""
    _store, _registry, bot = wb
    assistant = _fake_assistant(bot["id"])
    assistant._new_turn = lambda: "corr-1"
    assistant._authorize_chat = lambda message, phase: None
    assistant._local_no_model_reply = lambda message: None
    assistant._build_messages = lambda message: []
    states = []

    class _FakeProvider:
        model = "mock-model"

        def chat(self, messages, **kwargs):
            # 生成中：msg.sent(thinking) 与单管线 _run_turn 的
            # plan.done(working) 均已发出——观测两态。
            states.append(get_avatar_engine().snapshot(bot["id"]).state)
            return "回复"

    # 单管线收敛：thinking 由 _run_turn 发 msg.sent，working 由其工具
    # loop 每轮发 plan.done；provider 面注入观测点。msg.sent 后、
    # plan.done 前的 THINKING 态在 _emit_avatar 处观测。
    real_emit = assistant._emit_avatar

    def _emit_spy(event_type, **payload):
        real_emit(event_type, **payload)
        if event_type == "msg.sent":
            states.append(get_avatar_engine().snapshot(bot["id"]).state)

    assistant._emit_avatar = _emit_spy
    assistant.provider = _FakeProvider()
    assistant.route_grade = ""
    assistant.system_prompt = ""
    assistant._presaved_turn = None
    assistant._commit_turn = lambda *a, **k: None
    result = assistant.chat("你好")
    assert result["status"] == "completed"
    assert states == [AvatarState.THINKING, AvatarState.WORKING]
    assert get_avatar_engine().snapshot(bot["id"]).state is AvatarState.COMPLETED


# --------------------------------------------------------------------- #
# 3. Runtime 工具闸
# --------------------------------------------------------------------- #
def test_gate_compat_unconfigured_allows_non_reserved(wb, tmp_path, monkeypatch):
    _store, registry, bot = wb
    monkeypatch.delenv("JARVIS_PERMISSION_RUNTIME_GATE", raising=False)
    svc = _perm_service(tmp_path, registry)
    # 未配置：默认 grants 全 denied 也不锁死现有功能。
    gate = check_tool(bot["id"], "python_compute", service=svc)
    assert gate["decision"] == "allow" and gate["gate_mode"] == "compat"
    assert gate["evaluation"]["allowed"] is False  # 双轴原样保留在案
    assert gate["evaluation"]["configured"] is False


def test_gate_reserved_always_approval_and_consume_once(wb, tmp_path):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    gate = check_tool(bot["id"], "read_file",
                      args={"operation_type": "payment"}, service=svc)
    assert gate["decision"] == "awaiting_approval"
    assert gate["reserved_boundary"] is True
    req_id = gate["approval_request"]["request_id"]
    # 未批准重试：仍暂停（新请求），不执行。
    gate2 = check_tool(bot["id"], "read_file",
                       args={"operation_type": "payment"}, service=svc)
    assert gate2["decision"] == "awaiting_approval"
    svc.decide_approval_request(req_id, approve=True)
    gate3 = check_tool(bot["id"], "read_file",
                       args={"operation_type": "payment"}, service=svc)
    assert gate3["decision"] == "allow"
    # 凭据一次性：再来一次重新审批。
    gate4 = check_tool(bot["id"], "read_file",
                       args={"operation_type": "payment"}, service=svc)
    assert gate4["decision"] == "awaiting_approval"


def test_gate_configured_readonly_denies_exec(wb, tmp_path):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    svc.set_agent_permission(bot["id"], "readonly")
    assert check_tool(bot["id"], "read_file", service=svc)["decision"] == "allow"
    gate = check_tool(bot["id"], "python_compute", service=svc)
    assert gate["decision"] == "deny" and "未授予" in gate["reason"]
    # 已配置权限后默认 ask_risky 生效：all_open 的高风险工具请示。
    svc.grant_all(bot["id"], confirm=True)
    gate = check_tool(bot["id"], "python_compute", service=svc)
    assert gate["decision"] == "awaiting_approval"


def test_gate_approval_deny_rule_and_paused(wb, tmp_path):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    svc.set_agent_approval(bot["id"], mode="ask_risky",
                           rules={"exec_command": "deny"})
    gate = check_tool(bot["id"], "python_compute", service=svc)
    assert gate["decision"] == "deny"
    svc.set_paused(bot["id"], True)
    gate = check_tool(bot["id"], "read_file", service=svc)
    assert gate["decision"] == "deny" and "暂停" in gate["reason"]


def test_gate_enforce_and_off_modes(wb, tmp_path, monkeypatch):
    _store, registry, bot = wb
    svc = _perm_service(tmp_path, registry)
    monkeypatch.setenv("JARVIS_PERMISSION_RUNTIME_GATE", "enforce")
    assert check_tool(bot["id"], "read_file", service=svc)["decision"] == "deny"
    monkeypatch.setenv("JARVIS_PERMISSION_RUNTIME_GATE", "off")
    gate = check_tool(bot["id"], "read_file", service=svc)
    assert gate["decision"] == "allow" and gate["gate_mode"] == "off"
    # 保留边界不随闸门开关降级：off 时付款仍建单须 Hughes 批准。
    gate = check_tool(bot["id"], "read_file",
                      args={"operation_type": "payment"}, service=svc)
    assert gate["decision"] == "awaiting_approval"
    monkeypatch.delenv("JARVIS_PERMISSION_RUNTIME_GATE")
    # 身份收敛过渡：未入注册表旧 ID compat 非保留兼容放行，
    # 保留边界仍拦截（不存在员工无法建审批请求）。
    assert check_tool("ghost", "read_file", service=svc)["decision"] == "allow"
    assert check_tool("ghost", "read_file",
                      args={"operation_type": "payment"},
                      service=svc)["decision"] == "deny"


def test_map_tool_reserved_detection():
    assert map_tool("read_file", args={"path": "payment.txt"})[2] == "read"
    assert map_tool("read_file", args={"operation_type": "付款"})[2] == "payment"
    assert map_tool("pay_invoice")[2] == "payment"
    assert map_tool("unknown_tool")[:2] == ("external_mcp", "call_tool")


def test_execute_tool_gate_and_tool_running(wb, tmp_path, monkeypatch):
    """真实 _execute_tool：闸拦截/审批暂停不执行，放行发 tool_running。"""
    store, registry, bot = wb
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv(
        "JARVIS_PERMISSION_CENTER_DB", str(tmp_path / "perm.db"))
    monkeypatch.delenv("JARVIS_PERMISSION_RUNTIME_GATE", raising=False)
    _reset_gate_service()
    assistant = _fake_assistant(bot["id"])
    calls = []
    tool = SimpleNamespace(name="python_compute",
                           tool_id="jarvis.python.compute")
    assistant._tool_list = [tool]
    assistant.tools = SimpleNamespace(
        execute=lambda tool_id, args, **kw: calls.append(tool_id) or
        SimpleNamespace(success=True, output={"ok": True}, error=None))

    # 未配置 compat 放行 + tool.start/end 真实发出。
    seen = []
    get_avatar_engine().subscribe(
        lambda snap, event: seen.append(snap.state))
    out = assistant._execute_tool("python_compute", {"code": "1+1"})
    assert out == {"ok": True} and len(calls) == 1
    assert AvatarState.TOOL_RUNNING in seen

    # 配置 readonly 后严格拦截，不执行。
    svc = _perm_service(tmp_path, registry)
    svc.set_agent_permission(bot["id"], "readonly")
    out = assistant._execute_tool("python_compute", {"code": "1+1"})
    assert out["status"] == "forbidden" and len(calls) == 1

    # 保留边界：审批暂停不执行；批准后重试执行一次。
    svc.grant_all(bot["id"], confirm=True)
    svc.set_agent_approval(bot["id"], mode="auto_all")
    out = assistant._execute_tool(
        "python_compute", {"code": "pay", "operation_type": "payment"})
    assert out["status"] == "awaiting_approval" and len(calls) == 1
    svc.decide_approval_request(out["approval_request_id"], approve=True)
    out = assistant._execute_tool(
        "python_compute", {"code": "pay", "operation_type": "payment"})
    assert out == {"ok": True} and len(calls) == 2
    _reset_gate_service()


# --------------------------------------------------------------------- #
# 4. 创建 avatar_id 全链同 id
# --------------------------------------------------------------------- #
def test_create_avatar_id_list_and_binding_same_agent(wb, tmp_path):
    store, registry, bot = wb
    assert bot["avatar_id"] == "jarvis-family-03"
    listed = {b["id"]: b for b in store.list_bots(["alice"])}
    assert listed[bot["id"]]["avatar_id"] == "jarvis-family-03"
    # 同一权威 id 贯穿模型绑定、权限、头像状态快照。
    svc = ModelHubService(
        store=ModelHubStore(str(tmp_path / "mh.db")),
        secret_store=InMemorySecretStore(), agent_exists=registry.exists)
    try:
        assert svc.set_binding(bot["id"])["agent_id"] == bot["id"]
    finally:
        svc.close()
    perm = _perm_service(tmp_path, registry)
    assert perm.set_agent_permission(bot["id"], "readonly")["agent_id"] == bot["id"]
    from src.api.avatar_state_api import _employee_item

    item = _employee_item(listed[bot["id"]])
    assert item["bot_id"] == item["agent_id"] == bot["id"]
    assert item["avatar_id"] == "jarvis-family-03"
