"""S3-1 Bot 试用期 + 试跑区测试。

覆盖定版口径：
- 新建 Bot（员工 + 工作台）默认进试用期；存量记录不追溯（promoted）；
- 试用期动作无审批不执行；高危动作试用期不可用；
- 达标逐级放权（连续 5 件通过升一级，驳回清零连续计数）；
- 机主手动转正/打回；
- 派活闸门 check_dispatch：无凭单拦、凭已批准单放行一次；
- 试跑与正式数据隔离；报告产出与预估花费并排；
- 放行后转正式、驳回不转。
"""

from __future__ import annotations

import json

import pytest

from src.ai.approval import ApprovalWorkflow
from src.ai.employee_store import EmployeeStore
from src.ai.probation import (
    ProbationGate,
    required_streak,
    check_dispatch,
    new_probation_record,
    probation_state,
)
from src.ai.trial_zone import TrialZone
from src.workbench.store import WorkbenchStore


class _AuditStub:
    """ApprovalWorkflow 的审计注入点：记录事件，不碰真实审计链。"""

    def __init__(self) -> None:
        self.events = []

    def log_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture()
def gate() -> ProbationGate:
    return ProbationGate(workflow=ApprovalWorkflow(audit_store=_AuditStub()))


def _approve_n(gate: ProbationGate, record: dict, bot: str, n: int) -> None:
    for _ in range(n):
        verdict = gate.authorize(record, bot, {"kind": "tool_call", "summary": "干活"})
        assert verdict["decision"] == "needs_approval"
        view = gate.decide(record, verdict["approval_id"], "owner", True)
        assert view["ok"]


# ─── 新建默认试用期 / 存量不追溯 ────────────────────────────────


def test_new_employee_defaults_to_probation(tmp_path):
    store = EmployeeStore(path=str(tmp_path / "employees.json"))
    emp = store.create_employee("new-bot", agent_count=1, enable_observability=False)
    state = probation_state(emp)
    assert state["state"] == "probation"
    assert state["level"] == 0
    assert state["approved_streak"] == 0
    # 落盘后读回仍是试用期（记录随 Bot 本体持久化）。
    loaded = store.load("new-bot")
    assert probation_state(loaded)["state"] == "probation"
    # 再次 create 同名（走 load 分支）不重置试用期记录。
    again = store.create_employee("new-bot", agent_count=1, enable_observability=False)
    assert probation_state(again)["state"] == "probation"


def test_legacy_employee_without_field_is_promoted(tmp_path):
    path = tmp_path / "employees.json"
    legacy = {
        "version": 1,
        "employees": {
            "old-bot": {
                "name": "old-bot",
                "agent_count": 1,
                "agent_types": ["general"],
                "agents": [],
                "tasks": [],
            }
        },
    }
    path.write_text(json.dumps(legacy), encoding="utf-8")
    store = EmployeeStore(path=str(path))
    emp = store.load("old-bot")
    state = probation_state(emp)
    assert state["state"] == "promoted"
    assert state["origin"] == "legacy"
    # 名字查询面：未知 Bot 同样按存量 promoted，不臆造试用期。
    assert probation_state("never-existed-bot")["state"] == "promoted"


def test_new_workbench_bot_defaults_to_probation(tmp_path):
    store = WorkbenchStore(db_path=str(tmp_path / "workbench.db"))
    bot = store.create_bot("owner-1", {"name": "台前 Bot"})
    assert bot["probation"]["state"] == "probation"
    view = probation_state(bot)
    assert view["state"] == "probation"
    assert view["bot"] == bot["id"]


# ─── 件件必审 / 无审批不执行 / 高危不可用 ───────────────────────


def test_probation_action_without_approval_never_executes(gate):
    record = new_probation_record()
    ran = []
    verdict = gate.run_action(
        record, "bot-a", {"kind": "tool_call", "summary": "写文件"},
        lambda: ran.append(1),
    )
    assert verdict["decision"] == "needs_approval"
    assert verdict["executed"] is False
    assert ran == []
    # 待审状态下凭单执行也被拒。
    out = gate.execute_approved(record, verdict["approval_id"], lambda: ran.append(1))
    assert out["executed"] is False
    assert ran == []
    # 驳回后更不能执行。
    gate.decide(record, verdict["approval_id"], "owner", False, "先别")
    out = gate.execute_approved(record, verdict["approval_id"], lambda: ran.append(1))
    assert out["executed"] is False
    assert ran == []


