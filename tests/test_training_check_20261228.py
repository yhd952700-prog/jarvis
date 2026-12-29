"""Training residual guards (training-check 20261228)."""
import hashlib

from src.ai.distill_finetune import (
    FineTuneChannel, FineTuneJobStore, FineTuneService, StubChannel,
    distill_savings, exam_items_from_heldout, export_dataset,
    register_student, split_train_heldout)

_JSONL = '{"messages":[{"role":"user","content":"q"},{"role":"assistant","content":"a"}]}\n'
SNAP = {"version": "ds-abc",
        "sha256": hashlib.sha256(_JSONL.encode()).hexdigest(),
        "count": 1, "jsonl": _JSONL}


class _Reg:
    def __init__(self):
        self.calls = []

    def register_model(self, **kw):
        self.calls.append(kw)
        return type("M", (), {"model_id": "m1"})()


def _report(**over):
    # job-check-d: bare pass/fail rows are not evidence; the real
    # evaluator carries question + source id per item.
    results = [{"student_passed": i < 9, "teacher_passed": i < 9,
                "question": f"q{i}", "source_example_id": f"ex{i}"}
               for i in range(10)]
    rep = {"passed": True, "status": "evaluated", "total": 10,
           "student_pass_rate": 0.9, "teacher_pass_rate": 0.9,
           "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
           "student_cheaper": True, "results": results}
    rep.update(over)
    return rep


def test_exam_verdict_must_agree_with_own_evidence():
    reg = _Reg()
    ok = register_student(reg, output_model="student-x",
                          exam_report=_report(), dataset_snapshot=SNAP)
    assert ok["registered"] is True and len(reg.calls) == 1
    for bad in (_report(status="not_implemented"), _report(total=0),
                _report(student_cost_per_item=5.0),
                _report(student_cheaper=False),
                _report(results=[{"student_passed": False,
                                  "teacher_passed": True}] * 10),
                _report(results=[]),
                {k: v for k, v in _report().items() if k != "results"}):
        reg = _Reg()
        out = register_student(reg, output_model="student-x",
                               exam_report=bad, dataset_snapshot=SNAP)
        assert out["registered"] is False and not reg.calls


class _Store:
    def __init__(self, rows):
        self.rows = rows

    def list_examples(self, limit=100):
        return list(self.rows)


def _rows():
    return [{"example_id": f"ex-{i % 3}", "category": "other",
             "question": f"q{i} what is this thing",
             "answer": f"a{i} answer here ok",
             "classification": "public"} for i in range(10)]


def test_duplicate_ids_never_leak_across_split_or_export():
    split = split_train_heldout(_Store(_rows()), heldout_every=5)
    train_ids = {r["example_id"].casefold() for r in split["train"]}
    held_ids = {r["example_id"].casefold() for r in split["heldout"]}
    assert not (train_ids & held_ids)
    assert len(split["train"]) + len(split["heldout"]) == 3
    exported = export_dataset(_Store(_rows()),
                              exclude_ids=["ＥＸ-０", "EX-1"])
    assert exported["count"] == 1  # only ex-2, once
    assert exported["jsonl"].count("ex-2") == 1


def test_cross_channel_poll_and_replay_never_write_or_crash(tmp_path):
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    res = svc.submit_job(StubChannel(), SNAP, base_model="base",
                         allow_stub=True)
    jid = res["job"]["job_id"]

    class Evil(FineTuneChannel):
        name = "openai"
        is_stub = False

        def poll(self, job_id):
            return {"job_id": job_id, "status": "failed",
                    "output_model": "evil-model"}

    svc.poll_job(Evil(), jid)
    stored = store.get(jid)
    assert stored["status"] != "failed"
    assert stored["output_model"] != "evil-model"

    class Replay(FineTuneChannel):
        name = "stub"
        is_stub = True
        configured = True

        def is_available(self):
            return True, "ok"

        def price_per_1k_tokens(self):
            return 0.0

        def submit(self, snapshot, *, base_model, epochs):
            return jid

    out = svc.submit_job(Replay(), SNAP, base_model="other",
                         allow_stub=True)
    assert out["submitted"] is False


def test_exam_items_exact_bounded_and_split_secret_free():
    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("boom")

    assert exam_items_from_heldout(EvilList()) == []
    items = exam_items_from_heldout([{
        "example_id": "e1", "category": "other", "question": "q here ok",
        "answer": "s.k-" + "a" * 30 + "。要点二",
        "classification": "public"}])
    assert items and all("s.k-" not in kw
                         for kw in items[0]["expected_keywords"])


def test_savings_fullwidth_light_and_stub_tamper_epochs():
    out = distill_savings(
        [{"route_grade": "ｌｉｇｈｔ", "calls": 2, "tokens_in": 1000,
          "tokens_out": 0}],
        student_price_per_1k=0.1, teacher_price_per_1k=1.0)
    assert out["light_calls"] == 2 and out["saved_usd"] == 0.9
    stub = StubChannel()
    stub._jobs = []
    assert stub.poll("stub-job-x")["status"] == "unknown"
    try:
        StubChannel().submit(SNAP, base_model="b", epochs="3")
        raise AssertionError("garbage epochs accepted")
    except Exception as exc:
        assert type(exc).__name__ == "FineTuneError"
