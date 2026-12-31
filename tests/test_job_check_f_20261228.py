"""job-check-f: encoded status/channel vocabulary, variant-trailing
identity, stub fullwidth spelling, snapshot jsonl content,
exam phase/limit/category + QP duplicate, savings QP light."""
import hashlib

import pytest

from src.ai.distill_finetune import (
    FineTuneJobStore, FineTuneService, StubChannel, distill_savings)
from src.common.job_value import (
    clean_job_row, exam_report_or_none, job_channel_or_none,
    job_identity_or_none, job_snapshot_or_none, job_status_or_none,
    job_stub_named, judged_job_record)

JSONL = '{"messages":[{"role":"user","content":"q"},{"role":"assistant","content":"a"}]}\n'
SHA = hashlib.sha256(JSONL.encode()).hexdigest()
SNAP = {"version": "ds-1", "sha256": SHA, "count": 1, "jsonl": JSONL}
REPORT = {
    "passed": True, "status": "evaluated", "total": 2,
    "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
    "student_cost_per_item": 0.01, "teacher_cost_per_item": 0.02,
    "student_cheaper": True,
    "results": [{"student_passed": True, "teacher_passed": True,
                 "question": f"q{i}", "source_example_id": f"ex{i}"}
                for i in range(2)],
}
JOB = {"job_id": "job-1", "channel": "stub", "base_model": "m",
       "dataset_version": "ds-1", "dataset_sha256": SHA,
       "dataset_count": 1, "estimated_cost_usd": 1.0,
       "status": "running", "output_model": "", "is_stub": True}


def test_encoded_status_channel_read_true_word(tmp_path):
    for raw in ("succ&#101;eded", "%73ucceeded", "=73ucceeded"):
        assert job_status_or_none(raw) == "succeeded", raw
    assert job_status_or_none("fail&#101;d") == "failed"
    assert job_status_or_none("garbage") is None
    for raw in ("op&#101;nai", "%6fpenai", "=6fpenai"):
        assert job_channel_or_none(raw) == "openai", raw
    assert job_channel_or_none("st&#117;b") == "stub"
    # stored encoded terminal keeps terminal protection
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    store.record(JOB)
    store._conn.execute(
        "UPDATE finetune_jobs SET status='succ&#101;eded',"
        " output_model='stub-out'")
    store._conn.commit()
    assert store.get("job-1")["status"] == "succeeded"
    with pytest.raises(ValueError):
        store.record({**JOB, "status": "running",
                      "output_model": "stub-out"})
    store.close()
    row = clean_job_row({"job_id": "j1", "channel": "st&#117;b",
                         "status": "succ&#101;eded", "is_stub": True,
                         "output_model": "stub-out"})
    assert row["channel"] == "stub" and row["status"] == "succeeded"


def test_variant_trailing_and_bullet_identity_refused():
    for name in ("openai。", "openai•", "alice•bob", "stub•student"):
        assert job_identity_or_none(name) is None, name
    assert job_channel_or_none("openai。") is None
    for name in ("llama3:8b", "gpt-4.1-mini", "café", "AT&T"):
        assert job_identity_or_none(name) == name, name
    # fullwidth/encoded stub spelling is the stub mark
    assert job_stub_named("ｓtub-student") is True
    assert job_stub_named("st&#117;b-student") is True
    assert job_stub_named("openai-student") is False


def test_snapshot_jsonl_content_judged(tmp_path):
    def snap(jsonl, count):
        return {"version": "ds-1",
                "sha256": hashlib.sha256(jsonl.encode()).hexdigest(),
                "count": count, "jsonl": jsonl}

    assert job_snapshot_or_none(snap("hello\n", 1)) is None
    assert job_snapshot_or_none(
        snap("sk-1234567890abcdefghij\n", 1)) is None
    assert job_snapshot_or_none(snap(
        '{"messages":[{"role":"user","content":'
        '"sk-1234567890abcdefghij"}]}\n', 1)) is None
    assert job_snapshot_or_none(snap(
        '{"messages":[]}\n{"messages":[]}\n', 2)) is None
    assert job_snapshot_or_none(snap(
        '{"messages":[],"messages":[]}\n', 1)) is None
    assert job_snapshot_or_none(snap('{"foo":1}\n', 1)) is None
    assert job_snapshot_or_none(SNAP) is not None
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    out = svc.submit_job(StubChannel(), snap("hello\n", 1),
                         base_model="m", allow_stub=True)
    assert out["submitted"] is False
    assert store.list_jobs() == []
    store.close()


def test_exam_phase_limit_category_and_qp_duplicate():
    assert exam_report_or_none(
        {**REPORT, "phase": {"x": 1}}) is None
    assert exam_report_or_none(
        {**REPORT, "phase": "sk-1234567890abcdefghij"}) is None
    assert exam_report_or_none({**REPORT, "phase": "S3-4"}) is not None
    assert exam_report_or_none({**REPORT, "limit": "999"}) is None
    assert exam_report_or_none({**REPORT, "limit": 1}) is None
    assert exam_report_or_none({**REPORT, "limit": 20}) is not None
    assert exam_report_or_none(
        {**REPORT, "category": {"x": 1}}) is None
    assert exam_report_or_none(
        {**REPORT, "category": "garbage-category"}) is None
    rep = {**REPORT, "results": [
        {"student_passed": True, "teacher_passed": True,
         "question": "alpha?"},
        {"student_passed": True, "teacher_passed": True,
         "question": "=61lpha?"}]}
    assert exam_report_or_none(rep) is None
    assert exam_report_or_none(
        {**REPORT, "status": "evalu&#97;ted"}) is not None


def test_savings_qp_and_variant_light_counted():
    for grade in ("l=69ght", "l&#105;ght", "light。"):
        out = distill_savings(
            [{"route_grade": grade, "calls": 2, "tokens_in": 1000,
              "tokens_out": 0}],
            student_price_per_1k=0.1, teacher_price_per_1k=1.0)
        assert out["light_calls"] == 2, grade
        assert out["saved_usd"] == 0.9, grade
    # judged record with encoded channel/status canonicalises
    rec = judged_job_record({**JOB, "channel": "st&#117;b",
                             "status": "runn&#105;ng"})
    assert rec["channel"] == "stub" and rec["status"] == "running"
