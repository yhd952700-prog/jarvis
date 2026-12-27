"""Feedback model for the Phase 4 feedback and continuous learning pipeline."""

from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4


@dataclass
class Feedback:
    """Feedback record collected from task and workflow outputs.

    Construction is judged (score-check): garbage score/fields
    refuse with a neutral ValueError, never echoing the value.
    """
    feedback_id: str = field(default_factory=lambda: str(uuid4()))
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    agent_id: Optional[str] = None
    input_context: Optional[str] = None
    ai_output: Optional[str] = None
    human_label: Optional[str] = None
    score: Optional[float] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        from src.common.score_value import feedback_fields_judged

        judged = feedback_fields_judged(
            self.feedback_id, self.task_id, self.workflow_id,
            self.agent_id, self.input_context, self.ai_output,
            self.human_label, self.score, self.created_at)
        if judged is None:
            raise ValueError("invalid feedback record")
        for name, value in judged.items():
            object.__setattr__(self, name, value)
