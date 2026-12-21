"""Space 后加最终隔离负测（后端五家融合第五批分片 D）。

Hughes 2026-12-19「Space放在后面才弄」：核心已移植，现加最终隔离
层负测。覆盖跨 Space 访问 terminal 会话 / lease / computer 对象 /
sidecar IPC 信封 space 不一致 / broker host_command / PC 只读聚合 /
审批读列决，全部 fail-closed 拒绝且零副作用；global_legacy 默认
不可见且不删。真实 store / 真实 Node sidecar / 真实子进程，无 Mock
冒充。

原 2 xfail(strict)（workflow 审批中心 Space 门、PC 通用单 Space
回填）已由 backend-five6 分片 D 根因修复转绿：approval-peer 实为
删除/失效面不含 Space 门，等待条件属误挂。验收：
  pytest tests/test_backend_five5_space_final_negtests.py -q
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest

SPACE_A = "space-a"
SPACE_B = "space-b"


# ---------------------------------------------------------------- fixtures
@pytest.fixture()
def two_spaces(tmp_path, monkeypatch):
    """真实 CompanySpaceStore：alice=space-a 成员、bob=space-b 成员。"""
    from src.company_space import CompanySpaceStore, _reset_company_space_store

    db = tmp_path / "company_space.db"
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(db))
    _reset_company_space_store()
    store = CompanySpaceStore(str(db))
    a = store.create_company("Acme", owner="alice")
    b = store.create_company("Beta", owner="bob")
    store.bind_bot("bot-a", a["company_id"])
    store.bind_bot("bot-b", b["company_id"])
    store.close()
    _reset_company_space_store()
    yield {"a": a["space_id"], "b": b["space_id"]}
    _reset_company_space_store()


# ---------------------------------------------------------------- terminal
def _terminal(tmp_path, bindings):
    from src.computer.terminal.service import BotTerminalService
    from src.workflow.store import WorkflowStore

    ran = []

    def runner(argv, timeout, injected_env=None):
        ran.append(list(argv))
        return {"exit_code": 0, "stdout": {"text": "ok"},
                "stderr": {"text": ""}, "timed_out": False}

    svc = BotTerminalService(
        workflow_store=WorkflowStore(str(tmp_path / "wf.db")),
        enabled=lambda: True, runner=runner,
        workspace_root=tmp_path / "ws",
        space_resolver=lambda bot: bindings.get(bot))
    return svc, ran


def test_terminal_cross_space_session_access_denied_no_side_effect(tmp_path):
    from src.computer.terminal.service import (
        TerminalBlockedError, TerminalSessionNotFoundError)

    bindings = {"bot-a": SPACE_A, "bot-b": SPACE_B}
    svc, ran = _terminal(tmp_path, bindings)
    sess = svc.start_session(bot_key="bot-a", space_id=SPACE_A)
    sid = sess["session_id"]
    # 显式跨 Space 读/关/跑：一律拒绝，会话仍 active、零执行零建单。
    for call in (
        lambda: svc.session_status("bot-a", sid, space_id=SPACE_B),
        lambda: svc.close_session("bot-a", sid, space_id=SPACE_B),
        lambda: svc.run_command(bot_key="bot-a", session_id=sid,
                                command="echo hi", space_id=SPACE_B),
    ):
        with pytest.raises(TerminalBlockedError, match="cross_space"):
            call()
    # 他 Space 的 bot 拿 session_id：不存在口径，不泄漏归属。
    with pytest.raises(TerminalSessionNotFoundError):
        svc.session_status("bot-b", sid)
    with pytest.raises(TerminalSessionNotFoundError):
        svc.run_command(bot_key="bot-b", session_id=sid, command="echo hi")
    after = svc.session_status("bot-a", sid, space_id=SPACE_A)
    assert after["status"] == "active"
    assert after["history"] == [] and after["pending_approval_ids"] == []
    assert ran == []


def test_terminal_self_reported_space_and_unbound_bot_denied(tmp_path):
    from src.computer.terminal.service import TerminalBlockedError

    svc, ran = _terminal(tmp_path, {"bot-a": SPACE_A})
    with pytest.raises(TerminalBlockedError, match="cross_space"):
        svc.start_session(bot_key="bot-a", space_id=SPACE_B)
    # 无绑定 bot 自报 space 不是权威；无 space 同样 fail-closed。
    with pytest.raises(TerminalBlockedError, match="space_required"):
        svc.start_session(bot_key="ghost", space_id=SPACE_A)
    with pytest.raises(TerminalBlockedError, match="space_required"):
        svc.start_session(bot_key="ghost")
    assert svc.state("bot-a")["sessions"] == []
    assert ran == []


def test_terminal_session_dies_when_bot_rebound_to_other_space(tmp_path):
    """bot 改绑他 Space 后旧会话不得继续在本 Space 执行。"""
    from src.computer.terminal.service import TerminalBlockedError

    bindings = {"bot-a": SPACE_A}
    svc, ran = _terminal(tmp_path, bindings)
    sid = svc.start_session(bot_key="bot-a")["session_id"]
    bindings["bot-a"] = SPACE_B  # 改绑
    with pytest.raises(TerminalBlockedError, match="cross_space"):
        svc.run_command(bot_key="bot-a", session_id=sid, command="echo hi")
    with pytest.raises(TerminalBlockedError, match="cross_space"):
        svc.session_status("bot-a", sid)
    assert ran == []
    # 解绑同样 fail-closed（不信任会话旧归属继续跑）。
    bindings.clear()
    with pytest.raises(TerminalBlockedError, match="space_required"):
        svc.run_command(bot_key="bot-a", session_id=sid, command="echo hi")
    assert ran == []


def test_terminal_workspace_escape_and_scope_nesting_denied(tmp_path):
    from src.computer.terminal.process_registry import ProcessRegistry
    from src.computer.terminal.scope import (
        ScopeError, TerminalScope, bind_scope, require_scope)
    from src.computer.terminal.workspace import (
        WorkspaceError, resolve_inside, space_workspace)

    ws_a = space_workspace(tmp_path, SPACE_A, "bot-a")
    ws_b = space_workspace(tmp_path, SPACE_B, "bot-b")
    assert ws_a != ws_b and SPACE_A in str(ws_a)
    for escape in ("../space-b/bot-b", str(ws_b), "../../etc"):
        with pytest.raises(WorkspaceError, match="workspace_escape"):
            resolve_inside(ws_a, escape)
    with pytest.raises(WorkspaceError, match="space_required"):
        space_workspace(tmp_path, "", "bot-a")
    # 嵌套绑定他 Space 拒绝；同 Space 重入放行。
    with bind_scope(TerminalScope(space_id=SPACE_A, bot_key="bot-a")):
        assert require_scope(SPACE_A).space_id == SPACE_A
        with pytest.raises(ScopeError, match="cross_space"):
            with bind_scope(TerminalScope(space_id=SPACE_B)):
                pass
        with pytest.raises(ScopeError, match="cross_space"):
            require_scope(SPACE_B)
    with pytest.raises(ScopeError, match="space_required"):
        require_scope(SPACE_A)
    # 进程登记：跨 Space 终止拒绝且进程仍活；本 Space 可终止。
    proc = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(30)"], start_new_session=True)
    try:
        reg = ProcessRegistry()
        reg.register(proc, space_id=SPACE_A, bot_key="bot-a", session_id="s1")
        assert [r["pid"] for r in reg.list(space_id=SPACE_B)] == []
        with pytest.raises(PermissionError, match="cross_space"):
            reg.terminate(proc.pid, space_id=SPACE_B)
        assert proc.poll() is None
        assert reg.terminate_space(SPACE_B) == 0
        assert proc.poll() is None
        assert reg.terminate(proc.pid, space_id=SPACE_A) is True
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)


# ---------------------------------------------------------------- lease
@pytest.fixture()
def lease_registry(tmp_path):
    from src.computer.lease import ComputerLeaseRegistry

    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"))
    yield reg
    reg.close()


def _acquire(reg, space=SPACE_A, bot="bot-a", **kw):
    return reg.acquire(company_id="co-" + space, space_id=space, bot_id=bot,
                       backend_kind="sandbox", **kw)


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_lease_cross_space_all_verbs_denied_zero_side_effect(lease_registry):
    from src.computer.lease import ComputerState, LeaseError

    reg = lease_registry
    lease = _acquire(reg)
    before = reg.get(lease.computer_id)
    cross_calls = (
        lambda: reg.assert_action_allowed(
            lease.computer_id, space_id=SPACE_B, bot_id="bot-a",
            fence=lease.fence),
        lambda: reg.renew(lease.computer_id, space_id=SPACE_B,
                          bot_id="bot-a", fence=lease.fence),
        lambda: reg.release(lease.computer_id, space_id=SPACE_B,
                            bot_id="bot-a", fence=lease.fence),
        lambda: reg.transition(lease.computer_id, ComputerState.SUSPENDED,
                               space_id=SPACE_B, bot_id="bot-a"),
        lambda: _acquire(reg, space=SPACE_B, bot="bot-b",
                         computer_id=lease.computer_id),
    )
    for call in cross_calls:
        with pytest.raises(LeaseError) as exc:
            call()
        assert exc.value.reason == "cross_space", exc.value.reason
    after = reg.get(lease.computer_id)
    assert (after.state, after.fence, after.lease_expires_at,
            after.last_activity_at, after.space_id, after.bot_id) == (
        before.state, before.fence, before.lease_expires_at,
        before.last_activity_at, SPACE_A, "bot-a")
    # 列/查只见本 Space；缺 space fail-closed。
    assert [l.computer_id for l in reg.list_for_space(SPACE_A)] == [
        lease.computer_id]
    assert reg.list_for_space(SPACE_B) == []
    assert reg.live_lease_for_bot(SPACE_B, "bot-a") is None
    with pytest.raises(LeaseError) as exc:
        reg.list_for_space("")
    assert exc.value.reason == "space_missing"
    with pytest.raises(LeaseError):
        _acquire(reg, space="", bot="bot-x")


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_lease_desktop_switch_is_per_space_default_off(lease_registry):
    from src.computer.lease import LeaseError

    reg = lease_registry
    # 默认关：两 Space 都拒。
    for space in (SPACE_A, SPACE_B):
        with pytest.raises(LeaseError) as exc:
            reg.require_space_desktop(space)
        assert exc.value.reason == "space_desktop_disabled"
    reg.set_space_desktop_enabled(SPACE_A, True, company_id="co-a")
    reg.require_space_desktop(SPACE_A)  # 本 Space 放行
    with pytest.raises(LeaseError) as exc:  # 他 Space 不沾光
        reg.require_space_desktop(SPACE_B)
    assert exc.value.reason == "space_desktop_disabled"
    with pytest.raises(LeaseError):
        reg.require_space_desktop("")
    with pytest.raises(LeaseError):
        reg.set_space_desktop_enabled("", True)


# ---------------------------------------------------------------- sidecar IPC
@pytest.fixture()
def supervisor():
    from src.dual_engine.supervisor import SidecarSupervisor

    sup = SidecarSupervisor()
    sup.start()
    yield sup
    sup.stop()


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_sidecar_envelope_space_mismatch_denied_all_scoped_methods(supervisor):
    from src.dual_engine.protocol import SidecarError

    scoped = ("computer.recovery", "computer.lease", "computer.idle",
              "approval.validate", "security.sandbox_validate",
              "security.tool_policy")
    for method in scoped:
        params = {"space_id": SPACE_A, "op": "validate", "payload": {}}
        # 信封 space 与 params space 不一致 -> 403 space mismatch。
        with pytest.raises(SidecarError) as exc:
            supervisor.call(method, params, space_id=SPACE_B)
        assert "space mismatch" in str(exc.value), (method, exc.value)
        # 信封缺 space 同样拒绝（不信任 params 自报）。
        with pytest.raises(SidecarError) as exc:
            supervisor.call(method, params)
        assert "space mismatch" in str(exc.value), (method, exc.value)
    # 系统 op 不得冒充 Space：带信封 space 一律拒绝。
    for method, params in (
        ("system.idle_sweep", {"payload": {"leases": [], "now_ms": 0,
                                           "idle_ms": 1}}),
        ("system.lease_pure", {"op": "lease_abandoned_claim",
                               "payload": {"claimed_at_ms": 0, "now_ms": 0}}),
    ):
        with pytest.raises(SidecarError):
            supervisor.call(method, params, space_id=SPACE_A)
    # lease_pure 只许两纯 op，借道 lease 决定拒绝。
    with pytest.raises(SidecarError):
        supervisor.call("system.lease_pure",
                        {"op": "lease_renew_decision", "payload": {}})


@pytest.mark.skipif(shutil.which("node") is None, reason="node required")
def test_sidecar_inner_lease_snapshot_cross_space_denied(supervisor):
    """信封/params 一致但 payload 内 lease 属他 Space：TS 核心拒绝。"""
    snapshot = {
        "computer_id": "cmp-1", "company_id": "co-a", "space_id": SPACE_A,
        "bot_id": "bot-a", "backend_kind": "sandbox", "state": "running",
        "lease_expires_at_ms": 9_999_999_999_999, "fence": 1,
        "created_at_ms": 0, "updated_at_ms": 0, "last_activity_at_ms": 0,
    }
    outcome = supervisor.call(
        "computer.lease",
        {"space_id": SPACE_B, "op": "lease_renew_decision",
         "payload": {"bot_id": "bot-a", "now_ms": 1, "lease": snapshot,
                     "fence": 1, "ttl_ms": 60000}},
        space_id=SPACE_B)["outcome"]
    assert outcome["allowed"] is False
    assert outcome["reason"] == "cross_space"


# ---------------------------------------------------------------- broker
def test_broker_host_command_cross_space_bot_denied_no_execution(
        two_spaces, tmp_path):
    """bot-a（绑 space-a）自报 space-b 执行：拒绝且零副作用。

    本批新面（broker 切 LocalEnvironment）小缺口根因修：执行面按
    服务端 bot 绑定核对自报 space，不一致 fail-closed。
    """
    from src.ai.host_command.local_executor import local_environment_executor
    from src.ai.host_command.models import HostCommandRequest

    marker = tmp_path / "pwned"
    req = HostCommandRequest(
        command=f"touch {marker}", actor="bot-a", bot_key="bot-a",
        space_id=two_spaces["b"], cwd=str(tmp_path))
    with pytest.raises(PermissionError, match="cross_space"):
        local_environment_executor(req)
    assert not marker.exists()
    # 缺 space 同样 fail-closed 零执行。
    req2 = HostCommandRequest(
        command=f"touch {marker}", actor="bot-a", bot_key="bot-a",
        space_id="", cwd=str(tmp_path))
    with pytest.raises(PermissionError, match="space_required"):
        local_environment_executor(req2)
    assert not marker.exists()
    # 正对照：本 Space 执行放行。
    ok = local_environment_executor(HostCommandRequest(
        command="echo hello-space", actor="bot-a", bot_key="bot-a",
        space_id=two_spaces["a"], cwd=str(tmp_path)))
    assert ok["returncode"] == 0 and "hello-space" in ok["stdout"]
    assert ok["space_id"] == two_spaces["a"]


# ---------------------------------------------------------------- approvals
@pytest.fixture()
def center_env(tmp_path, monkeypatch, two_spaces):
    """approvals-center 真实面：workflow 账 + PC 只读聚合，两 Space。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    import src.workflow.engine as engine_module
    import src.workflow.scheduler as scheduler_module
    import src.workflow.store as store_module
    from src.company_space import _reset_company_space_store
    from src.gateway.ai_management import GoalViewer
    from src.gateway.approvals_center import build_router as center_router
    from src.permission_center.service import PermissionCenterService
    from src.permission_center.store import PermissionCenterStore
    from src.workflow.engine import WorkflowRuntime

    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(
        "src.gateway.ai_management.default_account_id", lambda: "root")
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "pc.db")),
        agent_exists=lambda agent_id: True)
    holder = {"viewer": GoalViewer(principal="root", subtree=("root",),
                                   is_root=True)}
    app = FastAPI()
    app.include_router(center_router(
        lambda: holder["viewer"], rules_file=str(tmp_path / "rules.json"),
        pc_factory=lambda: svc))
    yield {"svc": svc, "holder": holder, "client": TestClient(app),
           "spaces": two_spaces,
           "wf": store_module.get_workflow_store()}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()
    _reset_company_space_store()


