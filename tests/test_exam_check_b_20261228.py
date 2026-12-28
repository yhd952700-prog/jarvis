"""exam-check-b: duplicate/empty-keyword/limit/runner/secret exam shapes."""
from src.ai.distill import DistillEvaluator
from src.ai.distill_finetune import exam_items_from_heldout, register_student
from src.common.job_value import exam_report_or_none

EV = DistillEvaluator()
ITEM = {"question": "q1", "expected_keywords": ["alpha"],
        "source_example_id": "ex1"}


def _run(items, student=lambda q: "alpha", teacher=lambda q: "alpha",
         **kw):
    return EV.evaluate(exam_items=items, student_fn=student,
                       teacher_fn=teacher, student_cost_per_item=0.1,
                       teacher_cost_per_item=1.0, **kw)


def test_duplicate_items_do_not_inflate_exam():
    report = _run([dict(ITEM) for _ in range(20)])
    assert report["total"] == 1
    # case/fullwidth source-id spellings are the same item
    report = _run([dict(ITEM), dict(ITEM, source_example_id="EX1"),
                   dict(ITEM, source_example_id="ｅｘ１",
                        question="other")])
    assert report["total"] == 1
    # a report whose results repeat one source id is not evidence
    fabricated = {
        "passed": True, "status": "evaluated", "total": 5,
        "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
        "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
        "student_cheaper": True,
        "results": [{"student_passed": True, "teacher_passed": True,
                     "source_example_id": "ex1"} for _ in range(5)],
    }
    assert exam_report_or_none(fabricated) is None


def test_empty_keywords_never_pass():
    for item in ({"question": "q", "expected_keywords": []},
                 {"question": "q"}):
        report = _run([item], student=lambda q: "gibberish")
        assert report["total"] == 0 and report["passed"] is False
    items = exam_items_from_heldout([{
        "example_id": "e1", "question": "q?", "answer": "x",
        "category": "general", "classification": "public"}])
    assert items == []


def test_limit_zero_is_not_unlimited():
    items = [dict(ITEM, question=f"q{i}", source_example_id=f"e{i}")
             for i in range(50)]
    report = _run(items, limit=0)
    assert report["total"] == 0 and report["passed"] is False


def test_runner_exception_counts_failed_never_crashes():
    def boom(_q):
        raise RuntimeError("boom")

    report = _run([ITEM], student=boom)
    assert report["total"] == 1 and report["passed"] is False
    assert report["results"][0]["student_passed"] is False
    assert report["results"][0]["teacher_passed"] is True
    assert "boom" not in str(report)


def test_secret_shadow_exam_text_refused_and_folded_match():
    split = "s.k-" + "B" * 40
    report = _run([{"question": f"q {split}",
                    "expected_keywords": [split],
                    "source_example_id": split}],
                  student=lambda q: split, teacher=lambda q: split)
    assert split not in str(report) and report["passed"] is False
    report = _run([dict(ITEM, question="q\ue000x")])
    assert report["total"] == 0
    # fullwidth keyword matches the ascii answer (one spelling)
    report = _run([{"question": "q", "expected_keywords": ["ａｌｐｈａ"]}])
    assert report["passed"] is True


def test_register_requires_nonempty_dataset_snapshot():
    class Registry:
        def register_model(self, **_kw):
            return type("M", (), {"model_id": "m1"})()

    report = {
        "passed": True, "status": "evaluated", "total": 5,
        "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
        "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
        "student_cheaper": True,
        "results": [{"student_passed": True, "teacher_passed": True,
                     "source_example_id": f"ex{i}"} for i in range(5)],
    }
    out = register_student(
        Registry(), output_model="student-1", exam_report=report,
        dataset_snapshot={"version": "ds-1", "sha256": "a" * 64,
                          "count": 0})
    assert out["registered"] is False
