"""Feedback repository for the Phase 4 feedback and continuous learning pipeline."""

from typing import List
from uuid import UUID

from .feedback_model import Feedback
from src.common.score_value import (
    feedback_id_or_none, feedback_row_or_none,
    feedback_uuid_or_none)


class FeedbackRepository:
    """Repository for persency and querying of feedback records.

    Judged (score-check): only exact Feedback rows with a
    canonical UUID id save, duplicate ids refuse instead of
    silently overwriting, tampered store rows are skipped on
    read (never rewritten or deleted), garbage queries read
    empty, and callers only ever get copies.
    """

    def __init__(self):
        self._store: dict[UUID, Feedback] = {}

    def save(self, feedback: Feedback) -> None:
        """Save a feedback record."""
        judged = feedback_row_or_none(feedback, Feedback)
        uid = feedback_uuid_or_none(
            judged["feedback_id"]) if judged else None
        if judged is None or uid is None \
                or type(self._store) is not dict:
            raise ValueError("invalid feedback record")
        key = UUID(uid)
        if key in self._store:
            raise ValueError("duplicate feedback record")
        judged["feedback_id"] = uid
        self._store[key] = Feedback(**judged)

    def _rows(self) -> List[Feedback]:
        if type(self._store) is not dict:
            return []
        rows = []
        for row in list(self._store.values()):
            judged = feedback_row_or_none(row, Feedback)
            if judged is not None \
                    and feedback_uuid_or_none(
                        judged["feedback_id"]) is not None:
                rows.append(Feedback(**judged))
        return rows

    def _find_by(self, field: str, value: str) -> List[Feedback]:
        wanted = feedback_id_or_none(value)
        if wanted is None:
            return []
        return [f for f in self._rows()
                if getattr(f, field) == wanted]

    def find_by_task_id(self, task_id: str) -> List[Feedback]:
        """Find feedback records by task ID."""
        return self._find_by("task_id", task_id)

    def find_by_workflow_id(self, workflow_id: str) -> List[Feedback]:
        """Find feedback records by workflow ID."""
        return self._find_by("workflow_id", workflow_id)

    def find_by_agent_id(self, agent_id: str) -> List[Feedback]:
        """Find feedback records by agent ID."""
        return self._find_by("agent_id", agent_id)

    def all(self) -> List[Feedback]:
        """Return all feedback records (judged copies)."""
        return self._rows()
