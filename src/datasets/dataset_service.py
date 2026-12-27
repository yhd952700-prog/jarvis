"""Dataset service for the Phase 4 feedback and continuous learning pipeline."""

from typing import List
from uuid import UUID

from src.common.data_value import (
    dataset_fields_or_none, feedback_fields_or_none)

from .dataset_model import DatasetSample


class DatasetService:
    """Service for managing dataset samples derived from feedback."""

    def __init__(self):
        self._samples: dict[UUID, DatasetSample] = {}

    def _table(self) -> dict:
        # Tampered table reads empty, never crashes the read.
        if not isinstance(self._samples, dict):
            self._samples = {}
        return self._samples

    def add_sample(self, sample: DatasetSample) -> None:
        """Add a dataset sample; duplicate ids refuse, no overwrite."""
        fields = dataset_fields_or_none(
            getattr(sample, "sample_id", None),
            getattr(sample, "input", None),
            getattr(sample, "context", None),
            getattr(sample, "output", None),
            getattr(sample, "label", None),
            getattr(sample, "quality_score", None),
            getattr(sample, "created_at", None))
        if fields is None or not isinstance(sample, DatasetSample):
            raise ValueError("invalid dataset sample")
        for name, value in fields.items():
            object.__setattr__(sample, name, value)
        key = UUID(fields["sample_id"])
        table = self._table()
        if key in table:
            raise ValueError("duplicate dataset sample")
        table[key] = sample

    def from_feedback(self, feedback: ...) -> DatasetSample:
        """Convert a feedback object into a training sample."""
        fields = feedback_fields_or_none(feedback)
        if fields is None:
            raise ValueError("invalid feedback record")
        sample = DatasetSample(**fields)
        self.add_sample(sample)
        return sample

    def all_samples(self) -> List[DatasetSample]:
        """Return judged samples; tampered rows are skipped."""
        out = []
        for key, sample in list(self._table().items()):
            if not isinstance(sample, DatasetSample):
                continue
            fields = dataset_fields_or_none(
                sample.sample_id, sample.input, sample.context,
                sample.output, sample.label,
                sample.quality_score, sample.created_at)
            if fields is None or str(key) != fields["sample_id"]:
                continue
            out.append(sample)
        return out
