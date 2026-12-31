"""job-check-b guards: residual identity/shadow/secret shapes,
-0.0/future epoch, exam verdict fabrication (2026-12-28)."""
import math
import time

import pytest

from src.ai import distill_finetune as ft
from src.common.job_value import (
    clean_job_row, job_epoch_or_none, job_rate_or_none,
    job_snapshot_or_none, job_text_or_none, judged_job_record,
)

BASE = {
    "job_id": "job-1", "channel": "stub", "base_model": "llama3:8b",
    "dataset_version": "ds-1", "dataset_sha256": "a" * 64,
    "dataset_count": 1, "estimated_cost_usd": 1.0,
    "status": "submitted", "output_model": "", "is_stub": True,
    "created_at": 1700000000.0,
}
SPLIT = "s.k-" + "a" * 40
SECRET = "sk-" + "a" * 40


def _rec(**kw):
    row = dict(BASE)
    row.update(kw)
    return judged_job_record(row)


def test_job_id_second_identity_refused():
    for bad in ("agent:job-1", "human/job-1", "agent.job-1", "null",
                "global_legacy", "CON", "con.txt", "job-1.",
                "job-1::$DATA", "CON:ads", "job%3a1", "job\ue0001", SECRET, SPLIT):
        with pytest.raises(ValueError):
            _rec(job_id=bad)
        assert clean_job_row(dict(BASE, job_id=bad)) is None
    # Fullwidth folds to the one canonical id, café/colon ids keep.
    assert _rec(job_id="ｊob-1")["job_id"] == "job-1"
    assert _rec(job_id="café-1")["job_id"] == "café-1"
    assert _rec()["base_model"] == "llama3:8b"


def test_identity_text_shadow_secret_refused():
    for field in ("channel", "base_model", "dataset_version",
                  "dataset_sha256", "output_model"):
        for bad in ("agent:stub", "null", "CON", "m\ue000x",
                    "m\u202eevil", SECRET, SPLIT):
            with pytest.raises(ValueError):
                _rec(**{field: bad})
    assert _rec(channel="ｓtub")["channel"] == "stub"
    assert job_snapshot_or_none(
        {"version": "ds\ue000", "sha256": SPLIT, "count": 1}) is None
    assert job_snapshot_or_none(
        {"version": "ds-1", "sha256": "a" * 64, "count": 1}) is not None
    # Stored split-secret / namespace rows clean on read.
    row = clean_job_row(dict(BASE, base_model=SPLIT,
                             channel="agent:stub"))
    assert row["base_model"] == "" and row["channel"] == ""


def test_free_text_secret_shadow_refused_prose_keeps():
    assert job_text_or_none("failed " + SECRET, max_len=1000,
                            allow_empty=True) is None
    assert job_text_or_none("failed " + SPLIT, max_len=1000,
                            allow_empty=True) is None
    assert job_text_or_none("通道当前不可用，未提交。", max_len=1000,
                            allow_empty=True) is not None
    assert job_text_or_none("café 模型", allow_empty=True) is not None


def test_negzero_and_future_epoch():
    rec = _rec(estimated_cost_usd=-0.0)
    assert math.copysign(1.0, rec["estimated_cost_usd"]) == 1.0
    assert math.copysign(1.0, job_epoch_or_none(-0.0)) == 1.0
    assert math.copysign(1.0, job_rate_or_none(-0.0)) == 1.0
    future = time.time() + 10 * 365 * 86400
    with pytest.raises(ValueError):
        _rec(created_at=future)
    row = clean_job_row(dict(BASE, created_at=future,
                             estimated_cost_usd=-0.0))
    assert row["created_at"] == 0.0
    assert math.copysign(1.0, row["estimated_cost_usd"]) == 1.0
    assert _rec(created_at=time.time())["created_at"] > 0


def test_exam_verdict_fabrication_refused():
    calls = []

    class Meta:
        model_id = "m1"

    class Reg:
        def register_model(self, **kw):
            calls.append(kw)
            return Meta()

    for report in (
            {"passed": True, "student_pass_rate": 0.10,
             "teacher_pass_rate": 0.99},
            {"passed": True, "student_pass_rate": 0.79,
             "teacher_pass_rate": 0.80},
            {"passed": True, "student_pass_rate": 0.85,
             "teacher_pass_rate": 0.99}):
        out = ft.register_student(
            Reg(), output_model="student", exam_report=report,
            dataset_snapshot={"sha256": "b" * 64})
        assert out["registered"] is False
    assert calls == []
    out = ft.register_student(
        Reg(), output_model="agent:student",
        exam_report={"passed": True, "student_pass_rate": 0.9,
                     "teacher_pass_rate": 0.9},
        dataset_snapshot={"sha256": "b" * 64})
    assert out["registered"] is False and calls == []
    out = ft.register_student(
        Reg(), output_model="student",
        exam_report={"passed": True, "status": "evaluated", "total": 20, "student_pass_rate": 0.9, "teacher_pass_rate": 0.95, "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0, "student_cheaper": True, "results": [{"student_passed": i < 18, "teacher_passed": i < 19, "question": f"q{i}", "source_example_id": f"ex{i}"} for i in range(20)]},
        dataset_snapshot={"version": "ds-1", "sha256": "b" * 64, "count": 20})  # exam-check-b: nonempty snapshot
    assert out["registered"] is True and len(calls) == 1
