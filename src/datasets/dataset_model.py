"""Dataset model for the Phase 4 feedback and continuous learning pipeline."""

from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4

from src.common.data_value import dataset_fields_or_none


@dataclass
class DatasetSample:
    """A single training sample derived from feedback.

    Judged (data-check): container/secret fields, NaN/bool/
    string quality, unbounded text and non-UUID ids refuse
    with a neutral ValueError instead of being stored.
    """
    sample_id: str = field(default_factory=lambda: str(uuid4()))
    input: Optional[str] = None
    context: Optional[str] = None
    output: Optional[str] = None
    label: Optional[str] = None
    quality_score: Optional[float] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        fields = dataset_fields_or_none(
            self.sample_id, self.input, self.context,
            self.output, self.label, self.quality_score,
            self.created_at)
        if fields is None:
            raise ValueError("invalid dataset sample")
        for name, value in fields.items():
            object.__setattr__(self, name, value)
