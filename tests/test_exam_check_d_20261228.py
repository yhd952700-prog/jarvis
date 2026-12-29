"""exam-check-d: residual exam shapes (20261228).

Entity/percent respellings were second items in the evaluator
while the evidence face decoded them to one; whitespace
respellings inflated total; filler-only questions passed an
invisible exam and filler/entity keywords could never match a
canonical answer; injection-separator source ids rode; the
evidence face accepted unknown second-payload keys and
nonsense/shadow categories the evaluator never emits.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.common.job_value import exam_report_or_none

GOOD = lambda q: "alpha beta gamma"  # noqa: E731


def _run(items, **kw):
    kw.setdefault("student_cost_per_item", 0.1)
    kw.setdefault("teacher_cost_per_item", 1.0)
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=GOOD, teacher_fn=GOOD, **kw)


def _evidence(**over):
    rep = {"passed": True, "status": "evaluated", "total": 2,
           "student_pass_rate": 1.0, "teacher_pass_rate": 1.0,
           "student_cost_per_item": 0.1, "teacher_cost_per_item": 1.0,
           "student_cheaper": True,
           "results": [
               {"question": "What is alpha?", "source_example_id": "s1",
                "category": "briefing",
                "student_passed": True, "teacher_passed": True},
               {"question": "What is beta?", "source_example_id": "s2",
                "category": None,
                "student_passed": True, "teacher_passed": True}]}
    rep.update(over)
    return rep


def test_encoded_respelling_is_same_item():
    items = [{"question": "What is alpha?",
              "expected_keywords": ["alpha"],
              "source_example_id": "s1"},
             {"question": "What is alph&#97;?",
              "expected_keywords": ["alpha"],
              "source_example_id": "s2"},
             {"question": "What is alph%61?",
              "expected_keywords": ["alpha"],
              "source_example_id": "s3"}]
    assert _run(items)["total"] == 1
    items = [{"question": "Q1 alpha?", "expected_keywords": ["alpha"],
              "source_example_id": "alice"},
             {"question": "Q2 alpha?", "expected_keywords": ["alpha"],
              "source_example_id": "&#97;lice"}]
    assert _run(items)["total"] == 1
    # Entity keyword matches the canonical answer spelling.
    assert _answer_passes("alpha beta", ["alph&#97;"])
    # Ordinary prose keeps: bare % and & are not encodings.
    assert _answer_passes("100% coverage, fish & chips",
                          ["100% coverage", "fish & chips"])


def test_whitespace_respelling_is_same_item():
    items = [{"question": "What is alpha?",
              "expected_keywords": ["alpha"]},
             {"question": "What  is   alpha?",
              "expected_keywords": ["alpha"]},
             {"question": "What is\nalpha?",
              "expected_keywords": ["alpha"]}]
    assert _run(items)["total"] == 1
    rep = _evidence()
    rep["results"][1]["question"] = "What  is alpha?"
    assert exam_report_or_none(rep) is None


def test_filler_question_and_keyword_refused():
    items = [{"question": "ㅤㅤ", "expected_keywords": ["alpha"]},
             {"question": "⠀⠀", "expected_keywords": ["alpha"]},
             {"question": "What is alpha?",
              "expected_keywords": ["ㅤ"]}]
    report = _run(items)
    assert report["total"] == 0 and report["passed"] is False
    assert not _answer_passes("alpha", ["ㅤ"])
    # Cafe/Chinese/emoji prose keeps.
    items = [{"question": "café 中文问题 😀 alpha?",
              "expected_keywords": ["alpha"]}]
    assert _run(items)["total"] == 1


def test_injection_source_identity_refused():
    for source in ("alice;bob", "alice|bob", "alice?bob",
                   "alice,bob", "alice#bob"):
        items = [{"question": "Q alpha?",
                  "expected_keywords": ["alpha"],
                  "source_example_id": source}]
        assert _run(items)["total"] == 0, source
    rep = _evidence()
    rep["results"][0]["source_example_id"] = "alice;bob"
    assert exam_report_or_none(rep) is None


def test_evidence_unknown_keys_and_category_refused():
    assert exam_report_or_none(_evidence()) is not None
    assert exam_report_or_none(_evidence(error="boom")) is None
    rep = _evidence()
    rep["results"][0]["error"] = "boom"
    assert exam_report_or_none(rep) is None
    for category in ("nonsense", "ｃoding", "briefing;other"):
        rep = _evidence()
        rep["results"][0]["category"] = category
        assert exam_report_or_none(rep) is None, category
    # Shadow spelling of a real category is that category.
    rep = _evidence()
    rep["results"][0]["category"] = "ｂriefing"
    assert exam_report_or_none(rep) is not None
    # Claimed thresholds must be the written pass line itself.
    rep = _evidence(thresholds={"min_student_rate": 0.0,
                                "max_gap_to_teacher": 1.0})
    assert exam_report_or_none(rep) is None
    rep = _evidence(thresholds={"min_student_rate": 0.80,
                                "max_gap_to_teacher": 0.10})
    assert exam_report_or_none(rep) is not None
