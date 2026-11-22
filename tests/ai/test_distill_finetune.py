"""S3-4 蒸馏二期测试：导出/通道护栏/考试门/上岗/Failover/节省验账。

红线断言：
- 导出只含公开/内部级且已脱敏；哨兵不出现在 JSONL；考试集与训练集隔离。
- 真通道（DeepSeek 无微调 / OpenAI 不可用）提交一律拒绝，不产生 job。
- 估算超 US$50 拒绝；桩通道默认拒绝，显式离线才放行且带 stub 标记。
- 未过考试门的学生不许登记；过门才登记且带 route_grade:light 标签。
- 学生失败由既有 FailoverProvider 自动升级老师。
"""

from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import distill as d
from src.ai import distill_finetune as ft

SENTINEL = "sk-SENTINELKEY-9f8e7d6c5b4a"


@pytest.fixture()
def store(tmp_path):
    s = d.ExampleStore(db_path=str(tmp_path / "distill.db"))
    for i in range(10):
        d.ingest_example(
            s, question=f"问题{i} 简报要点", answer=f"结论{i}：要点{i}明确，依据{i}充分。",
            classification="internal", category="briefing", teacher="teacher-deepseek",
        )
    yield s
    s.close()


# ── 导出 ─────────────────────────────────────────────────────────


def test_export_snapshot_version_hash_count(store):
    snap = ft.export_dataset(store)
    assert snap["count"] == 10
    assert snap["version"].startswith("ds-")
    assert len(snap["sha256"]) == 64
    lines = snap["jsonl"].strip().splitlines()
    assert len(lines) == 10
    first = json.loads(lines[0])
    assert first["messages"][0]["role"] == "user"
    # 同数据再导出 → 同版本同哈希（可回溯）
    assert ft.export_dataset(store)["sha256"] == snap["sha256"]


def test_export_redline_sentinel_and_levels(store):
    d.ingest_example(store, question=f"key {SENTINEL}", answer="带密钥的回答",
                      classification="internal")
    snap = ft.export_dataset(store)
    assert SENTINEL not in snap["jsonl"]
    # 入库时已脱敏的条目导出再扫描不应命中；若命中会被剔除计数
    assert snap["skipped_still_dirty_after_rescan"] == 0
    for line in snap["jsonl"].strip().splitlines():
        meta = json.loads(line)["metadata"]
        assert meta["classification"] in ("public", "internal")


def test_split_heldout_isolated_from_export(store):
    split = ft.split_train_heldout(store)
    train_ids = {ex["example_id"] for ex in split["train"]}
    held_ids = {ex["example_id"] for ex in split["heldout"]}
    assert train_ids.isdisjoint(held_ids)
    assert held_ids  # 10 条每 5 抽 1 → 有留出
    snap = ft.export_dataset(store, exclude_ids=list(held_ids))
    assert snap["count"] == len(train_ids)
    assert snap["skipped_excluded_heldout"] == len(held_ids)
    exported_ids = {
        json.loads(line)["metadata"]["example_id"]
        for line in snap["jsonl"].strip().splitlines()
    }
    assert exported_ids.isdisjoint(held_ids)


# ── 通道核实与费用护栏 ───────────────────────────────────────────


def test_channel_verifications_recorded():
    assert ft.CHANNEL_VERIFICATIONS["deepseek"]["finetuning_offered"] is False
    assert ft.CHANNEL_VERIFICATIONS["deepseek"]["checked_on"] == "2026-11-22"
    assert "platform.deepseek.com" in ft.CHANNEL_VERIFICATIONS["deepseek"]["official_url"]
    assert ft.CHANNEL_VERIFICATIONS["openai"]["available_to_us"] is False


