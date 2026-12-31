"""HD-06 — capacity-planning hooks.

Judgement sole authority (dual-engine forty-third batch A):
the estimate / threshold judgement lives ONLY in the
TypeScript core ``sidecar/src/retention-planning.ts`` (IPC
``retention.planning``); the Python judgement that used to
live here was deleted and this module is now the adapter
over ``src/dual_engine/retention_planning.py``. Only typed
facts cross IPC -- record count, average record bytes,
storage limit, headroom ratio, warn ratio; never a record
id, hold id, timestamp, path or record content. The
CapacityReport state and warning accumulation stay Python
single truth. Core unavailable fails closed: estimate
raises (no fabricated numbers), check_thresholds warns
core_unavailable (never a silent all-clear).

Capacity planning is *observability + warning only*. It estimates storage and
emits threshold warnings so operators can grow storage **before** a problem --
it NEVER triggers deletion. This is deliberate: the safe-default subsystem must
not delete data to make room.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List

from src.common.retention_value import (
    count_or_none,
    ratio_or_none,
    warnings_or_none,
)

from .lifecycle import LifecycleMetadata


@dataclass
class CapacityReport:
    """Estimated capacity posture for a set of retained records."""

    record_count: int = 0
    estimated_bytes: int = 0
    storage_limit_bytes: int = 0
    headroom_ratio: float = 1.0  # free / limit (1.0 == unlimited / empty)
    warnings: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Shape judgement (retention-check): negative counts, a
        # NaN headroom and a bare-string warnings field (read as
        # its characters) rode into reports and threshold checks.
        record_count = count_or_none(self.record_count)
        estimated = count_or_none(self.estimated_bytes)
        limit = count_or_none(self.storage_limit_bytes)
        headroom = ratio_or_none(self.headroom_ratio)
        warnings = warnings_or_none(self.warnings)
        if record_count is None or estimated is None or limit is None \
                or headroom is None or warnings is None:
            raise ValueError("capacity report shape invalid")
        self.record_count = record_count
        self.estimated_bytes = estimated
        self.storage_limit_bytes = limit
        self.headroom_ratio = headroom
        self.warnings = warnings

    def as_dict(self) -> dict:
        return {
            "record_count": self.record_count,
            "estimated_bytes": self.estimated_bytes,
            "storage_limit_bytes": self.storage_limit_bytes,
            "headroom_ratio": self.headroom_ratio,
            "warnings": list(self.warnings),
        }


logger = logging.getLogger(__name__)


class CapacityEstimator:
    """Estimates capacity and warns; never deletes or mutates records."""

    def estimate(
        self,
        records: List[LifecycleMetadata],
        avg_record_bytes: int,
        storage_limit_bytes: int = 0,
    ) -> CapacityReport:
        from src.dual_engine.retention_planning import (
            GLOBAL_SPACE,
            default_client,
        )

        if not isinstance(records, (list, tuple)) \
                or len(records) > 1_000_000 \
                or count_or_none(avg_record_bytes) is None \
                or count_or_none(storage_limit_bytes) is None:
            raise ValueError("capacity estimate shape invalid")
        verdict = default_client().call("estimate", GLOBAL_SPACE, {
            "record_count": len(records),
            "avg_record_bytes": avg_record_bytes,
            "storage_limit_bytes": storage_limit_bytes,
        })
        if not isinstance(verdict, dict):
            raise ValueError("capacity estimate verdict shape invalid")
        return CapacityReport(
            record_count=verdict.get("record_count"),
            estimated_bytes=verdict.get("estimated_bytes"),
            storage_limit_bytes=verdict.get("storage_limit_bytes"),
            headroom_ratio=verdict.get("headroom_ratio"),
        )

    def check_thresholds(
        self, report: CapacityReport, warn_at_ratio: float = 0.8
    ) -> List[str]:
        """Return warnings when headroom drops below ``warn_at_ratio``.

        Purely advisory. The caller decides what (if anything) to do; this hook
        performs no destructive action. Core unavailable warns
        ``core_unavailable`` instead of a silent all-clear.
        """
        from src.dual_engine.retention_planning import (
            GLOBAL_SPACE,
            default_client,
        )

        if not isinstance(report, CapacityReport) \
                or ratio_or_none(warn_at_ratio) is None:
            raise ValueError("capacity threshold shape invalid")
        try:
            verdict = default_client().call(
                "check_thresholds", GLOBAL_SPACE, {
                    "record_count": report.record_count,
                    "storage_limit_bytes": report.storage_limit_bytes,
                    "headroom_ratio": report.headroom_ratio,
                    "warn_at_ratio": warn_at_ratio,
                })
            warnings = warnings_or_none(
                verdict.get("warnings") if isinstance(verdict, dict)
                else None)
            if warnings is None:
                raise ValueError("capacity warnings verdict invalid")
        except Exception:
            logger.warning(
                "retention capacity: TS core unavailable; "
                "warning core_unavailable", exc_info=True)
            warnings = [
                "core_unavailable: retention capacity judgement "
                "unavailable, headroom not verified"]
        report.warnings.extend(warnings)
        return warnings