def test_probation_approved_action_executes_exactly_once(gate):
    record = new_probation_record()
    verdict = gate.authorize(record, "bot-a", {"kind": "tool_call", "summary": "查资料"})
    gate.decide(record, verdict["approval_id"], "owner", True)
    ran = []
    out = gate.execute_approved(record, verdict["approval_id"], lambda: ran.append(1) or "done")
    assert out["executed"] is True
    assert out["result"] == "done"
    # 同一批准不能执行第二次。
    out2 = gate.execute_approved(record, verdict["approval_id"], lambda: ran.append(1))
    assert out2["executed"] is False
    assert ran == [1]


def test_probation_high_risk_tool_unavailable(gate):
    record = new_probation_record()
    ran = []
    verdict = gate.run_action(
        record, "bot-a", {"kind": "send_external", "summary": "对外发送"},
        lambda: ran.append(1),
    )
    assert verdict["decision"] == "deny"
    assert verdict["executed"] is False
    assert ran == []
    # risk 字段标高危同样不可用。
    verdict2 = gate.authorize(record, "bot-a", {"kind": "tool_call", "risk": "critical"})
    assert verdict2["decision"] == "deny"


# ─── 达标逐级放权 ───────────────────────────────────────────────


def test_promotion_ladder_and_rejection_reset(gate):
    record = new_probation_record()
    # 连续通过 required_streak() 件 → 升 supervised。
    _approve_n(gate, record, "bot-a", required_streak())
    state = probation_state({"probation": record})
    assert state["state"] == "supervised"
    assert state["level"] == 1
    assert state["approved_streak"] == 0  # 升级后重新计数
    # supervised：普通动作免审（不产生审批件），高危仍必审——L1 的
    # 达标计数只能由高危动作的审批通过积累，这正是"仅高危必审"口径。
    assert gate.authorize(record, "bot-a", {"kind": "tool_call"})["decision"] == "allow"
    high = gate.authorize(record, "bot-a", {"kind": "delete_file"})
    assert high["decision"] == "needs_approval"
    # 驳回把连续计数清零：先通过 2 件，再驳 1 件，再通过 4 件仍不升级。
    gate.decide(record, high["approval_id"], "owner", True)
    _approve_n_high(gate, record, 1)
    bad = gate.authorize(record, "bot-a", {"kind": "delete_file"})
    gate.decide(record, bad["approval_id"], "owner", False)
    assert probation_state({"probation": record})["approved_streak"] == 0
    _approve_n_high(gate, record, required_streak() - 1)
    state = probation_state({"probation": record})
    assert state["state"] == "supervised"  # 还差 1 件
    last = gate.authorize(record, "bot-a", {"kind": "delete_file"})
    gate.decide(record, last["approval_id"], "owner", True)
    state = probation_state({"probation": record})
    assert state["state"] == "promoted"
    assert state["level"] == 2
    assert state["total_rejected"] == 1
    # promoted：高危也免试用期审批（其余既有闸门不在本模块范围）。
    assert gate.authorize(record, "bot-a", {"kind": "delete_file"})["decision"] == "allow"


def _approve_n_high(gate: ProbationGate, record: dict, n: int) -> None:
    for _ in range(n):
        verdict = gate.authorize(record, "bot-a", {"kind": "delete_file"})
        assert verdict["decision"] == "needs_approval"
        gate.decide(record, verdict["approval_id"], "owner", True)


def test_manual_promote_and_demote(gate):
    record = new_probation_record()
    view = gate.set_state(record, "promoted", by="owner", reason="试跑表现好")
    assert view["state"] == "promoted"
    view = gate.set_state(record, "probation", by="owner", reason="出过一次错")
    assert view["state"] == "probation"
    assert view["approved_streak"] == 0
    events = [h["event"] for h in record["history"]]
    assert events.count("manual_state_change") == 2


# ─── 派活闸门 ───────────────────────────────────────────────────


