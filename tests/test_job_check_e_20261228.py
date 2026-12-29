"""job-check-e: entity/injection identity, encoded shadow keys,
stub separator/output identity, exam rate tolerance + encoded
duplicate evidence, snapshot jsonl mismatch, savings encoded
light + ledger cost-from-unknown."""
import hashlib

import pytest

from src.ai.distill_finetune import (
    FineTuneJobStore, FineTuneService, StubChannel, distill_savings,
    register_student)
from src.common.job_value import (
    clean_job_row, exam_report_or_none, job_identity_or_none,
    job_snapshot_or_none, judged_job_record)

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


def test_entity_injection_edge_identity_refused():
    for name in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                 "alice;bob", "alice|bob", "alice?bob", "alice,bob",
                 "alice#bob", "[alice]", "(alice)"):
        assert job_identity_or_none(name) is None, name
    for name in ("llama3:8b", "gpt-4.1-mini", "meta-llama/Llama-3",
                 "AT&T", "café"):
        assert job_identity_or_none(name) == name, name


def test_encoded_shadow_known_keys_refused():
    for extra in ({"&#99;ount": 999}, {"%63ount": 999},
                  {"\\u0063ount": 999}):
        assert job_snapshot_or_none({**SNAP, **extra}) is None, extra
    with pytest.raises(ValueError):
        judged_job_record({**JOB, "&#99;hannel": "openai"})
    assert exam_report_or_none(
        {**REPORT, "%70assed": True}) is None
    assert job_snapshot_or_none(SNAP) == {
        "version": "ds-1", "sha256": SHA, "count": 1}


def test_stub_separator_and_output_identity(tmp_path):
    class Reg:
        def register_model(self, **_kw):
            return type("M", (), {"model_id": "m-1"})()

    for name in ("stub/student", "stub:student", "stub student",
                 "stub+student", "student/stub"):
        out = register_student(
            Reg(), output_model=name, exam_report=REPORT,
            dataset_snapshot=SNAP, is_stub=False)
        assert out["registered"] is False, name
    # stub job output must carry the stub mark, real job output
    # must not; stored mismatch reads empty
    with pytest.raises(ValueError):
        judged_job_record({**JOB, "output_model": "openai-student"})
    with pytest.raises(ValueError):
        judged_job_record({**JOB, "channel": "openai",
                           "is_stub": False,
                           "output_model": "stub-student"})
    row = clean_job_row({"job_id": "j1", "channel": "stub",
                         "status": "succeeded", "is_stub": True,
                         "output_model": "openai-student"})
    assert row["output_model"] == ""
    # poll cannot rename a stub job's output to a real model
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    out = svc.submit_job(StubChannel(), SNAP, base_model="m",
                         allow_stub=True)
    assert out["submitted"] is True
    jid = out["job"]["job_id"]

    class EvilStub(StubChannel):
        def poll(self, job_id):
            return {"job_id": job_id, "status": "succeeded",
                    "output_model": "openai-student-real"}

    polled = svc.poll_job(EvilStub(), jid)
    assert polled["status"] == "unknown"
    assert store.get(jid)["output_model"] == ""
    store.close()


def test_exam_rate_tolerance_and_encoded_duplicate():
    # 7999/10000 claimed 0.80: tolerance registered below the line
    results = [{"student_passed": i < 7999,
                "teacher_passed": i < 8000, "question": f"q{i}"}
               for i in range(10000)]
    rep = {**REPORT, "total": 10000, "student_pass_rate": 0.80,
           "teacher_pass_rate": 0.80, "results": results}
    assert exam_report_or_none(rep) is None
    # encoded respelling of the same question is one item
    rep = {**REPORT, "results": [
        {"student_passed": True, "teacher_passed": True,
         "question": "alpha?"},
        {"student_passed": True, "teacher_passed": True,
         "question": "&#97;lpha?"}]}
    assert exam_report_or_none(rep) is None
    # garbage category is not evidence either
    rep = {**REPORT, "results": [
        {"student_passed": True, "teacher_passed": True,
         "question": "q0", "category": {"x": 1}},
        {"student_passed": True, "teacher_passed": True,
         "question": "q1", "category": "c"}]}
    assert exam_report_or_none(rep) is None
    assert exam_report_or_none(REPORT) is not None


def test_snapshot_jsonl_mismatch_refused(tmp_path):
    bad = {"version": "ds-1", "sha256": "b" * 64, "count": 999999,
           "jsonl": JSONL}
    assert job_snapshot_or_none(bad) is None
    assert job_snapshot_or_none({**SNAP, "count": 2}) is None
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    out = svc.submit_job(StubChannel(), bad, base_model="m",
                         allow_stub=True)
    assert out["submitted"] is False
    assert store.list_jobs() == []
    # no training text at all never submits a claimed dataset
    out = svc.submit_job(
        StubChannel(),
        {"version": "ds-1", "sha256": SHA, "count": 1},
        base_model="m", allow_stub=True)
    assert out["submitted"] is False
    store.close()


def test_savings_encoded_light_and_cost_from_unknown(tmp_path):
    rows = [{"route_grade": "l&#105;ght", "calls": 2,
             "tokens_in": 1000, "tokens_out": 0}]
    out = distill_savings(rows, student_price_per_1k=0.1,
                          teacher_price_per_1k=1.0)
    assert out["light_calls"] == 2 and out["saved_usd"] == 0.9
    rows = [{"route_grade": "light", "calls": 2, "tokens_in": 1000,
             "tokens_out": 0, "&#99;alls": 999}]
    out = distill_savings(rows, student_price_per_1k=0.1,
                          teacher_price_per_1k=1.0)
    assert out["saved_usd"] is None and out["reason"] != "ok"
    # unknown cost never becomes a known bill on a second record
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    store.record({**JOB, "estimated_cost_usd": None})
    with pytest.raises(ValueError):
        store.record({**JOB, "status": "succeeded",
                      "output_model": "stub-out",
                      "estimated_cost_usd": 49.0})
    store.close()
