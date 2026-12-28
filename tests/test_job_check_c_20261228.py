"""job-check-c guards: edge identity, sha shape, exam fabrication,
record overwrite, poll crash/downgrade, savings shadow rows."""
import os
import tempfile

from src.ai.distill_finetune import (
    FineTuneJobStore, FineTuneService, distill_savings,
    register_student)
from src.common.job_value import job_identity_or_none, job_snapshot_or_none

SNAP = {"version": "ds-1", "sha256": "a" * 64, "count": 3}
JOB = {"job_id": "job-1", "channel": "openai", "status": "succeeded",
       "is_stub": False, "output_model": "m-out"}


def test_edge_identity_and_channel_case():
    for bad in (".alice", "-alice", "alice-", "a..b", "..alice",
                "a//b", "a\\b", "a/.b", "a/b-"):
        assert job_identity_or_none(bad) is None, bad
    for good in ("gpt-4.1-mini", "meta-llama/Llama-3", "llama3:8b",
                 "ds-abc123", "v1.2"):
        assert job_identity_or_none(good) == good
    store = FineTuneJobStore(os.path.join(tempfile.mkdtemp(), "j.db"))
    rec = store.record({**JOB, "channel": "OpenAI"})
    assert rec["channel"] == "openai"
    assert store.get("job-1")["channel"] == "openai"


def test_sha256_shape():
    assert job_snapshot_or_none({**SNAP, "sha256": "abc"}) is None
    assert job_snapshot_or_none({**SNAP, "sha256": "z" * 64}) is None
    assert job_snapshot_or_none(SNAP) == SNAP
    store = FineTuneJobStore(os.path.join(tempfile.mkdtemp(), "j.db"))
    try:
        store.record({**JOB, "dataset_sha256": "nothex"})
        raise AssertionError("garbage sha recorded")
    except ValueError:
        pass


def test_register_fabrication():
    calls = []

    class Reg:
        def register_model(self, **kw):
            calls.append(kw)

            class M:
                model_id = "m1"
            return M()

    base = {"passed": True, "status": "evaluated", "total": 20, "student_pass_rate": 0.85, "teacher_pass_rate": 0.9, "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0, "student_cheaper": True, "results": [{"student_passed": i < 17, "teacher_passed": i < 18, "question": f"q{i}", "source_example_id": f"ex{i}"} for i in range(20)]}
    # teacher rate missing never defaults to 0
    assert not register_student(
        Reg(), output_model="student-x",
        exam_report={"passed": True, "student_pass_rate": 0.85},
        dataset_snapshot=SNAP)["registered"]
    # stub-named model without exact stub flag never registers untagged
    assert not register_student(
        Reg(), output_model="stub-student-ds-1", exam_report=base,
        dataset_snapshot=SNAP, is_stub="false")["registered"]
    assert not register_student(
        Reg(), output_model="stub-student-ds-1", exam_report=base,
        dataset_snapshot=SNAP, is_stub=False)["registered"]
    assert calls == []
    ok = register_student(Reg(), output_model="stub-student-ds-1",
                          exam_report=base, dataset_snapshot=SNAP,
                          is_stub=True)
    assert ok["registered"] and "stub" in ok["tags"]


def test_record_overwrite_and_poll():
    store = FineTuneJobStore(os.path.join(tempfile.mkdtemp(), "j.db"))
    store.record(JOB)
    for tamper in ({**JOB, "status": "submitted", "is_stub": True},
                   {**JOB, "channel": "deepseek"},
                   {**JOB, "output_model": "other"}):
        try:
            store.record(tamper)
            raise AssertionError("overwrite accepted")
        except ValueError:
            pass
    assert store.get("job-1")["status"] == "succeeded"

    class Boom:
        name = "openai"
        is_stub = False

        def poll(self, jid):
            raise RuntimeError("boom")

    result = FineTuneService(store).poll_job(Boom(), "job-1")
    assert result["status"] == "unknown"
    assert store.get("job-1")["status"] == "succeeded"
    assert store.get("job-1")["output_model"] == "m-out"

    class Evil:
        @property
        def name(self):
            raise RuntimeError("evil")

        is_stub = False

        def submit(self, *a, **k):
            return "job-9"

    refused = FineTuneService().submit_job(Evil(), SNAP, base_model="m")
    assert refused["submitted"] is False


def test_savings_shadow_rows():
    rows = [{"route_grade": "LIGHT", "calls": 5, "tokens_in": 100,
             "tokens_out": 0},
            {"route_grade": "light", "calls": 1, "tokens_in": 10,
             "tokens_out": 0}]
    out = distill_savings(rows, student_price_per_1k=0.001,
                          teacher_price_per_1k=0.01)
    assert out["light_calls"] == 6 and out["light_tokens"] == 110
