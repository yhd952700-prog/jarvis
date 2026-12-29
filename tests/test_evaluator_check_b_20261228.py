"""Evaluator-check-b guards: residual shapes after 20261227 batch."""
import pytest

from src.common.evaluator_value import (
    clean_item_data, judged_criteria, judged_id, judged_ratings,
    judged_text, nonneg_number,
)
from src.evaluation.human_eval import (
    AnnotationGuidelines, AnnotationStatus, AnnotatorProfile,
    HumanEvaluationManager,
)


def test_second_identity_and_labelled_refused():
    for bad in ("account:alice", "human密alice", "tenant:alice",
                "nu11", "gl0bal_legacy", "null", "【alice】",
                "alice•bob", "teacher account:alice", "team nu11",
                "bank_account-123456", "my pin is 1234",
                "magiclinkabc123xyz"):
        assert judged_id(bad) is None, bad
    for keep in ("alice", "Alice Smith", "read:docs", "llama3:8b",
                 "café ★", "alice@example.com", "docs/guide", "资料"):
        assert judged_id(keep) == keep, keep
    for bad in ("my pin is 1234", "credit score750",
                "magiclinkabc123xyz", "信用分750"):
        assert judged_text(bad) is None, bad
    for keep in ("token count 5", "bank account explained",
                 "alice@example.com", "good work"):
        assert judged_text(keep) == keep, keep
    m = HumanEvaluationManager()
    with pytest.raises(ValueError):
        m.register_annotator(AnnotatorProfile(
            annotator_id="account:alice"))
    with pytest.raises(ValueError):
        m.register_annotator(AnnotatorProfile(
            annotator_id="x", name="my pin is 1234"))
    m.register_annotator(AnnotatorProfile(
        annotator_id="alice", name="Alice Smith",
        email="alice@example.com", status="【active】"))
    assert m.get_annotator("alice").status == "active"
    m.register_annotator(AnnotatorProfile(
        annotator_id="bob", status="act1ve"))
    assert m.get_annotator("bob").status == "active"
    task = m.create_task("item1", {}, criteria=["good"])
    assert m.assign_task(task.task_id, "alice") is not None
    assert m.submit_annotation(
        task.task_id, "alice", {"good": 5},
        comments="my pin is 1234") is None


def test_item_data_sensitive_shadow_labelled_dropped():
    cleaned = clean_item_data({
        "author": "alice", "4uthor": "bob", "【author】": "eve",
        "account:author": "mallory", "bank_account": "123",
        "pin_code": "1234", "magic_link": "x", "credit_score": 750,
        "note": "my pin is 1234", "token_count": 5,
        "country_code": "HK", "null": "keep",
        "nested": {"ssh_key": "x", "author": "a", "【author】": "b",
                   "items": ["my pin is 1234", "ok"]},
    })
    assert cleaned == {
        "author": "alice", "token_count": 5, "country_code": "HK",
        "null": "keep",
        "nested": {"author": "a", "items": [None, "ok"]},
    }


def test_shadow_criteria_ratings_and_giant_numbers():
    assert judged_criteria(["good", "g00d"]) is None
    assert judged_criteria(["good", "【good】"]) is None
    assert judged_criteria(["well-done", "well done"]) is None
    assert judged_criteria(["good", "good"]) == ["good"]
    assert judged_criteria(["credit score", "null", "资料"]) == [
        "credit score", "null", "资料"]
    assert judged_ratings({"good": 5, "g00d": 1}) is None
    assert judged_ratings({"good": 10 ** 400}) is None
    assert judged_ratings({"good": -0.0}) == {"good": 0.0}
    assert repr(judged_ratings({"good": -0.0})["good"]) == "0.0"
    assert nonneg_number(10 ** 400) is None
    m = HumanEvaluationManager()
    with pytest.raises(ValueError):
        m.register_annotator(AnnotatorProfile(
            annotator_id="a", agreement_score=10 ** 400))


def test_live_references_and_duplicate_rows():
    m = HumanEvaluationManager()
    m.register_annotator(AnnotatorProfile(annotator_id="alice"))
    task = m.create_task("item1", {"text": "x"}, criteria=["good"])
    task.item_data["api_key"] = "secret"
    task.criteria.append("evil")
    task.metadata["poison"] = True
    task.status = AnnotationStatus.ADJUDICATED
    assert m.get_stats()["tasks_by_status"] == {"pending": 1}
    m.add_guidelines(AnnotationGuidelines(
        guideline_id="g1", title="T", criteria=["good"],
        examples=[{"a": 1}]))
    guide = m.get_guidelines("g1")
    guide.examples[0]["api_key"] = "secret"
    guide.criteria.append("evil")
    assert m.get_guidelines("g1").examples == [{"a": 1}]
    assert m.get_guidelines("g1").criteria == ["good"]
    # tampered duplicate rows count once (first wins) in quality
    m.add_gold_standard("item1", {"good": 5})
    m.add_gold_standard("item1", {"good": 1})  # duplicate keeps first
    assert m.submit_annotation(task.task_id, "alice", {"good": 5})
    stored = m._tasks[task.task_id]
    for _ in range(3):
        stored.annotations.append(
            {"annotator_id": "alice", "ratings": {"good": 1}})
    quality = m.check_annotator_quality("alice")
    assert quality["gold_items_evaluated"] == 1
    assert quality["gold_standard_accuracy"] == 1.0
    m._gold_standards["junk"] = "x"
    m._guidelines["junk"] = "x"
    stats = m.get_stats()
    assert stats["gold_standards"] == 1
    assert stats["guidelines"] == 1


def test_terminal_and_inactive_gates():
    m = HumanEvaluationManager()
    m.register_annotator(AnnotatorProfile(
        annotator_id="alice", status="inactive"))
    m.register_annotator(AnnotatorProfile(annotator_id="bob"))
    task = m.create_task("item1", {}, criteria=["good"])
    assert m.submit_annotation(task.task_id, "alice", {"good": 3}) is None
    assert m.adjudicate(task.task_id, {"good": 3},
                        adjudicator_id="bob") is not None
    assert m.submit_annotation(task.task_id, "bob", {"good": 3}) is None
    assert m.assign_task(task.task_id, "bob") is None
    assert m.adjudicate(task.task_id, {"good": 1},
                        adjudicator_id="bob") is None
