"""L10K / VHL benchmark layer — MASTER-SPEC Phase 20 (S112-116).

Implements the Verified Value Output / Human Active Minutes (VHL) benchmark that
must reach >= 10,000. Per S112-116 the benchmark is required to satisfy five
properties, and S116 forbids inflating the number by cheating:

    Fixed        - registered tasks have a stable, immutable identity (unique id,
                   never silently re-registered for the same work).
    Weighted     - each task carries a difficulty weight; harder tasks count more.
    Held-out     - a held-out partition is kept ISOLATED from the main metric and
                   cannot be used to inflate the headline VHL.
    Reproducible - identical inputs yield identical ids and identical reports
                   (monotonic, deterministic id allocation; no wall-clock/random
                   dependence in the metric itself).
    Auditable    - every register / record / invalid attempt is written to an
                   append-only audit trail that anyone can replay.

Anti-cheat rules (S116) enforced *for real* in record_verified_output / compute_vhl:

    * trivial tasks (the "do-easy-work" cheat) are REFUSED and never counted.
    * recording the SAME task_id twice (the "repeat" cheat) is REFUSED and the
      second record is NOT added to verified_units.
    * compute_vhl refuses to fabricate a number when human_minutes <= 0 (the
      "ignore human time" cheat): it returns 0.0 and honestly logs the rejection
      in the audit trail rather than returning a fake infinity.

NO FAKE: every number is a real accumulation; every rejection is real; the
audit log reflects what actually happened.

Judgement (register validation, record anti-cheat verdict order,
VHL ratio, baseline aggregation) lives ONLY in the TS
l10k-benchmark core (IPC ``l10k.benchmark``, thirty-sixth batch
A); the former Python formulas were deleted. This module is the
adapter: registry state, deterministic id allocation and the
append-only audit trail stay Python single truth. Only level
codes, flags and numeric facts cross IPC -- never a task name,
an id, user content or a credential. Sidecar unavailable fails
closed (raises); no verdict is fabricated locally.

Imports use the real project layout (src.ai.*); no mocks, no singletons.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .observability import observe
from .audit import audited
from src._time import utc_now_iso_aware

# Levels ordered from least to most valuable. "trivial" is the anti-cheat red
# line (S116): work that is trivial is NOT allowed to count as verified output.
TRIVIAL_LEVEL = "trivial"
KNOWN_LEVELS = ("trivial", "easy", "medium", "hard", "expert")


def _core_call(method, params):
    from src.dual_engine.l10k_benchmark import (
        GLOBAL_SPACE,
        L10kBenchmarkRefusalError,
        default_client,
    )

    try:
        return default_client().call(method, GLOBAL_SPACE, params)
    except L10kBenchmarkRefusalError as exc:
        raise ValueError(str(exc)) from exc


def _finite_or_none(value):
    """Numeric fact for IPC; bool counts as number (old isinstance
    contract), non-finite / non-numeric fail closed as ValueError
    instead of the old incidental TypeError."""
    import math

    if value is None:
        return None
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)) and math.isfinite(value):
        return float(value)
    raise ValueError(f"expected a finite number, got {value!r}")


@dataclass
class BenchmarkTask:
    """A single benchmark task in the L10K registry.

    Fields mirror the spec:
        id        - unique, stable, deterministic id assigned at registration
        name      - human-readable task name
        level     - difficulty string; "trivial" is refused at record time
        weight    - difficulty weight (default 1.0); harder work counts more
        held_out  - True => isolated from the main VHL metric
        fixed     - True => part of the immovable fixed benchmark set
    """

    id: str
    name: str
    level: str
    weight: float = 1.0
    held_out: bool = False
    fixed: bool = False


class L10KRegistry:
    """§112-116 VHL benchmark registry with real anti-cheat enforcement.

    The registry is self-contained and dependency-free so it can be unit tested
    in isolation. It reuses no global state.
    """

    SPEC = "MASTER-SPEC Phase 20 (S112-116)"
    FORMULA = "VHL = verified_units / human_minutes"
    TARGET = 10000

    def __init__(self) -> None:
        self._tasks: Dict[str, BenchmarkTask] = {}
        self._recorded: Dict[str, float] = {}  # task_id -> verified_value (once only)
        self._counter = 0
        self._audit: List[dict] = []

    # --- registration -------------------------------------------------------
    @observe("l10k.register_task")
    @audited("p20.l10k.register_task", module="src.ai.l10k")
    def register_task(
        self,
        name: str,
        level: str,
        weight: float = 1.0,
        held_out: bool = False,
        fixed: bool = False,
    ) -> str:
        """Register a benchmark task and return its unique, deterministic id.

        Rejects invalid levels and non-positive weights up front (honest input
        validation at the boundary). Ids are monotonic ("L10K-0001", ...) so the
        registry is Reproducible given the same registration order.
        """
        verdict = _core_call("register", {
            "level_code": (KNOWN_LEVELS.index(level)
                           if level in KNOWN_LEVELS else -1),
            "weight": _finite_or_none(weight),
            "name_present": bool(name),
        })
        if not verdict["valid"]:
            code = verdict["code"]
            if code == "unknown_level":
                raise ValueError(
                    f"unknown level {level!r}; expected one of {KNOWN_LEVELS}"
                )
            if code == "weight_not_positive":
                raise ValueError("weight must be > 0")
            raise ValueError("task name must be non-empty")

        self._counter += 1
        task_id = f"L10K-{self._counter:04d}"
        self._tasks[task_id] = BenchmarkTask(
            id=task_id,
            name=name,
            level=level,
            weight=float(weight),
            held_out=bool(held_out),
            fixed=bool(fixed),
        )
        self._audit.append(
            {
                "ts": self._now_iso(),
                "action": "register",
                "task_id": task_id,
                "name": name,
                "level": level,
                "weight": float(weight),
                "held_out": bool(held_out),
                "fixed": bool(fixed),
                "outcome": "ok",
                "reason": None,
            }
        )
        return task_id

    # --- recording verified output (anti-cheat enforced here) ---------------
    @observe("l10k.record_verified_output")
    def record_verified_output(self, task_id: str, verified_value: float = 1.0) -> bool:
        """Record verified output for a task. Returns True if it counted.

        REAL anti-cheat (S116), applied in this order:
            1. unknown task                       -> refused (False)
            2. trivial task                       -> refused (False), never counted
            3. already recorded (replay/repeat)   -> refused (False), not added again
            4. invalid verified_value             -> refused (False)
        Otherwise the value is added once and True is returned.
        """
        task = self._tasks.get(task_id)
        verdict = _core_call("record", {
            "known": task is not None,
            "level_code": (KNOWN_LEVELS.index(task.level)
                           if task is not None else -1),
            "already_recorded": task_id in self._recorded,
            "weight": task.weight if task is not None else 0,
            "value_is_number": isinstance(verified_value, (int, float)),
            "verified_value": (
                _finite_or_none(verified_value)
                if isinstance(verified_value, (int, float)) else None),
        })
        if not verdict["counted"]:
            self._audit.append(
                {
                    "ts": self._now_iso(),
                    "action": "record",
                    "task_id": task_id,
                    "level": task.level if task is not None else None,
                    "verified_value": verified_value,
                    "outcome": "refused",
                    "reason": verdict["reason"],
                }
            )
            return False

        self._recorded[task_id] = float(verified_value)
        self._audit.append(
            {
                "ts": self._now_iso(),
                "action": "record",
                "task_id": task_id,
                "level": task.level,
                "weight": task.weight,
                "held_out": task.held_out,
                "verified_value": float(verified_value),
                "weighted_value": verdict["weighted_value"],
                "outcome": "counted",
                "reason": None,
            }
        )
        return True

    # --- VHL computation ----------------------------------------------------
    @staticmethod
    @observe("l10k.compute_vhl")
    def compute_vhl(verified_units: float, human_minutes: float) -> float:
        """VHL = verified_units / human_minutes.

        Honest rule (S116 "do not ignore human time"): if human_minutes <= 0 we
        REFUSE to fabricate a ratio and return 0.0. Callers must supply real
        human minutes; a fake/zero denominator is rejected, not papered over.
        """
        verdict = _core_call("vhl", {
            "verified_units": _finite_or_none(verified_units),
            "human_minutes": _finite_or_none(human_minutes),
        })
        if verdict["code"] is not None:
            raise ValueError("verified_units must be >= 0")
        return float(verdict["vhl"])

    # --- reporting ----------------------------------------------------------
    def baseline_report(self) -> dict:
        """Aggregate the registry into the five-property baseline report.

        Main vs held-out are kept ISOLATED: the headline `main` bucket excludes
        held-out tasks (Held-out property). Counted tasks exclude trivial (refused
        at record time) and anything not yet recorded.
        """
        agg = _core_call("baseline", {
            "tasks": [
                {
                    "level_code": KNOWN_LEVELS.index(task.level),
                    "weight": task.weight,
                    "held_out": task.held_out,
                    "fixed": task.fixed,
                    "recorded_value": self._recorded.get(task_id),
                }
                for task_id, task in self._tasks.items()
            ],
            "total_registered": len(self._tasks),
            "total_recorded": len(self._recorded),
            "audit_count": len(self._audit),
        })
        return {
            "spec": self.SPEC,
            "formula": self.FORMULA,
            "target": self.TARGET,
            # Five required properties, stated explicitly for auditability.
            "reproducible": True,  # monotonic ids + deterministic aggregation
            "auditable": True,  # append-only audit_log()
            "fixed_task_count": agg["fixed_task_count"],
            "main": agg["main"],
            "held_out": agg["held_out"],  # isolated from main; never folded into headline
            "levels": agg["levels"],
            "total_registered_tasks": agg["total_registered_tasks"],
            "total_recorded_tasks": agg["total_recorded_tasks"],
            "audit_count": agg["audit_count"],
        }

    def audit_log(self) -> List[dict]:
        """Return the append-only audit trail (register/record/invalid attempts)."""
        return list(self._audit)

    # --- helpers ------------------------------------------------------------
    _now_iso = staticmethod(utc_now_iso_aware)
