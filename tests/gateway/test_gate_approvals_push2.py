"""S3-2 PUSH2：试用期闸门审批（apr_*）的手机可批面。

覆盖：
1. 列表——当前账号待批 apr_* 含 Bot/动作摘要/风险级，字段与推送文案
   同源（approval_push.ai_approval_payload 同一组字段），深链 id 与
   端点 id 对应（deep_link == approval_push.approval_deep_link(id)）；
2. HTTP 批一件 → 走 ProbationGate.decide 唯一计数入口：达标计数 +1、
   待批消失、员工记录落盘；连续批满 5 件经 HTTP 触发升一级；
3. 驳回 → 按闸门既有口径处置（total_rejected +1、连续计数清零、
   workflow 不再 pending、列表消失）；
4. 重复处置 → 409；未知 id → 404；
5. 账号口径——他人账号不可见（列表为空、详情/处置 404）、可见但
   非归属（子树只读）→ 403；
6. 无员工记录承载的 apr_*（试跑放行式）→ 走 ApprovalWorkflow 既有
   决策函数，默认账号可见可批。

边界如实标注：ApprovalWorkflow 为进程内内存态（S3-4 收口），本组
测试与提交方同进程构造默认闸门单例，与生产口径一致。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.ai.probation as probation_module
from src.ai.approval import ApprovalWorkflow
from src.ai.employee_store import EmployeeStore
from src.ai.probation import (
    ProbationGate,
    new_probation_record,
    normalise_probation,
    probation_state,
)
from src.gateway.ai_management import GoalViewer, _as_viewer, default_account_id
from src.gateway.gate_approvals import build_router
from src.tasks import approval_push


class _RecordingAudit:
    def __init__(self) -> None:
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


class _FakeManager:
    """与 AIStateManager 同口径的最小名册面（真实 EmployeeStore 落盘）。"""

    def __init__(self, store: EmployeeStore) -> None:
        self._store_instance = store

    def _store(self) -> EmployeeStore:
        return self._store_instance

    def _employee_owner(self, emp) -> str:
        return str(getattr(emp, "owner_account_id", "") or "").strip() or default_account_id()

    def _employee_visible(self, emp, viewer) -> bool:
        real = _as_viewer(viewer)
        if real is None:
            return True
        return real.sees({"owner_account_id": self._employee_owner(emp)})

    def _employee_writable(self, emp, viewer) -> bool:
        real = _as_viewer(viewer)
        if real is None:
            return True
        return real.owns({"owner_account_id": self._employee_owner(emp)})

    def _visible_employee(self, name, viewer):
        emp = self._store().load(name)
        if emp is None or not self._employee_visible(emp, viewer):
            return None
        return emp

    def _save_employee(self, emp) -> None:
        self._store().save(emp)


OWNER = GoalViewer(principal="root", subtree=("root",), is_root=True)
OTHER = GoalViewer(principal="mallory", subtree=("mallory",), is_root=False)
SUBTREE_READER = GoalViewer(principal="boss", subtree=("boss", "root"), is_root=True)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(tmp_path / "data"))
    gate = ProbationGate(workflow=ApprovalWorkflow(audit_store=_RecordingAudit()))
    monkeypatch.setattr(probation_module, "_default_gate", gate)
    store = EmployeeStore(path=str(tmp_path / "employees.json"))
    manager = _FakeManager(store)
    holder = {"viewer": OWNER}
    app = FastAPI()
    app.include_router(
        build_router(
            viewer_dependency=lambda: holder["viewer"],
            manager_factory=lambda: manager,
        )
    )
    client = TestClient(app)
    return {
        "gate": gate,
        "store": store,
        "manager": manager,
        "holder": holder,
        "client": client,
    }


def _make_pending(env, bot: str = "bot-a", owner: str = "root") -> str:
    """真实派活路径同款：员工进试用期 → authorize 提交一条 apr_*。"""
    store = env["store"]
    emp = store.load(bot)
    if emp is None:
        emp = store.create_employee(
            name=bot,
            agent_count=1,
            enable_observability=False,
            owner_account_id=owner,
            probation=new_probation_record(),
        )
    record = normalise_probation(getattr(emp, "probation", None))
    verdict = env["gate"].authorize(
        record, bot, {"kind": "task_execute", "summary": "整理客户名单并发给客户"}
    )
    assert verdict["decision"] == "needs_approval"
    emp.probation = record
    store.save(emp)
    return verdict["approval_id"]


# ── 1. 列表：同源字段 + 深链对应 ─────────────────────────────


def test_list_shows_pending_with_push_same_source_fields(env):
    approval_id = _make_pending(env)
    assert approval_id.startswith("apr_")
    res = env["client"].get("/v1/gate-approvals")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["pending"] == 1
    item = body["approvals"][0]
    req = env["gate"].workflow.pending()[0]
    # 与推送文案同源字段：Bot / subject / action / risk_level 逐字一致
    assert item["id"] == approval_id
    assert item["bot"] == req.requester == "bot-a"
    assert item["subject"] == req.subject
    assert item["action"] == req.action
    assert item["risk_level"] == req.risk_level
    payload = approval_push.ai_approval_payload(req)
    assert req.subject in payload["title"]
    assert req.requester in payload["body"]
    # 深链 id 与端点 id 对应
    assert item["deep_link"] == payload["url"]
    assert item["deep_link"] == approval_push.approval_deep_link(approval_id)
    assert item["deep_link"] == f"/?approval={approval_id}"
    assert item["can_decide"] is True
    assert item["probation"]["state"] == "probation"
    assert item["probation"]["approved_streak"] == 0


def test_detail_endpoint_returns_same_item(env):
    approval_id = _make_pending(env)
    res = env["client"].get(f"/v1/gate-approvals/{approval_id}")
    assert res.status_code == 200, res.text
    assert res.json()["approval"]["id"] == approval_id


# ── 2. 批准：计数 +1、待批消失、落盘 ─────────────────────────


def test_approve_via_http_counts_and_clears_pending(env):
    approval_id = _make_pending(env)
    res = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["approval"]["status"] == "approved"
    assert body["probation"]["total_approved"] == 1
    assert body["probation"]["approved_streak"] == 1
    # 待批消失（列表 + workflow 双面）
    assert env["client"].get("/v1/gate-approvals").json()["pending"] == 0
    assert env["gate"].workflow.pending() == []
    assert env["gate"].workflow.status(approval_id) == "approved"
    # 落盘：重读员工记录，计数与闸门账一致
    emp = env["store"].load("bot-a")
    state = probation_state(emp)
    assert state["total_approved"] == 1
    assert state["approved_streak"] == 1
    assert state["pending_approvals"] == 0


def test_five_http_approvals_promote_one_level(env):
    last = None
    for _ in range(5):
        approval_id = _make_pending(env)
        last = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
        assert last.status_code == 200, last.text
    body = last.json()
    assert body["approval"]["promoted_to"] == "supervised"
    state = probation_state(env["store"].load("bot-a"))
    assert state["state"] == "supervised"
    assert state["total_approved"] == 5
    assert state["approved_streak"] == 0  # 升级后按既有口径重新计数


# ── 3. 驳回：既有口径（计数清零、pending 条目落 rejected） ──


def test_reject_via_http_resets_streak_and_clears_pending(env):
    first = _make_pending(env)
    ok = env["client"].post(f"/v1/gate-approvals/{first}/approve", json={})
    assert ok.status_code == 200
    second = _make_pending(env)
    res = env["client"].post(
        f"/v1/gate-approvals/{second}/reject", json={"reason": "先别发"}
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["approval"]["status"] == "rejected"
    assert body["probation"]["total_rejected"] == 1
    assert body["probation"]["approved_streak"] == 0  # 驳回清零连续计数
    assert env["client"].get("/v1/gate-approvals").json()["pending"] == 0
    assert env["gate"].workflow.status(second) == "rejected"
    emp = env["store"].load("bot-a")
    record = normalise_probation(emp.probation)
    assert record["pending"][second]["status"] == "rejected"
    assert record["total_approved"] == 1  # 总量计数不清（既有口径）


# ── 4. 重复处置 409 / 未知 404 ───────────────────────────────


def test_repeat_decision_returns_409(env):
    approval_id = _make_pending(env)
    first = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
    assert first.status_code == 200
    again = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
    assert again.status_code == 409, again.text
    assert again.json()["detail"]["code"] == "approval_already_decided"
    flip = env["client"].post(f"/v1/gate-approvals/{approval_id}/reject", json={})
    assert flip.status_code == 409
    # 计数没有被重复处置污染
    state = probation_state(env["store"].load("bot-a"))
    assert state["total_approved"] == 1
    assert state["total_rejected"] == 0


def test_unknown_id_returns_404(env):
    res = env["client"].post("/v1/gate-approvals/apr_000000000000/approve", json={})
    assert res.status_code == 404, res.text
    got = env["client"].get("/v1/gate-approvals/apr_000000000000")
    assert got.status_code == 404


# ── 5. 账号口径：他人不可见不可批、只读子树 403 ─────────────


def test_other_account_cannot_see_or_decide(env):
    approval_id = _make_pending(env)
    env["holder"]["viewer"] = OTHER
    assert env["client"].get("/v1/gate-approvals").json()["pending"] == 0
    got = env["client"].get(f"/v1/gate-approvals/{approval_id}")
    assert got.status_code == 404, got.text
    res = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
    assert res.status_code == 404, res.text
    # 审批毫发无损，仍在待批
    assert env["gate"].workflow.status(approval_id) == "pending"
    state = probation_state(env["store"].load("bot-a"))
    assert state["total_approved"] == 0


def test_subtree_reader_can_see_but_not_decide(env):
    approval_id = _make_pending(env)
    env["holder"]["viewer"] = SUBTREE_READER
    listing = env["client"].get("/v1/gate-approvals").json()
    assert listing["pending"] == 1
    assert listing["approvals"][0]["can_decide"] is False
    res = env["client"].post(f"/v1/gate-approvals/{approval_id}/approve", json={})
    assert res.status_code == 403, res.text
    assert env["gate"].workflow.status(approval_id) == "pending"


# ── 6. 无员工记录承载：走 ApprovalWorkflow 既有决策函数 ─────


def test_orphan_apr_decided_via_workflow_function(env):
    default_id = default_account_id()
    env["holder"]["viewer"] = GoalViewer(
        principal=default_id, subtree=(default_id,), standalone=True
    )
    req = env["gate"].workflow.submit(
        subject="试跑放行：bot-trial",
        action="trial_promotion:run-1",
        requester="bot-trial",
        risk_level="HIGH",
    )
    listing = env["client"].get("/v1/gate-approvals").json()
    assert [a["id"] for a in listing["approvals"]] == [req.id]
    res = env["client"].post(f"/v1/gate-approvals/{req.id}/approve", json={})
    assert res.status_code == 200, res.text
    assert res.json()["approval"]["status"] == "approved"
    assert res.json()["probation"] is None
    assert env["gate"].workflow.status(req.id) == "approved"
