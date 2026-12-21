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

from .lifecycle import LifecycleMetadata


@dataclass
class CapacityReport:
    """Estimated capacity posture for a set of retained records."""

    record_count: int = 0
    estimated_bytes: int = 0
    storage_limit_bytes: int = 0
    headroom_ratio: float = 1.0  # free / limit (1.0 == unlimited / empty)
    warnings: List[str] = field(default_factory=list)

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

        verdict = default_client().call("estimate", GLOBAL_SPACE, {
            "record_count": len(records),
            "avg_record_bytes": avg_record_bytes,
            "storage_limit_bytes": storage_limit_bytes,
        })
        return CapacityReport(
            record_count=int(verdict["record_count"]),
            estimated_bytes=int(verdict["estimated_bytes"]),
            storage_limit_bytes=int(verdict["storage_limit_bytes"]),
            headroom_ratio=float(verdict["headroom_ratio"]),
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

        try:
            verdict = default_client().call(
                "check_thresholds", GLOBAL_SPACE, {
                    "record_count": report.record_count,
                    "storage_limit_bytes": report.storage_limit_bytes,
                    "headroom_ratio": report.headroom_ratio,
                    "warn_at_ratio": warn_at_ratio,
                })
            warnings = [str(w) for w in verdict["warnings"]]
        except Exception:
            logger.warning(
                "retention capacity: TS core unavailable; "
                "warning core_unavailable", exc_info=True)
            warnings = [
                "core_unavailable: retention capacity judgement "
                "unavailable, headroom not verified"]
        report.warnings.extend(warnings)
        return warnings
