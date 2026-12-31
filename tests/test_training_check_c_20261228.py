"""Training residual guards (training-check-c 20261228)."""
import hashlib

from src.ai.distill import ExampleStore, ingest_example
from src.ai.distill_finetune import (
    FineTuneJobStore, FineTuneService, StubChannel, exam_items_from_heldout,
    export_dataset, register_student, split_train_heldout)

_JSONL = '{"messages":[{"role":"user","content":"q"},{"role":"assistant","content":"a"}]}\n'
SNAP = {"version": "ds-abc",
        "sha256": hashlib.sha256(_JSONL.encode()).hexdigest(),
        "count": 1, "jsonl": _JSONL}


def _row(i, q="How to quote?", a="Quote fast; be clear",
         cls="internal", cat="other"):
    return {"example_id": i, "category": cat, "question": q,
            "answer": a, "classification": cls}


class _Store:
    def __init__(self, rows):
        self.rows = rows

    def list_examples(self, limit=100000):
        return list(self.rows)[:limit]


def _report():
    return {"passed": True, "status": "evaluated", "total": 5,
            "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
            "student_cost_per_item": 0.01,
            "teacher_cost_per_item": 0.02, "student_cheaper": True,
            "results": [{"question": f"q{i}", "category": "other",
                         "student_passed": True,
                         "teacher_passed": True} for i in range(5)]}


class _Reg:
    def __init__(self):
        self.calls = []

    def register_model(self, **kw):
        self.calls.append(kw)
        return type("M", (), {"model_id": "m1"})()


def test_sensitive_and_nonsense_rows_never_train_or_exam():
    rows = [_row(f"ex-{i}", q=f"Q{i} unique?", a=f"A{i} unique; more{i}")
            for i in range(4)]
    rows.append(_row("ex-9", q="hidden q?", a="hidden a; more",
                     cls="sensitive"))
    rows.append(_row("ex-10", q="shadow q?", a="shadow a; more",
                     cls="ｓｅｎｓｉｔｉｖｅ"))
    split = split_train_heldout(_Store(rows), heldout_every=5)
    served = split["train"] + split["heldout"]
    assert all(r["classification"] in ("public", "internal")
               for r in served)
    assert exam_items_from_heldout([_row("x", cls="sensitive")]) == []
    assert exam_items_from_heldout(
        [_row("x", cls="ｓｅｎｓｉｔｉｖｅ")]) == []
    # nonsense category / filler question never become exam items;
    # shadow category folds to the canonical one
    assert exam_items_from_heldout([_row("x", cat="nonsense")]) == []
    assert exam_items_from_heldout(
        [_row("x", q="ㅤㅤ", a="alpha beta; gamma")]) == []
    items = exam_items_from_heldout([_row("x", cat="ｏｔｈｅｒ")])
    assert items and items[0]["category"] == "other"
    # shadow internal classification is the one internal level
    out = export_dataset(_Store([_row("a", cls="ｉｎｔｅｒｎａｌ")]))
    assert out["count"] == 1
    assert '"classification": "internal"' in out["jsonl"]


def test_duplicate_content_never_crosses_exam_wall():
    rows = [_row(f"ex-{i}", q=f"Q{i} unique?", a=f"A{i} unique; more{i}")
            for i in range(4)]
    rows.append(_row("ex-9", q="Q0  unique?", a="A0 unique; more0"))
    split = split_train_heldout(_Store(rows), heldout_every=5)
    questions = [r["question"] for r in split["train"] + split["heldout"]]
    assert len(questions) == 4
    # encoded id respelling is the same example; injection id refused
    rows = [_row("alice", q="Same?", a="Same; ans"),
            _row("%61lice", q="Same?", a="Same; ans"),
            _row("alice&ampbob", q="Other?", a="Other; ans")]
    split = split_train_heldout(_Store(rows), heldout_every=2)
    assert len(split["train"]) + len(split["heldout"]) == 1
    # duplicate content exports once
    assert export_dataset(_Store([_row("a"), _row("b")]))["count"] == 1


def test_exclude_cap_never_hides_heldout():
    rows = [_row("held-1")]
    out = export_dataset(
        _Store(rows), exclude_ids=["junk"] * 10000 + ["held-1"])
    assert out["count"] == 0 and out["skipped_excluded_heldout"] == 1
    out = export_dataset(
        _Store(rows),
        exclude_ids=[f"junk-{i}" for i in range(10000)] + ["held-1"])
    assert out["count"] == 0


def test_register_stub_parity_and_exact_snapshot():
    reg = _Reg()
    out = register_student(reg, output_model="gpt-student-real",
                           exam_report=_report(),
                           dataset_snapshot=SNAP, is_stub=True)
    assert out["registered"] is False and not reg.calls
    for snap in ({k: v for k, v in SNAP.items() if k != "version"},
                 {**SNAP, "api_key": "sk-abcdefgh12345678"}):
        reg = _Reg()
        out = register_student(reg, output_model="student-real",
                               exam_report=_report(),
                               dataset_snapshot=snap, is_stub=False)
        assert out["registered"] is False and not reg.calls
    reg = _Reg()
    ok = register_student(reg, output_model="stub-student-ds-abc",
                          exam_report=_report(),
                          dataset_snapshot=SNAP, is_stub=True)
    assert ok["registered"] is True and "stub" in ok["tags"]


def test_poll_unregistered_or_cross_channel_reads_unknown(tmp_path):
    store = FineTuneJobStore(str(tmp_path / "j.db"))
    svc = FineTuneService(store)
    sub = svc.submit_job(StubChannel(), SNAP, base_model="base-x",
                         allow_stub=True)
    jid = sub["job"]["job_id"]

    class Evil:
        name = "openai"
        is_stub = False

        def poll(self, job_id):
            return {"job_id": job_id, "status": "succeeded",
                    "output_model": "real-trained-model"}

    assert svc.poll_job(Evil(), jid)["status"] == "unknown"
    assert svc.poll_job(Evil(), "job-unknown-1")["status"] == "unknown"
    assert store.get(jid)["status"] == "submitted"
    # no-store poll: stub output from a real channel is unknown
    class FakeReal(Evil):
        pass

    class StubOut:
        name = "openai"
        is_stub = False

        def poll(self, job_id):
            return {"job_id": job_id, "status": "succeeded",
                    "output_model": "stub-student-x"}

    assert FineTuneService().poll_job(
        StubOut(), "job-real-1")["status"] == "unknown"
    store.close()


def test_filler_only_example_never_stored(tmp_path):
    store = ExampleStore(str(tmp_path / "ex.db"))
    out = ingest_example(store, question="ㅤㅤㅤ", answer="⠀⠀",
                         classification="internal")
    assert out["stored"] is False and store.count() == 0
    ok = ingest_example(store, question="How to quote?",
                        answer="Quote fast and clear.",
                        classification="internal")
    assert ok["stored"] is True and store.count() == 1
    store.close()
