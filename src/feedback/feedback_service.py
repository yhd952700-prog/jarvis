"""Feedback service for the Phase 4 feedback and continuous learning pipeline."""

from typing import Optional
from uuid import uuid4

from .feedback_model import Feedback
from src._time import utc_now_iso_aware
from src.common.score_value import (
    feedback_id_or_none, feedback_row_or_none, score_or_none)


class FeedbackService:
    """Service for collecting and managing feedback records.

    Judged (score-check): garbage score/fields refuse neutrally,
    tampered store rows read missing, and callers only ever get
    copies so mutating a returned record cannot poison the store.
    """

    def __init__(self):
        self._feedback_store: dict[str, Feedback] = {}

    def _row(self, feedback_id) -> Optional[dict]:
        fid = feedback_id_or_none(feedback_id)
        if fid is None or type(self._feedback_store) is not dict:
            return None
        return feedback_row_or_none(
            self._feedback_store.get(fid), Feedback)

    def submit_feedback(self, task_id: Optional[str] = None,
                        workflow_id: Optional[str] = None,
                        agent_id: Optional[str] = None,
                        input_context: Optional[str] = None,
                        ai_output: Optional[str] = None,
                        human_label: Optional[str] = None,
                        score: Optional[float] = None) -> Feedback:
        """Submit a new feedback record."""
        feedback = Feedback(
            feedback_id=str(uuid4()),
            task_id=task_id,
            workflow_id=workflow_id,
            agent_id=agent_id,
            input_context=input_context,
            ai_output=ai_output,
            human_label=human_label,
            score=score,
            created_at=self._now_iso()
        )
        if type(self._feedback_store) is not dict:
            raise ValueError("invalid feedback store")
        self._feedback_store[feedback.feedback_id] = feedback
        return Feedback(**vars(feedback))

    def get_feedback(self, feedback_id: str) -> Optional[Feedback]:
        """Retrieve a feedback record by ID (a judged copy)."""
        judged = self._row(feedback_id)
        return Feedback(**judged) if judged is not None else None

    def update_feedback_score(self, feedback_id: str, score: float) -> bool:
        """Update the score of an existing feedback record."""
        judged_score = score_or_none(score, allow_none=False)
        if judged_score is False:
            return False
        judged = self._row(feedback_id)
        if judged is None:
            return False
        judged["score"] = judged_score
        self._feedback_store[judged["feedback_id"]] = Feedback(**judged)
        return True

    _now_iso = staticmethod(utc_now_iso_aware)
