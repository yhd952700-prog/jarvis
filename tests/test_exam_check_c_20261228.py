"""exam-check-c: residual exam shapes (20261228).

Same question under distinct source ids inflated total; homoglyph
respellings were second items; instance-tampered thresholds passed
a zero-rate student; garbage prefixes hid real items behind the
limit; one-letter keywords passed as substrings of unrelated
words; shadow category spellings vanished; heldout shadow phrases
became keywords; -0.0 cost rode the report.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.ai.distill_finetune import exam_items_from_heldout
from src.common.job_value import exam_report_or_none

GOOD = lambda q: "alpha beta gamma"  # noqa: E731
BAD = lambda q: "no idea"  # noqa: E731


def _run(items, student=GOOD, teacher=GOOD, **kw):
    kw.setdefault("student_cost_per_item", 0.1)
    kw.setdefault("teacher_cost_per_item", 1.0)
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=student, teacher_fn=teacher, **kw)


def test_same_question_distinct_sources_counts_once():
    items = [{"question": "What is alpha?",
              "expected_keywords": ["alpha"],
              "source_example_id": f"s{i}"} for i in range(20)]
    report = _run(items, limit=20)
    assert report["total"] == 1
    # Homoglyph / zero-width respelling is the same item too.
    items = [{"question": "What is alpha?",
              "expected_keywords": ["alpha"]},
             {"question": "Wh\u0430t is alpha?",
              "expected_keywords": ["\u0430lpha"]},
             {"question": "What is al\u200bpha?",
              "expected_keywords": ["alpha"]}]
    assert _run(items)["total"] == 1
    # Evidence face agrees: homoglyph duplicate rows are not proof.
    rep = {"passed": True, "status": "evaluated", "total": 2,
           "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
           "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
           "student_cheaper": True,
           "results": [
               {"question": "What is alpha?", "source_example_id": "s1",
                "student_passed": True, "teacher_passed": True},
               {"question": "Wh\u0430t is alpha?",
                "source_example_id": "s2",
                "student_passed": True, "teacher_passed": True}]}
    assert exam_report_or_none(rep) is None


def test_tampered_thresholds_never_pass_zero_rate():
    ev = DistillEvaluator()
    ev.MIN_STUDENT_RATE = 0.0
    ev.MAX_GAP_TO_TEACHER = 1.0
    items = [{"question": f"Q{i} alpha?", "expected_keywords": ["alpha"]}
             for i in range(5)]
    report = ev.evaluate(exam_items=items, student_fn=BAD,
                         teacher_fn=GOOD, student_cost_per_item=0.1,
                         teacher_cost_per_item=1.0)
    assert report["student_pass_rate"] == 0.0
    assert report["passed"] is False
    assert report["thresholds"] == {"min_student_rate": 0.80,
                                     "max_gap_to_teacher": 0.10}


def test_garbage_prefix_never_hides_real_items():
    real = [{"question": f"Q{i} alpha?", "expected_keywords": ["alpha"]}
            for i in range(5)]
    invalid = [{"question": "", "expected_keywords": ["alpha"]}] * 20
    assert _run(invalid + real, limit=20)["total"] == 5
    garbage = [{"junk": 1}] * 10000
    assert _run(garbage + real[:1], limit=20)["total"] == 1
    # Duplicates before the limit do not consume the exam either.
    dup = [dict(real[0])] * 20
    assert _run(dup + real[1:], limit=5)["total"] == 5


def test_keyword_substring_of_unrelated_word_never_passes():
    assert _answer_passes("banana", ["a"]) is False
    assert _answer_passes("extra stuff", ["x"]) is False
    assert _answer_passes("the answer is x.", ["x"]) is True
    assert _answer_passes("alpha,beta", ["alpha", "beta"]) is True
    assert _answer_passes("alphabeta", ["alpha"]) is False
    # CJK keywords keep substring matching (no word boundaries).
    assert _answer_passes("这是中文回答", ["中文"]) is True
    # Homoglyph keyword matches the canonical answer spelling.
    assert _answer_passes("alpha beta", ["\u0430lpha"]) is True


def test_shadow_category_is_the_category():
    items = [{"question": "Q alpha?", "expected_keywords": ["alpha"],
              "category": "\uff42riefing"}]
    report = _run(items)
    assert report["results"][0]["category"] == "briefing"
    report = _run(items, category="briefing")
    assert report["total"] == 1
    report = _run(items, category="\uff42riefing")
    assert report["total"] == 1


def test_heldout_shadow_phrase_never_a_keyword():
    row = {"example_id": "e1", "category": "briefing",
           "question": "Q?",
           "answer": "\ue000private phrase; second phrase here",
           "classification": "public", "created_at": 1700000000}
    items = exam_items_from_heldout([row])
    assert items and all("\ue000" not in kw
                         for kw in items[0]["expected_keywords"])
    # Garbage prefix does not hide heldout rows.
    assert exam_items_from_heldout([{"junk": 1}] * 10000 + [row])


def test_negative_zero_cost_reads_zero():
    items = [{"question": "Q alpha?", "expected_keywords": ["alpha"]}]
    report = _run(items, student_cost_per_item=-0.0,
                  teacher_cost_per_item=1.0)
    assert report["student_cost_per_item"] == 0.0
    assert str(report["student_cost_per_item"]) == "0.0"
