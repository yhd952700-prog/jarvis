"""Evaluator-check 20261227 guards: HumanEvaluationManager shapes."""
import math

import pytest

from src.evaluation.human_eval import (
    AnnotationGuidelines, AnnotationPriority, AnnotationStatus,
    AnnotatorProfile, HumanEvaluationManager,
)

SECRET = "SECRET-VALUE"


def mgr_with_ann():
    m = HumanEvaluationManager()
    m.register_annotator(AnnotatorProfile(annotator_id="ann1", name="Alice"))
    m.register_annotator(AnnotatorProfile(annotator_id="ann2", name="Bob"))
    return m


def test_register_judged_no_overwrite_no_live_ref():
    m = mgr_with_ann()
    m.register_annotator(AnnotatorProfile(annotator_id="ann1", name="EVIL"))
    assert m.get_annotator("ann1").name == "Alice"
    with pytest.raises(ValueError):
        m.register_annotator(AnnotatorProfile(annotator_id={"api_key": SECRET}))
    with pytest.raises(ValueError):
        m.register_annotator({"annotator_id": "x"})
    assert m.get_annotator({"x": 1}) is None
    prof = AnnotatorProfile(annotator_id="ann9", name="orig")
    m.register_annotator(prof)
    prof.name = "poisoned"
    assert m.get_annotator("ann9").name == "orig"
    got = m.get_annotator("ann9")
    got.name = "poisoned2"
    assert m.get_annotator("ann9").name == "orig"
    with pytest.raises(ValueError):
        m.add_guidelines(AnnotationGuidelines(
            guideline_id={"s": SECRET}, title={"s": SECRET}))
    assert m.get_guidelines({"x": 1}) is None


def test_create_task_judged_secret_dropped():
    m = mgr_with_ann()
    task = m.create_task(
        "item1", {"text": "x", "api_key": SECRET,
                  "nested": {"token": SECRET, "keep": 1}},
        criteria="quality")
    assert task.criteria == ["quality"]
    assert SECRET not in repr(task.item_data)
    assert task.item_data["nested"] == {"keep": 1}
    with pytest.raises(ValueError):
        m.create_task({"s": SECRET}, {}, criteria=["q"])
    with pytest.raises(ValueError):
        m.create_task("i", {}, criteria=["q"], priority="urgent")
    with pytest.raises(ValueError):
        m.create_task("i", {}, criteria=[])
    tasks = m.create_tasks(
        [{"id": "a", "text": "t"}, {"id": {"s": SECRET}}, "junk", 42],
        criteria=["q"])
    assert [t.item_id for t in tasks] == ["a"]
    assert m.assign_task({"x": 1}, "ann1") is None
    assert m.assign_task(task.task_id, {"x": 1}) is None


def test_submit_judged_assigned_once():
    m = mgr_with_ann()
    task = m.create_task("item1", {"text": "x"}, criteria=["quality"])
    # ghost / unregistered cannot submit
    assert m.submit_annotation(task.task_id, "ghost", {"quality": 4.0}) is None
    assert m.submit_annotation(task.task_id, {"x": 1}, {"quality": 4.0}) is None
    m.assign_task(task.task_id, "ann1")
    for bad in ({"quality": float("nan")}, {"quality": float("inf")},
                {"quality": True}, {"quality": {"api_key": SECRET}},
                {"quality": "4"}, {}, {"other": 1.0}):
        assert m.submit_annotation(task.task_id, "ann1", bad) is None
    assert m.submit_annotation(
        task.task_id, "ann1", {"quality": 4.0},
        comments={"s": SECRET}) is None
    assert m.submit_annotation(
        task.task_id, "ann1", {"quality": 4.0},
        flags=[{"s": SECRET}]) is None
    assert m.submit_annotation(
        task.task_id, "ann1", {"quality": 4.0},
        time_spent_seconds=-5) is None
    ann = m.submit_annotation(task.task_id, "ann1", {"quality": 4},
                              comments="good", time_spent_seconds=30)
    assert ann is not None and ann.ratings == {"quality": 4.0}
    # duplicate submit by same annotator refused, stats not inflated
    assert m.submit_annotation(task.task_id, "ann1", {"quality": 5.0}) is None
    assert m.get_annotator("ann1").tasks_completed == 1
    assert SECRET not in repr(task.annotations)


def test_gold_quality_adjudicate_judged():
    m = mgr_with_ann()
    with pytest.raises(ValueError):
        m.add_gold_standard("item1", {"q": float("inf")})
    with pytest.raises(ValueError):
        m.add_gold_standard({"s": SECRET}, {"q": 5.0})
    m.add_gold_standard("item1", {"q": 5.0}, explanation="why")
    task = m.create_task("item1", {}, criteria=["q"])
    m.assign_task(task.task_id, "ann1")
    m.submit_annotation(task.task_id, "ann1", {"q": 5.0})
    q = m.check_annotator_quality("ann1")
    assert q["gold_standard_accuracy"] == 1.0
    assert math.isfinite(q["avg_deviation"])
    assert m.adjudicate(task.task_id, {"q": {"s": SECRET}},
                        adjudicator_id="ann2") is None
    assert m.adjudicate(task.task_id, {"q": 5.0},
                        adjudicator_id={"s": SECRET}) is None
    done = m.adjudicate(task.task_id, {"q": 5.0}, adjudicator_id="ann2")
    assert done is not None and done.status == AnnotationStatus.ADJUDICATED
    assert SECRET not in repr(task.metadata)


def test_auto_disagree_tampered_rows():
    m = mgr_with_ann()
    task = m.create_task("item1", {}, criteria=["q"])
    assert m.assign_tasks_auto([task.task_id],
                               num_annotators_per_task="2") == {}
    assert m.assign_tasks_auto([task.task_id],
                               num_annotators_per_task=-1) == {}
    assert m.assign_tasks_auto([task.task_id],
                               num_annotators_per_task=True) == {}
    got = m.assign_tasks_auto([task.task_id, {"x": 1}, "nope"],
                              num_annotators_per_task=2)
    assert got[task.task_id] == ["ann1", "ann2"]
    assert m.get_disagreements(threshold=float("nan")) == []
    assert m.get_disagreements(threshold="1") == []
    # tampered rows skipped, never crash / ride
    m._tasks["bad"] = {"status": "x"}
    task.annotations.append({"annotator_id": "ann1"})
    task.annotations.append("junk")
    stats = m.get_stats()
    assert stats["total_tasks"] == 1
    assert m.check_annotator_quality("ann1")["gold_items_evaluated"] == 0
    consensus = m.get_consensus(task.task_id)
    assert consensus == {}
    assert m.compute_inter_annotator_agreement(criterion={"s": SECRET}) == {}


def test_priority_enum_and_stats_shape():
    m = mgr_with_ann()
    task = m.create_task("i", {}, criteria=["q"],
                         priority=AnnotationPriority.HIGH)
    assert task.priority == AnnotationPriority.HIGH
    stats = m.get_stats()
    assert stats["total_annotators"] == 2 and stats["total_tasks"] == 1