def _viewer(name, root=False):
    from src.gateway.ai_management import GoalViewer

    return GoalViewer(principal=name, subtree=(name,), is_root=root)


def _center_ids(client, origin=None):
    body = client.get("/v1/approvals-center").json()
    return [i["approval_id"] for g in body["groups"] for i in g["approvals"]
            if origin is None or i.get("origin") == origin]


def test_pc_aggregation_cross_space_and_generic_backfilled_not_deleted(
        center_env):
    svc, spaces = center_env["svc"], center_env["spaces"]
    bound_a = svc.create_approval_request(
        agent_id="bot-a", title="A单", category="tool", action="send",
        resource="vault/a", space_id=spaces["a"])
    bound_b = svc.create_approval_request(
        agent_id="bot-b", title="B单", category="tool", action="send",
        resource="vault/b", space_id=spaces["b"])
    generic = svc.create_approval_request(
        agent_id="bot-a", title="通用单", category="tool", action="send")
    client, holder = center_env["client"], center_env["holder"]
    # 通用单写回填 bot-a 的 space-a：alice 见 A 单+回填单；
    # bob 只见 B 单；mallory 零见（回填不泄漏给非成员）。
    assert generic["space_id"] == spaces["a"]
    holder["viewer"] = _viewer("alice")
    assert sorted(_center_ids(client, "permission_center")) == sorted(
        [bound_a["request_id"], generic["request_id"]])
    holder["viewer"] = _viewer("bob")
    assert _center_ids(client, "permission_center") == [bound_b["request_id"]]
    holder["viewer"] = _viewer("mallory")
    assert _center_ids(client, "permission_center") == []
    assert client.get(
        "/v1/approvals-center/summary").json()["pc_pending"] == 0
    # 中心不可决他 Space 单（只读聚合 409/404），PC 账零改动。
    holder["viewer"] = _viewer("alice")
    res = client.post(
        f"/v1/approvals-center/{bound_b['request_id']}/allow-once", json={})
    assert res.status_code in (404, 409)
    rows = {r["request_id"]: r["status"]
            for r in svc.list_approval_requests(status="pending")}
    assert rows == {bound_a["request_id"]: "pending",
                    bound_b["request_id"]: "pending",
                    generic["request_id"]: "pending"}  # 回填单未删未决