def test_real_channels_refused_no_job_created(store, tmp_path):
    snap = ft.export_dataset(store)
    jobs = ft.FineTuneJobStore(db_path=str(tmp_path / "ft.db"))
    service = ft.FineTuneService(store=jobs)
    for channel in (ft.DeepSeekChannel(), ft.OpenAIChannel()):
        out = service.submit_job(channel, snap, base_model="x")
        assert out["submitted"] is False
        assert out["status"] == "awaiting_paid_channel"
        assert out["reason"]  # 人话原因
    assert jobs.list_jobs() == []  # 没有虚构的 job
    jobs.close()


def test_stub_channel_refused_by_default(store):
    snap = ft.export_dataset(store)
    out = ft.FineTuneService().submit_job(ft.StubChannel(), snap)
    assert out["submitted"] is False
    assert out["status"] == "refused_stub"


def test_over_budget_refused(store):
    class PriceyChannel(ft.StubChannel):
        name = "stub-pricey"

        def price_per_1k_tokens(self):
            return 1000.0  # $1000/1k tokens → 必然超 $50

    snap = ft.export_dataset(store)
    out = ft.FineTuneService().submit_job(
        PriceyChannel(), snap, allow_stub=True
    )
    assert out["submitted"] is False
    assert out["status"] == "refused_over_budget"
    assert out["estimated_cost_usd"] > ft.MAX_TRAINING_COST_USD == 50.0


def test_stub_flow_end_to_end_marked_stub(store, tmp_path):
    snap = ft.export_dataset(store)
    jobs = ft.FineTuneJobStore(db_path=str(tmp_path / "ft.db"))
    service = ft.FineTuneService(store=jobs)
    channel = ft.StubChannel()
    out = service.submit_job(channel, snap, base_model="stub-base", allow_stub=True)
    assert out["submitted"] is True
    job = out["job"]
    assert job["job_id"].startswith("stub-job-")
    assert job["is_stub"] is True
    polled = service.poll_job(channel, job["job_id"])
    assert polled["status"] == "succeeded"
    assert polled["output_model"].startswith("stub-student-")
    assert jobs.get(job["job_id"])["output_model"].startswith("stub-student-")
    jobs.close()


# ── 考试门 ───────────────────────────────────────────────────────


def _exam_items(store):
    split = ft.split_train_heldout(store)
    return ft.exam_items_from_heldout(split["heldout"])


def _runner(mapping):
    def fn(question: str) -> str:
        for key, answer in mapping.items():
            if key in question:
                return answer
        return "不知道"

    return fn


def test_evaluator_not_implemented_without_runners(store):
    out = d.DistillEvaluator().evaluate(store)
    assert out["status"] == "not_implemented"
    assert out["passed"] is False


def test_exam_gate_pass_and_fail(store):
    items = _exam_items(store)
    assert items
    good = _runner({})  # placeholder replaced below

    def student_fn(q):
        # 按题面编号回出含要点的答案
        for item in items:
            if item["question"] == q:
                return " ".join(item["expected_keywords"])
        return ""

    def teacher_fn(q):
        return student_fn(q)

    report = d.DistillEvaluator().evaluate(
        store, exam_items=items, student_fn=student_fn, teacher_fn=teacher_fn,
        student_cost_per_item=0.001, teacher_cost_per_item=0.01,
    )
    assert report["status"] == "evaluated"
    assert report["student_pass_rate"] == 1.0
    assert report["passed"] is True

    bad = d.DistillEvaluator().evaluate(
        store, exam_items=items, student_fn=lambda q: "不知道",
        teacher_fn=teacher_fn, student_cost_per_item=0.001,
        teacher_cost_per_item=0.01,
    )
    assert bad["passed"] is False
    assert bad["student_pass_rate"] == 0.0

    pricey = d.DistillEvaluator().evaluate(
        store, exam_items=items, student_fn=student_fn, teacher_fn=teacher_fn,
        student_cost_per_item=0.02, teacher_cost_per_item=0.01,
    )
    assert pricey["passed"] is False  # 学生不比老师便宜也不许上岗
    assert pricey["student_cheaper"] is False


