"""job-check-d: bare exam evidence, status case terminal, shadow
keys, cost/status regression, stub channel spoof, garbage-prefix
hiding, savings missing counts, tiny estimate zero."""
import hashlib
import time

import pytest

from src.ai.distill_finetune import (
    CHANNEL_VERIFICATIONS, FineTuneChannel, FineTuneJobStore,
    FineTuneService, OpenAIChannel, StubChannel, distill_savings,
    estimate_training_cost_usd, register_student)
from src.common.job_value import (
    clean_job_row, exam_report_or_none, job_identity_or_none,
    job_snapshot_or_none, judged_job_record)

JSONL = "".join(
    '{"messages":[{"role":"user","content":"q%d"},'
    '{"role":"assistant","content":"a%d"}]}\n' % (i, i)
    for i in range(10))
SHA = hashlib.sha256(JSONL.encode()).hexdigest()
SNAP = {"version": "ds-1", "sha256": SHA, "count": 10,
        "jsonl": JSONL}
REPORT = {
    "passed": True, "status": "evaluated", "total": 5,
    "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
    "student_cost_per_item": 0.001, "teacher_cost_per_item": 0.01,
    "student_cheaper": True,
    "results": [{"student_passed": True, "teacher_passed": True,
                 "question": f"q{i}", "source_example_id": f"ex{i}"}
                for i in range(5)],
}
JOB = {"job_id": "job-1", "channel": "stub", "base_model": "m",
       "dataset_version": "ds-1", "dataset_sha256": SHA,
       "dataset_count": 10, "estimated_cost_usd": 49.0,
       "status": "running", "output_model": "", "is_stub": True}


def test_bare_exam_items_are_not_evidence():
    bare = {**REPORT, "results": [
        {"student_passed": True, "teacher_passed": True}] * 5}
    assert exam_report_or_none(bare) is None
    assert exam_report_or_none(REPORT) is not None
    # shadow known keys beside exact ones refuse the report/record
    assert exam_report_or_none({**REPORT, "ｐａｓｓｅｄ": True}) is None
    with pytest.raises(ValueError):
        judged_job_record({**JOB, "ｓｔａｔｕｓ": "succeeded"})
    assert job_snapshot_or_none({**SNAP, "ｓｈａ256": "b" * 64}) is None
    assert job_snapshot_or_none({**SNAP, "count": 0}) is None
    assert job_identity_or_none("alice::b") is None
    assert job_identity_or_none("llama3:8b") == "llama3:8b"


def test_status_case_canonical_and_terminal_protected(tmp_path):
    row = clean_job_row({"job_id": "j1", "channel": "stub",
                         "status": "SUCCEEDED", "output_model": "stub-m1"})
    assert row["status"] == "succeeded"
    assert judged_job_record(
        {**JOB, "status": "Running"})["status"] == "running"
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    with store._lock:
        store._conn.execute(
            "INSERT INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            ("job-1", "stub", "m", "ds-1", SHA, 10, 49.0,
             "SUCCEEDED", "stub-out1", 1, time.time() - 50))
        store._conn.commit()
    with pytest.raises(ValueError):
        store.record({**JOB, "status": "failed",
                      "output_model": "stub-out1"})
    store.close()


def test_cost_and_status_never_regress(tmp_path):
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    store.record(JOB)
    with pytest.raises(ValueError):  # cost ledger rewrite
        store.record({**JOB, "estimated_cost_usd": 0.0})
    with pytest.raises(ValueError):  # running -> submitted
        store.record({**JOB, "status": "submitted"})
    # forward poll update still records
    out = store.record({**JOB, "status": "succeeded",
                        "output_model": "stub-out1"})
    assert out["status"] == "succeeded"
    store.close()


def test_stub_channel_identity_and_payload_whitelist(tmp_path):
    class FakeStub(StubChannel):
        name = "openai"

    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    out = svc.submit_job(FakeStub(), SNAP, base_model="m",
                         allow_stub=True)
    assert out["submitted"] is False
    assert store.list_jobs() == []

    seen = {}

    class Cap(StubChannel):
        def submit(self, snapshot, *, base_model, epochs):
            seen.update(snapshot)
            return super().submit(snapshot, base_model=base_model,
                                  epochs=epochs)

    out = svc.submit_job(
        Cap(), {**SNAP, "api_key": "sk-secretvalue123456"},
        base_model="m", allow_stub=True)
    assert out["submitted"] is True
    assert "api_key" not in seen and seen["count"] == 10
    store.close()
    # verification reply is a copy, mutating it opens no gate
    verdict = OpenAIChannel().verification()
    verdict["available_to_us"] = True
    verdict["terms_ok_for_teacher_outputs"] = True
    assert CHANNEL_VERIFICATIONS["openai"]["available_to_us"] is False
    assert OpenAIChannel().is_available()[0] is False


def test_garbage_prefix_hides_nothing(tmp_path):
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    with store._lock:
        store._conn.executemany(
            "INSERT INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(f"bad id {i}", "stub", "", "", "", 0, None, "", "", 0,
              1.0) for i in range(10000)]
            + [("real1", "stub", "m", "ds-1", SHA, 10, 1.0,
                "succeeded", "out", 1, time.time())])
        store._conn.commit()
    jobs = store.list_jobs()
    assert [j["job_id"] for j in jobs] == ["real1"]
    store.close()
    rows = ([{"route_grade": "hard", "calls": 1}] * 10000
            + [{"route_grade": "light", "calls": 5,
                "tokens_in": 1000, "tokens_out": 0}])
    out = distill_savings(rows, student_price_per_1k=1.0,
                          teacher_price_per_1k=2.0)
    assert out["light_calls"] == 5 and out["saved_usd"] == 1.0
    # missing counts read unknown, never a fabricated ok zero
    out = distill_savings([{"route_grade": "light"}],
                          student_price_per_1k=1.0,
                          teacher_price_per_1k=2.0)
    assert out["saved_usd"] is None and out["reason"] != "ok"


def test_stub_suffix_and_tiny_estimate():
    class Meta:
        model_id = "m-id-1"

    class Reg:
        def register_model(self, **_kw):
            return Meta()

    for name in ("stub", "student-stub", "stub.student"):
        out = register_student(
            Reg(), output_model=name, exam_report=REPORT,
            dataset_snapshot={"version": "ds-1", "sha256": SHA,
                              "count": 10}, is_stub=False)
        assert out["registered"] is False, name

    class Real(FineTuneChannel):
        name = "openai"
        is_stub = False
        configured = True

        def price_per_1k_tokens(self):
            return 0.00001

    estimate = estimate_training_cost_usd(
        Real(), {"jsonl": "hi"}, epochs=1)
    assert estimate is not None and estimate > 0
