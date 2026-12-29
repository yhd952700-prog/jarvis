"""Dataset service for the Phase 4 feedback and continuous learning pipeline."""

from itertools import islice
from typing import List
from uuid import UUID

from src.common.data_value import (
    MAX_DATASET_SAMPLES, dataset_id_or_none,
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
        # Keys are re-judged to canonical UUIDs: an evil key
        # __str__/__eq__ crashed all_samples and could fake a
        # duplicate on add (dataset-check-b).  Garbage-key rows
        # drop; first row per canonical id keeps.
        raw = self._samples
        if type(raw) is not dict:
            try:
                raw = dict(raw)
            except Exception:  # noqa: BLE001 - fail-closed
                raw = {}
        table = {}
        try:
            # Bounded wide scan collecting judged rows: a
            # garbage prefix ate the raw cap and hid the real
            # row behind it (dataset-check-c); garbage does
            # not eat the collection cap.
            items = islice(raw.items(), MAX_DATASET_SAMPLES * 10)
        except Exception:  # noqa: BLE001 - fail-closed
            items = []
        try:
            for key, sample in items:
                judged = dataset_id_or_none(key)
                if judged is None:
                    continue
                # A garbage-value row was invisible in
                # all_samples yet blocked its id as a
                # duplicate and ate the table cap
                # (data-check-b); only sample-shaped rows
                # occupy an id.
                if type(sample) is not DatasetSample:
                    continue
                table.setdefault(UUID(judged), sample)
                if len(table) >= MAX_DATASET_SAMPLES:
                    break
        except Exception:  # noqa: BLE001 - fail-closed
            table = {}
        self._samples = table
        return table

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
        # Total cap: per-batch cap alone let the in-memory
        # table grow without bound batch after batch
        # (sample-check-b).
        if len(table) + len(judged) > MAX_DATASET_SAMPLES:
            raise ValueError("dataset sample table full")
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
                continue  # key is a judged UUID from _table()
            # Return a judged copy (normalised fields); a
            # caller mutating a returned row must not poison
            # the stored table (sample-check).
            out.append(DatasetSample(**fields))
        return out