def test_gate_approval_cross_space_read_list_decide_denied(two_spaces,
                                                           tmp_path):
    """apr_* 闸门账：跨 Space get/list/decide 拒绝，单仍 pending。"""
    from src.ai.approval import ApprovalWorkflow

    wf = ApprovalWorkflow(
        audit_store=type("A", (), {"log_event": lambda self, **k: None})(),
        persist_path=str(tmp_path / "gate.db"))
    req = wf.submit(subject="s", action="send", requester="bot-a")
    assert req.space_id == two_spaces["a"]  # 服务端按 bot 绑定解析
    assert wf.get_request(req.id, space_id=two_spaces["b"]) is None
    assert wf.get_request(req.id, space_id=two_spaces["a"]) is not None
    # global_legacy 单：带 Space 作用域读永不匹配（默认不可见），不删。
    legacy = wf.submit(subject="old", action="send", requester="ghost")
    assert legacy.space_id is None
    assert wf.get_request(legacy.id, space_id=two_spaces["a"]) is None
    assert wf.get_request(legacy.id) is not None  # 数据仍在，未自动删


def test_workflow_approval_cross_space_member_gate(center_env):
    """owner=alice 但单属 space-b（alice 非成员）：列/决须拒绝。"""
    wf, spaces = center_env["wf"], center_env["spaces"]
    approval = wf.create_approval(
        run_id="", step_id="", node_id="", def_id="x", title="B单",
        operation="send", reason="r", approvers=["alice"],
        submitted_by="bot-b", owner_account_id="alice",
        timeout_seconds=3600,
        kind="tool", space_id=spaces["b"])
    aid = approval["approval_id"]
    center_env["holder"]["viewer"] = _viewer("alice")
    assert aid not in _center_ids(center_env["client"])
    res = center_env["client"].post(
        f"/v1/approvals-center/{aid}/deny", json={})
    assert res.status_code in (403, 404)
    assert wf.get_approval(aid)["status"] == "pending"
    # 计数不泄漏跨 Space 单存在；正对照：本 Space 单成员可见可决。
    summary = center_env["client"].get("/v1/approvals-center/summary").json()
    assert summary["pending"] == 0
    own = wf.create_approval(
        run_id="", step_id="", node_id="", def_id="x", title="A单",
        operation="send", reason="r", approvers=["alice"],
        submitted_by="bot-a", owner_account_id="alice",
        timeout_seconds=3600, kind="tool", space_id=spaces["a"])
    assert own["approval_id"] in _center_ids(center_env["client"])
    res = center_env["client"].post(
        f"/v1/approvals-center/{own['approval_id']}/deny", json={})
    assert res.status_code == 200
    assert wf.get_approval(own["approval_id"])["status"] == "rejected"
    assert wf.get_approval(aid)["status"] == "pending"