def test_register_student_requires_exam_pass(store, tmp_path):
    from src.models.registry import ModelRegistry

    registry = ModelRegistry(
        storage_path=str(tmp_path / "reg.json"),
        pricing_path=str(tmp_path / "no-pricing.json"),
    )
    snap = ft.export_dataset(store)
    refused = ft.register_student(
        registry, output_model="student-x",
        exam_report={"passed": False, "status": "evaluated"},
        dataset_snapshot=snap,
    )
    assert refused["registered"] is False
    assert registry.get_model_by_name("student-x") == []

    ok = ft.register_student(
        registry, output_model="student-x",
        exam_report={"passed": True, "student_pass_rate": 0.9, "teacher_pass_rate": 1.0},
        dataset_snapshot=snap, is_stub=True,
    )
    assert ok["registered"] is True
    models = registry.get_model_by_name("student-x")
    assert len(models) == 1
    assert "route_grade:light" in models[0].tags
    assert "stub" in models[0].tags
    assert models[0].training_data_hash == snap["sha256"]


# ── 上岗接线：Failover 升级 + 节省验账 ───────────────────────────


def test_student_failure_failovers_to_teacher():
    from src.ai.providers import BaseProvider, ProviderCapabilities

    class FailingStudent(BaseProvider):
        def __init__(self):
            super().__init__("student", "stub-student-1", None)
            self._capabilities = ProviderCapabilities()

        def chat(self, messages, **kwargs):
            raise RuntimeError("upstream 500 server error")

    class Teacher(BaseProvider):
        def __init__(self):
            super().__init__("teacher", "deepseek-v4-pro", None)
            self._capabilities = ProviderCapabilities()

        def chat(self, messages, **kwargs):
            return "老师的回答"

    chain = ft.build_student_first_chain(FailingStudent(), Teacher())
    assert chain.chat([{"role": "user", "content": "hi"}]) == "老师的回答"
    assert chain.last_served_model == "deepseek-v4-pro"
    assert chain.last_fell_back_from == ["stub-student-1"]


def test_distill_savings_by_route_grade():
    by_route = [
        {"route_grade": "light", "calls": 10, "tokens_in": 6000, "tokens_out": 4000},
        {"route_grade": "hard", "calls": 2, "tokens_in": 1000, "tokens_out": 1000},
    ]
    out = ft.distill_savings(
        by_route, student_price_per_1k=0.001, teacher_price_per_1k=0.01
    )
    assert out["light_tokens"] == 10000
    assert out["saved_usd"] == pytest.approx(0.09)
    unknown = ft.distill_savings(
        by_route, student_price_per_1k=None, teacher_price_per_1k=0.01
    )
    assert unknown["saved_usd"] is None  # 未定价记 unknown，不记 0


# ── 网关面 ───────────────────────────────────────────────────────


def _client(store, root=True):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.distill import build_router

    viewer = (
        GoalViewer(principal="root", subtree=("root",), is_root=True)
        if root
        else GoalViewer(principal="bob", subtree=("bob",))
    )
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, store=store))
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_finetune_status_export_submit(store):
    client = _client(store)
    status = client.get("/v1/distill/finetune/status")
    assert status.status_code == 200
    assert status.json()["pipeline_status"] == "awaiting_paid_channel"
    exported = client.post("/v1/distill/finetune/export")
    assert exported.status_code == 200
    assert exported.json()["snapshot"]["count"] == 8  # 10 条扣留出 2 条
    assert "jsonl" not in exported.json()["snapshot"]
    submitted = client.post("/v1/distill/finetune/submit")
    assert submitted.status_code == 200
    body = submitted.json()
    assert body["submitted"] is False
    assert body["status"] == "awaiting_paid_channel"
    assert _client(store, root=False).get(
        "/v1/distill/finetune/status").status_code == 403
