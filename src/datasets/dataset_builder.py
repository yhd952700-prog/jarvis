"""Dataset builder for the Phase 4 feedback and continuous learning pipeline."""

from typing import List, Optional

from src.common.data_value import (
    dataset_batch_or_none, feedback_fields_or_none)

from .dataset_model import DatasetSample
from .dataset_service import DatasetService


class DatasetBuilder:
    """Builder for creating datasets from feedback records."""

    def __init__(self, dataset_service: Optional[DatasetService] = None):
        if dataset_service is not None and \
                type(dataset_service) is not DatasetService:
            raise ValueError("invalid dataset service")
        self._dataset_service = dataset_service or DatasetService()

    def _service(self) -> DatasetService:
        """Exact DatasetService, re-judged at build time.

        A custom duck-typed service could fake success, mutate
        the sample list, add partially then fail, or echo a
        secret through ValueError (sample-check probe). Only
        the real service's atomic add_many is trusted.
        """
        service = self._dataset_service
        if type(service) is not DatasetService:
            raise ValueError("invalid dataset service")
        return service

    def build_from_feedback(self, feedback_samples: List[...]) -> List[DatasetSample]:
        """Build dataset samples from a list of feedback records.

        Judged (data-check): bare-string batches never iterate
        per character; the whole batch is judged before any
        sample is added, so a bad record adds nothing.
        """
        batch = dataset_batch_or_none(feedback_samples)
        if batch is None:
            raise ValueError("invalid feedback batch")
        samples: List[DatasetSample] = []
        for feedback in batch:
            fields = feedback_fields_or_none(feedback)
            if fields is None:
                raise ValueError("invalid feedback record")
            samples.append(DatasetSample(**fields))
        service = self._service()
        try:
            service.add_many(samples)
        except ValueError:
            raise
        except Exception as exc:  # noqa: BLE001 - neutral, no echo
            raise ValueError(
                "dataset service unavailable: "
                f"{type(exc).__name__}") from exc
        return samples

    def build_all_from_repository(self, repository) -> List[DatasetSample]:
        """Build dataset samples from all feedback in a repository."""
        try:
            fetch = getattr(repository, "all", None)
        except Exception:  # noqa: BLE001 - fail-closed, no echo
            fetch = None
        if not callable(fetch):
            raise ValueError("invalid feedback repository")
        try:
            all_feedback = fetch()
        except Exception as exc:
            raise ValueError(
                "feedback repository unavailable: "
                f"{type(exc).__name__}") from exc
        return self.build_from_feedback(all_feedback)