def test_pc_generic_approval_space_backfilled_on_write(center_env):
    row = center_env["svc"].create_approval_request(
        agent_id="bot-a", title="通用单", category="tool", action="send")
    assert row["space_id"] == center_env["spaces"]["a"]
    # 无绑定 agent 不伪造归属（global_legacy 标记保留、不删）；
    # 显式 "" 的 resource 绑单不改写（vault 全等匹配口径不变）。
    ghost = center_env["svc"].create_approval_request(
        agent_id="ghost", title="无主单", category="tool", action="send")
    assert ghost["space_id"] is None
    explicit = center_env["svc"].create_approval_request(
        agent_id="bot-a", title="全局绑单", category="tool", action="send",
        resource="vault/global", space_id="")
    assert explicit["space_id"] == ""


# ---------------------------------------------------------------- legacy
def test_global_legacy_overdue_invisible_never_deleted_rule():
    from src.common.global_legacy import legacy_visible

    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    fresh = (now - timedelta(days=29)).isoformat()
    overdue = (now - timedelta(days=31)).isoformat()
    assert legacy_visible("", fresh, now=now) is True
    assert legacy_visible("", overdue, now=now) is False  # 逾期默认不可见
    assert legacy_visible(None, overdue, now=now) is False
    # 已认领行恒可见（隔离另行判定）；规则本身不删数据（纯判定）。
    assert legacy_visible(SPACE_A, overdue, now=now) is True
