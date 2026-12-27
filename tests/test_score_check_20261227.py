"""Score-check guard: feedback score shapes fail-closed (20261227)."""
import math

import pytest

from src.feedback.feedback_model import Feedback
from src.feedback.feedback_repository import FeedbackRepository
from src.feedback.feedback_service import FeedbackService

SECRET = {"api_key": "SECRET"}


def test_submit_rejects_garbage_score_and_fields():
    service = FeedbackService()
    for kw in (
        {"score": float("nan")}, {"score": float("inf")},
        {"score": 999}, {"score": -5}, {"score": "0.9"},
        {"score": True}, {"score": SECRET},
        {"task_id": SECRET}, {"input_context": "x" * 500000},
        {"human_label": "a\nb"}, {"agent_id": "a" * 501},
    ):
        with pytest.raises(ValueError) as exc:
            service.submit_feedback(**kw)
        assert "SECRET" not in str(exc.value)
    ok = service.submit_feedback(task_id="t1", score=1)
    assert ok.score == 1.0
    # Returned object is a copy: mutating it must not poison store.
    ok.score = float("nan")
    assert service.get_feedback(ok.feedback_id).score == 1.0


def test_update_and_get_judged():
    service = FeedbackService()
    fb = service.submit_feedback(score=0.5)
    for bad in (float("nan"), 999, "x", SECRET, True, None):
        assert service.update_feedback_score(fb.feedback_id, bad) is False
        assert service.get_feedback(fb.feedback_id).score == 0.5
    assert service.update_feedback_score(fb.feedback_id, 0) is True
    assert service.get_feedback(fb.feedback_id).score == 0.0
    assert service.get_feedback(SECRET) is None
    assert service.update_feedback_score(SECRET, 0.5) is False
    # Tampered store row: never echoed, never crashes.
    service._feedback_store["bad"] = dict(SECRET)
    assert service.get_feedback("bad") is None
    assert service.update_feedback_score("bad", 0.5) is False


def test_model_rejects_garbage():
    for kw in ({"score": float("nan")}, {"score": 2},
               {"score": "0.9"}, {"task_id": SECRET},
               {"feedback_id": SECRET}, {"feedback_id": ""},
               {"created_at": "not-a-date"}):
        with pytest.raises(ValueError) as exc:
            Feedback(**kw)
        assert "SECRET" not in str(exc.value)
    assert Feedback(score=0).score == 0.0
    assert Feedback(feedback_id="f-1", score=0.9).score == 0.9


def test_repository_judged_no_overwrite_no_echo():
    repo = FeedbackRepository()
    good = Feedback(
        feedback_id="12345678-1234-5678-1234-567812345678",
        task_id="t1", human_label="first", score=0.9)
    repo.save(good)
    # Duplicate id must not silently overwrite.
    with pytest.raises(ValueError):
        repo.save(Feedback(
            feedback_id="12345678-1234-5678-1234-567812345678",
            human_label="second"))
    assert [f.human_label for f in repo.all()] == ["first"]
    # Non-UUID / subclass / tampered-after-construction refused.
    with pytest.raises(ValueError):
        repo.save(Feedback(feedback_id="f-1"))
    subclass = type("E", (Feedback,), {})(
        feedback_id="12345678-1234-5678-1234-567812345679")
    with pytest.raises(ValueError):
        repo.save(subclass)
    tampered = Feedback(
        feedback_id="12345678-1234-5678-1234-56781234567a")
    tampered.score = float("nan")
    with pytest.raises(ValueError):
        repo.save(tampered)
    # Copies out: mutating returned row does not poison store.
    out = repo.find_by_task_id("t1")
    assert len(out) == 1
    out[0].score = 999
    assert repo.all()[0].score == 0.9
    # Tampered store rows skipped, garbage query reads empty.
    repo._store["x"] = dict(SECRET)
    assert all(isinstance(f, Feedback) for f in repo.all())
    assert repo.find_by_task_id(SECRET) == []

    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError("SECRET-hook")
        __hash__ = str.__hash__

    assert repo.find_by_task_id(EvilStr("t1")) == []
    assert not math.isnan(repo.all()[0].score)
