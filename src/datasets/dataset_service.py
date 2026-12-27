"""Dataset service for the Phase 4 feedback and continuous learning pipeline."""

from typing import List
from uuid import UUID

from src.common.data_value import (
    feedback_fields_or_none, sample_batch_or_none,
    sample_fields_or_none)

from .dataset_model import DatasetSample


class DatasetService:
    """Service for managing dataset samples derived from feedback."""

    def __init__(self):
        self._samples: dict[UUID, DatasetSample] = {}

    def _table(self) -> dict:
        # Tampered table reads empty, never crashes the read.
        # A dict subclass with evil items()/get is normalised to
        # a plain dict copy (stock rows kept, behaviour dropped).
        if type(self._samples) is not dict:
            try:
                self._samples = dict(self._samples)
            except Exception:  # noqa: BLE001 - fail-closed
                self._samples = {}
        return self._samples

    def add_sample(self, sample: DatasetSample) -> None:
        """Add a dataset sample; duplicate ids refuse, no overwrite."""
        self.add_many([sample])

    def add_many(self, samples) -> None:
        """Add a batch atomically: judge all, check duplicates
        within the batch and against the table, then insert all.
        A bad or duplicate row adds nothing (dataset-check)."""
        batch = sample_batch_or_none(samples)
        if batch is None:
            raise ValueError("invalid dataset sample")
        judged = []
        seen = set()
        table = self._table()
        for sample in batch:
            # Exact type: a subclass can override __setattr__/
            # __eq__ and bypass judged storage (sample-check).
            fields = (sample_fields_or_none(sample)
                      if type(sample) is DatasetSample else None)
            if fields is None:
                raise ValueError("invalid dataset sample")
            key = UUID(fields["sample_id"])
            if key in seen or key in table:
                raise ValueError("duplicate dataset sample")
            seen.add(key)
            judged.append((key, sample, fields))
        for key, sample, fields in judged:
            # Store a judged copy: caller tampering with the
            # original afterwards must not poison the table
            # or make the stored row vanish (sample-check).
            table[key] = DatasetSample(**fields)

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
            if type(sample) is not DatasetSample:
                continue
            fields = sample_fields_or_none(sample)
            if fields is None or str(key) != fields["sample_id"]:
                continue
            # Return a judged copy (normalised fields); a
            # caller mutating a returned row must not poison
            # the stored table (sample-check).
            out.append(DatasetSample(**fields))
        return out
