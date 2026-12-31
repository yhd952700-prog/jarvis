"""员工任务市场（2026-12-19）：认领/自动派工/信誉差分与负测。

- 信誉只从 task_ledger 既有 completed/failed/review_verdict 投影，
  judge_rate Beta 后验判定（小样本 insufficient，不误判）；
- 认领原子：并发只有一个成功，自认领冲突 409，跨 Space 中性 404，
  human_hold 不可认领（审批边界不绕过）；
- 自动派工经 TeamOrchestrator.plan：技能/岗位匹配 + 信誉 + 负载；
- API GET /v1/team/market、POST claim/auto-assign 真接。
"""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

from src.ai.orchestration import select_assignments
from src.ai.goal_task_graph import TaskNode
from src.common.rate_judgement import judge_rate
from src.gateway.task_ledger import LedgerError, TaskLedger
from src.workbench.store import _reset_workbench_store

def _seed(ledger, goal_id, state, *, bot="", space="", owner="boss"):
    entry = {
        "goal_id": goal_id, "state": state,
        "natural_language": f"任务 {goal_id}", "owner_account_id": owner,
        "created_at": 1000.0, "tasks": [],
    }
    if bot:
        entry["assigned_employee_id"] = bot
        entry["assigned_employee"] = bot
    if space:
        entry["space_id"] = space
    ledger.sync_goal(entry)


@pytest.fixture
def ledger(tmp_path):
    return TaskLedger(str(tmp_path / "ledger.db"))


# ── 信誉投影 ──────────────────────────────────────────────────

def test_reputation_projection_counts_and_review(ledger):
    for i in range(3):
        _seed(ledger, f"done{i}", "completed", bot="bot-a")
    _seed(ledger, "fail0", "failed", bot="bot-a")
    _seed(ledger, "run0", "running", bot="bot-a")
    _seed(ledger, "rev0", "reviewing", bot="bot-a", space="space-1")
    # 独立审查门：审查者 bot-b 非执行者 bot-a，且为同 Space 成员。
    ledger.record_review_verdict(
        "rev0", space_id="space-1", verdict="fail", detail={},
        reviewers=["bot-b"], member_check=lambda _s, _r: True)
    proj = ledger.reputation_projection(assignee_ids=["bot-a", "bot-b"])
    a = proj["bot-a"]
    assert a["completed"] == 3 and a["failed"] == 1
    assert a["review_fail"] == 1 and a["review_pass"] == 0
    # successes=completed；trials 含 review_fail（额外失败尝试），
    # review_pass 不重复计数（pass 即 completed）。
    assert a["successes"] == 3 and a["trials"] == 5
    assert a["current_load"] == 2  # running + 审查打回的 running
    assert "bot-b" not in proj


def test_reputation_small_sample_not_misjudged(ledger):
    # 2/3 成功裸率 67% 不得判 improved：后验收缩 + insufficient。
    for i in range(2):
        _seed(ledger, f"s{i}", "completed", bot="rookie")
    _seed(ledger, "f0", "failed", bot="rookie")
    for i in range(45):
        _seed(ledger, f"v{i}", "completed", bot="veteran")
    for i in range(5):
        _seed(ledger, f"vf{i}", "failed", bot="veteran")
    proj = ledger.reputation_projection()
    rookie = judge_rate(proj["rookie"]["successes"],
                        proj["rookie"]["trials"], 0.5)
    veteran = judge_rate(proj["veteran"]["successes"],
                         proj["veteran"]["trials"], 0.5)
    assert rookie["verdict"] == "insufficient"
    assert veteran["verdict"] == "improved"
    assert veteran["posterior_mean"] > rookie["posterior_mean"]


def test_reputation_space_scoped(ledger):
    _seed(ledger, "a1", "completed", bot="bot-a", space="space-1")
    _seed(ledger, "a2", "completed", bot="bot-a", space="space-2")
    proj = ledger.reputation_projection(space_id="space-1")
    assert proj["bot-a"]["completed"] == 1


# ── 原子认领 ──────────────────────────────────────────────────

def test_claim_success_and_self_conflict(ledger):
    _seed(ledger, "open1", "created")
    task = ledger.claim_task("open1", assignee_id="bot-a",
                             assignee_name="甲", actor="boss")
    assert task["status"] == "pending"
    assert task["assignee"]["id"] == "bot-a"
    runs = ledger.list_runs("open1")
    assert any(r["event"] == "task_claimed" for r in runs)
    with pytest.raises(LedgerError) as exc:
        ledger.claim_task("open1", assignee_id="bot-a", actor="boss")
    assert exc.value.status_code == 409
    assert exc.value.code == "task_already_claimed_by_self"
    with pytest.raises(LedgerError) as exc:
        ledger.claim_task("open1", assignee_id="bot-b", actor="boss")
    assert exc.value.status_code == 409


def test_claim_cross_space_neutral_404(ledger):
    _seed(ledger, "open2", "created", space="space-1")
    with pytest.raises(LedgerError) as exc:
        ledger.claim_task("open2", assignee_id="bot-x",
                          claimant_space_id="space-2", actor="boss")
    assert exc.value.status_code == 404  # 与不存在同形
    assert ledger.get_task("open2")["status"] == "pending_assignment"
    task = ledger.claim_task("open2", assignee_id="bot-a",
                             claimant_space_id="space-1", actor="boss")
    assert task["space_id"] == "space-1"