def test_check_dispatch_blocks_then_allows_once(monkeypatch):
    import src.ai.probation as probation_module

    fresh_gate = ProbationGate(workflow=ApprovalWorkflow(audit_store=_AuditStub()))
    monkeypatch.setattr(probation_module, "_default_gate", fresh_gate)
    record = new_probation_record()
    verdict = check_dispatch(record, "bot-a")
    assert verdict["allowed"] is False
    assert verdict["approval_id"]
    # 机主通过闸门批准这条派活审批（计数入口在 gate.decide）。
    fresh_gate.decide(record, verdict["approval_id"], "owner", True)
    ok = check_dispatch(record, "bot-a", approval_id=verdict["approval_id"])
    assert ok["allowed"] is True
    # 凭单只能用一次。
    again = check_dispatch(record, "bot-a", approval_id=verdict["approval_id"])
    assert again["allowed"] is False
    # 存量（无记录）与 promoted 直接放行。
    assert check_dispatch(None, "old-bot")["allowed"] is True


# ─── 试跑区 ─────────────────────────────────────────────────────


def _trial_zone(tmp_path) -> tuple[TrialZone, EmployeeStore]:
    formal = EmployeeStore(path=str(tmp_path / "formal" / "employees.json"))
    zone = TrialZone(root=tmp_path / "trial_zone", formal_store=formal)
    return zone, formal


def test_trial_run_isolated_and_report_has_cost(tmp_path):
    zone, formal = _trial_zone(tmp_path)
    formal.create_employee("formal-bot", agent_count=1, enable_observability=False)
    formal_bytes_before = (tmp_path / "formal" / "employees.json").read_bytes()

    def executor(ctx):
        # 试跑只写试跑工作目录与试跑员工库。
        (ctx["workdir"] / "output.txt").write_text("简报草稿", encoding="utf-8")
        ctx["store"].create_employee(
            "trial-helper", agent_count=1, enable_observability=False
        )
        return {
            "output": "简报草稿已生成",
            "usage": {"model": "no-such-model-xyz", "tokens_in": 100, "tokens_out": 50, "calls": 1},
        }

    report = zone.run_trial("trial-bot", "晨间简报", executor)
    assert report["status"] == "completed"
    assert report["output"] == "简报草稿已生成"
    # 预估花费与产出并排，且同账本口径：未定价模型 complete=False，不记假 0 元结论。
    assert report["estimated_cost"]["complete"] is False
    assert report["estimated_cost"]["unknown_calls"] == 1
    # 隔离：正式库字节不变、正式名册没有试跑 Bot、产出只在试跑目录。
    assert (tmp_path / "formal" / "employees.json").read_bytes() == formal_bytes_before
    assert formal.load("trial-bot") is None
    assert formal.load("trial-helper") is None
    run_dir = zone.run_dir("trial-bot", report["run_id"])
    assert (run_dir / "work" / "output.txt").is_file()
    assert not (tmp_path / "formal" / "output.txt").exists()


def test_trial_promotion_rejected_stays_trial(tmp_path):
    zone, formal = _trial_zone(tmp_path)
    report = zone.run_trial("trial-bot", "例程", lambda ctx: {"output": "ok"})
    req = zone.request_promotion("trial-bot", report["run_id"])
    assert req["ok"] and req["approval_id"]
    out = zone.decide_promotion("trial-bot", report["run_id"], "owner", approved=False)
    assert out["ok"] and out["promoted"] is False
    assert formal.load("trial-bot") is None
    saved = zone.get_report("trial-bot", report["run_id"])
    assert saved["promotion_status"] == "rejected"


def test_trial_promotion_approved_goes_formal(tmp_path):
    zone, formal = _trial_zone(tmp_path)
    report = zone.run_trial("trial-bot", "例程", lambda ctx: {"output": "ok"})
    zone.request_promotion("trial-bot", report["run_id"])
    out = zone.decide_promotion("trial-bot", report["run_id"], "owner", approved=True)
    assert out["ok"] and out["promoted"] is True
    emp = formal.load("trial-bot")
    assert emp is not None
    state = probation_state(emp)
    assert state["state"] == "promoted"
    assert state["origin"] == "trial_promotion"
    saved = zone.get_report("trial-bot", report["run_id"])
    assert saved["promotion_status"] == "promoted"


def test_workbench_probation_roundtrip_via_setter(tmp_path):
    store = WorkbenchStore(db_path=str(tmp_path / "workbench.db"))
    bot = store.create_bot("owner-1", {"name": "Bot"})
    record = dict(bot["probation"])
    record["state"] = "promoted"
    updated = store.set_bot_probation(["owner-1"], bot["id"], record)
    assert updated["probation"]["state"] == "promoted"
    # 不可见范围写不进去（与 update_bot 同口径返回 None）。
    assert store.set_bot_probation(["someone-else"], bot["id"], record) is None