def test_claim_human_hold_refused(ledger):
    _seed(ledger, "held", "created")
    ledger.takeover("held", principal="boss")
    # takeover 后 pending+human_hold；再造 pending_assignment+hold：
    _seed(ledger, "held2", "created")
    with ledger._tx() as conn:
        conn.execute("UPDATE tasks SET human_hold=1 WHERE task_id='held2'")
    with pytest.raises(LedgerError) as exc:
        ledger.claim_task("held2", assignee_id="bot-a", actor="boss")
    assert exc.value.status_code == 409
    assert exc.value.code == "task_human_hold"


def test_concurrent_claim_only_one_wins(ledger):
    _seed(ledger, "race", "created")
    results = []

    def _try(bot):
        try:
            ledger.claim_task("race", assignee_id=bot, actor="boss")
            results.append(("ok", bot))
        except LedgerError as exc:
            results.append((exc.status_code, bot))

    threads = [threading.Thread(target=_try, args=(f"bot-{i}",))
               for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert [r for r in results if r[0] == "ok"].__len__() == 1
    assert ledger.get_task("race")["assignee"]["id"] == \
        [r[1] for r in results if r[0] == "ok"][0]


# ── 选人：技能/信誉/负载 ──────────────────────────────────────

def _node(task_id="t1", task_type="general", skill=""):
    return TaskNode(id=task_id, description="活", task_type=task_type,
                    metadata={"required_skill": skill} if skill else {})


def test_select_load_balance_equal_reputation():
    members = [
        {"id": "busy", "job": "", "order_index": 0,
         "reputation_posterior": 0.5, "current_load": 3},
        {"id": "free", "job": "", "order_index": 1,
         "reputation_posterior": 0.5, "current_load": 0},
    ]
    assert select_assignments([_node()], members)["t1"] == "free"


def test_select_reputation_beats_small_load_diff():
    members = [
        {"id": "veteran", "job": "", "order_index": 0,
         "reputation_posterior": 0.9, "current_load": 1},
        {"id": "rookie", "job": "", "order_index": 1,
         "reputation_posterior": 0.5, "current_load": 0},
    ]
    assert select_assignments([_node()], members)["t1"] == "veteran"


def test_select_skill_match_first():
    members = [
        {"id": "plain", "job": "助理", "order_index": 0,
         "reputation_posterior": 0.95, "current_load": 0},
        {"id": "skilled", "job": "数据分析", "order_index": 1,
         "reputation_posterior": 0.5, "current_load": 0},
    ]
    picked = select_assignments(
        [_node(task_type="data", skill="数据分析")], members)
    assert picked["t1"] == "skilled"


def test_select_batch_spreads_load():
    members = [{"id": f"m{i}", "job": "", "order_index": i}
               for i in range(2)]
    nodes = [_node(f"t{i}") for i in range(4)]
    picked = select_assignments(nodes, members)
    assert sorted(picked.values()) == ["m0", "m0", "m1", "m1"]


# ── API 真接（真 router + 真台账 + 真 workbench store；账号上下文
# 注入 root，main 已挂载 team router 见 gateway/main.py）──────────

@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
        "JARVIS_TASK_LEDGER_DB": str(tmp_path / "ledger.db"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    from src.gateway.task_ledger import reset_task_ledger_instances
    _reset_workbench_store()
    reset_task_ledger_instances()
    yield values
    _reset_workbench_store()
    reset_task_ledger_instances()


@pytest.fixture
def client(env):
    from types import SimpleNamespace

    from fastapi import FastAPI

    from src.gateway.account_context import (
        require_account_principal, require_write_account_principal)
    from src.gateway.team import router

    app = FastAPI()
    app.include_router(router)
    ctx = SimpleNamespace(principal="boss", subtree=("boss",),
                          is_root=True)
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = \
        lambda: ctx
    with TestClient(app) as test_client:
        yield test_client


def test_market_api_claim_and_auto_assign(client, env):
    from src.gateway.task_ledger import get_task_ledger
    from src.workbench.store import get_workbench_store

    store = get_workbench_store()
    bots = {}
    for name, job in (("调研员", "市场调研"), ("助理", "执行助理")):
        bots[name] = store.create_bot(
            "boss", {"name": name, "job": job})["id"]
    ledger = get_task_ledger()
    _seed(ledger, "open-a", "created")
    _seed(ledger, "open-b", "created")

    r = client.get("/v1/team/market")
    assert r.status_code == 200, r.text
    body = r.json()
    assert {t["task_id"] for t in body["open_tasks"]} == {"open-a", "open-b"}
    member_ids = {m["id"] for m in body["members"]}
    assert bots["调研员"] in member_ids and bots["助理"] in member_ids
    for m in body["members"]:
        assert m["reputation"]["judgement"]["verdict"] == "insufficient"

    r = client.post("/v1/team/market/claim", json={
        "task_id": "open-a", "bot_id": bots["助理"]})
    assert r.status_code == 200, r.text
    assert r.json()["task"]["assignee"]["id"] == bots["助理"]

    # 自认领冲突经 API 也是 409。
    r = client.post("/v1/team/market/claim", json={
        "task_id": "open-a", "bot_id": bots["助理"]})
    assert r.status_code == 409, r.text

    # 自动派工：research 岗位直配调研员（助理已有 1 件负载亦然）。
    r = client.post("/v1/team/market/auto-assign", json={
        "task_id": "open-b", "task_type": "research"})
    assert r.status_code == 200, r.text
    assert r.json()["assignee"]["id"] == bots["调研员"]
    assert r.json()["select_reason"]

    # 不存在的任务中性 404。
    r = client.post("/v1/team/market/claim", json={
        "task_id": "nope", "bot_id": bots["助理"]})
    assert r.status_code == 404
