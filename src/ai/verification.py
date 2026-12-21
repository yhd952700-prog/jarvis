"""Verification & Experience Engine — MASTER-SPEC Phase 18 (S78-79).

Implements the two Phase 18 capabilities on top of existing kernels:

S78 Verification Engine
    Maps an execution ``result`` (optionally against ``criteria``) onto one of
    four verdicts:

        VERIFIED  - outcome fully satisfies the (implicit or explicit) goal
        PARTIAL   - outcome mostly satisfies the goal (ratio >= 0.7)
        FAILED    - outcome does not satisfy the goal (ratio < 0.7)
        UNKNOWN   - cannot be determined (no criteria + ambiguous result)

    The matching itself is NOT reimplemented: it reuses the real
    ``Verifier`` from ``src.kernels.execution`` (Execution Kernel), so the
    four-state verdict is a faithful projection of the kernel's
    ``VerifyResult`` / match-score logic onto S78's vocabulary.
    The verdict judgement (flag precedence, thresholds, matched
    count) is the TS core's sole authority
    (``sidecar/src/verification-verdict.ts``, IPC
    ``verification.verdict``, dual-engine 72A); this module is
    the adapter -- typed facts only cross IPC, result/criteria/
    output content stays Python, core unavailable fails closed.

S79 Experience Engine
    Extracts an ``ExperienceEntry`` from a verified outcome and persists it
    into the real ``MemoryKernel`` (``src.kernels.memory``) — never an
    in-memory fake. Entries are tagged (including an ``owner:`` tag) so they
    can be retrieved and re-applied to future missions.

Per S158 (NO FAKE): the experience layer performs genuine store/recall against
the Memory Kernel. The kernel is injected so tests can use a fresh, isolated
instance while still exercising the real kernel code path.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from src._time import utc_now
from enum import Enum
from typing import Any, Dict, List, Optional

from ..kernels.execution import ActionResult, Task, Verifier
from ..kernels.memory import MemoryKernel, MemoryScope, MemoryTier, get_memory_kernel
from .observability import observe
from .audit import audited


# ---------------------------------------------------------------------------
# S78 Verdict
# ---------------------------------------------------------------------------
class Verdict(str, Enum):
    """Four-state verification verdict (S78)."""

    VERIFIED = "verified"
    PARTIAL = "partial"
    FAILED = "failed"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Dual-engine adapter (shape conversion only; judgement is the TS core)
# ---------------------------------------------------------------------------
# S78 verdict judgement lives ONLY in
# sidecar/src/verification-verdict.ts (IPC verification.verdict,
# global_legacy). The former Python judgement in this module
# (success-flag precedence, no-criteria mapping, explicit-failure
# short-circuit, 0.7 partial threshold, matched-count rounding)
# was deleted; this adapter only encodes typed facts, runs the
# execution-kernel matching, and renders reason text locally.
# Result/criteria/output content, criteria keys, mismatch detail
# lines and owner names never cross IPC. Core unavailable fails
# closed: the call raises, no verdict is fabricated.

_REASON_TEXT = {
    "no_criteria_success":
        "no criteria: result marked successful -> VERIFIED",
    "no_criteria_failed":
        "no criteria: result marked failed -> FAILED",
    "no_criteria_ambiguous":
        "no criteria and result success is ambiguous -> UNKNOWN",
    "criteria_failed":
        "criteria provided but result marked failed -> FAILED",
}


def _verdict_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.verification_verdict import (
        GLOBAL_SPACE,
        default_client,
    )

    return default_client().call(method, GLOBAL_SPACE, facts)


def _score_fact(raw: Any) -> dict[str, Any]:
    """Kernel score -> typed fact: float() conversion outcome."""
    try:
        value = float(raw)
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        return {"error": type(exc).__name__, "kind": "finite",
                "value": None, "neg_zero": False}
    if value != value:
        kind, num = "nan", None
    elif value in (float("inf"), float("-inf")):
        kind, num = ("inf" if value > 0 else "-inf"), None
    else:
        kind, num = "finite", value
    return {"error": None, "kind": kind, "value": num,
            "neg_zero": value == 0.0 and math.copysign(1.0, value) < 0}


def _score_value(fact: Optional[dict[str, Any]]) -> float:
    if fact is None:
        return 0.0
    kind = fact.get("kind")
    if kind == "nan":
        return float("nan")
    if kind == "inf":
        return float("inf")
    if kind == "-inf":
        return float("-inf")
    if fact.get("neg_zero"):
        return -0.0
    return float(fact.get("value") or 0.0)


def _verdict_raise(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}.get(
                   error, ValueError)(
                       f"verification verdict conversion failed: {error}")


class VerificationEngine:
    """Maps a result onto a four-state verdict, reusing the Execution Kernel.

    The verdict judgement itself is the TS core's sole authority
    (see adapter note above); matching stays with the kernel
    ``Verifier`` so criteria/output content never leaves Python.
    """

    def __init__(self, verifier: Optional[Verifier] = None):
        # Reuse the real kernel verifier rather than reimplementing matching.
        self._verifier = verifier or Verifier()

    @observe("verification.verify")
    @audited("p18.verification.verify", module="src.ai.verification")
    def verify(self, result: dict[str, Any], criteria: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        """Verify ``result`` against optional ``criteria``.

        Returns a dict: ``{"verdict", "score", "reasons"}``.
        Judgement rules are the TS core's (dual-engine 72A);
        this adapter supplies typed facts and renders reasons.
        """
        is_dict = isinstance(result, dict)
        precheck = _verdict_call("precheck", {
            "is_dict": is_dict,
            "has_success": is_dict and "success" in result,
            "success_truthy": bool(result["success"])
            if is_dict and "success" in result else False,
            "has_failed": is_dict and "failed" in result,
            "failed_truthy": bool(result["failed"])
            if is_dict and "failed" in result else False,
            "has_criteria": bool(criteria),
        })
        if precheck.get("action") != "match":
            return {
                "verdict": Verdict(precheck["verdict"]),
                "score": _score_value(precheck.get("score")),
                "reasons": [_REASON_TEXT[precheck["reason_kind"]]],
            }

        # Criteria provided and not explicitly failed: reuse the
        # kernel Verifier for real matching (content stays local).
        output = result.get("output", result) if is_dict else result
        task = Task(
            id="verify",
            goal_id="verify",
            name="verify",
            description="verification",
            capability_id="verify",
        )
        action_result = ActionResult(
            action_id="verify",
            success=True,
            output=output,
        )
        vresult = self._verifier.verify(task, action_result, criteria)

        verdict = _verdict_call("verdict", {
            "score": _score_fact(vresult.score),
            "criteria_count": len(criteria),
        })
        _verdict_raise(verdict)
        score = _score_value(verdict.get("score"))
        outcome = Verdict(verdict["verdict"])
        reasons = [
            f"criteria matched {int(verdict['matched_count'])}/"
            f"{len(criteria)} (score={score:.2f}) -> {outcome.value}"
        ]
        if vresult.details:
            for key, detail in vresult.details.items():
                if detail != "match":
                    reasons.append(f"{key}: {detail}")
        return {"verdict": outcome, "score": score, "reasons": reasons}


# ---------------------------------------------------------------------------
# S79 Experience Engine
# ---------------------------------------------------------------------------
@dataclass
class ExperienceEntry:
    """A single learned experience extracted from a verified outcome (S79)."""

    id: str
    summary: str
    verdict: str
    context: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utc_now)
    owner: str = "system"

    def to_payload(self) -> Dict[str, Any]:
        """Serialize to a JSON-friendly dict for the memory kernel."""
        return {
            "__type__": "experience",
            "id": self.id,
            "summary": self.summary,
            "verdict": self.verdict,
            "context": self.context,
            "tags": list(self.tags),
            "owner": self.owner,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_payload(cls, payload: Dict[str, Any]) -> "ExperienceEntry":
        """Reconstruct an ExperienceEntry from a memory-kernel payload."""
        return cls(
            id=payload["id"],
            summary=payload["summary"],
            verdict=payload["verdict"],
            context=payload.get("context", {}),
            tags=list(payload.get("tags", [])),
            created_at=datetime.fromisoformat(payload["created_at"]),
            owner=payload.get("owner", "system"),
        )


class ExperienceEngine:
    """Extracts and persists experiences via the real Memory Kernel (S79)."""

    # Tag automatically applied to every stored experience so retrieval can
    # distinguish experience entries from other memory content.
    _TYPE_TAG = "experience"

    def __init__(
        self,
        memory_kernel: Optional[MemoryKernel] = None,
        space_id: str = "",
    ):
        # Real kernel; defaults to the global singleton but is injectable for
        # isolated, deterministic tests. Either way store/recall go through
        # the actual MemoryKernel implementation (never a fake dict).
        self._memory = memory_kernel or get_memory_kernel()
        #: B-11：经验记忆所属 Space；空 = global_legacy 桶。
        self._space_id = str(space_id or "").strip()

    @observe("experience.extract")
    def extract(
        self, verdict_result: Dict[str, Any], context: Dict[str, Any]
    ) -> ExperienceEntry:
        """Extract an ExperienceEntry from a verification result + context."""
        verdict = verdict_result.get("verdict")
        if isinstance(verdict, Verdict):
            verdict = verdict.value
        summary = context.get("summary") or f"verdict={verdict}"
        return ExperienceEntry(
            id=context.get("id") or f"exp-{uuid.uuid4().hex[:12]}",
            summary=summary,
            verdict=verdict if verdict is not None else Verdict.UNKNOWN.value,
            context=context,
            tags=list(context.get("tags", [])),
            created_at=datetime.now(timezone.utc),
            owner=context.get("owner", "system"),
        )

    @observe("experience.store")
    def store(self, entry: ExperienceEntry, owner: Optional[str] = None, tags: Optional[List[str]] = None) -> bool:
        """Persist an experience to the memory kernel.

        The entry is tagged with its own tags plus a derived ``owner:<name>``
        tag and the ``experience`` type tag. Returns True on successful store.
        """
        owner = owner or entry.owner or "system"
        merged_tags = set(entry.tags)
        if tags:
            merged_tags.update(tags)
        merged_tags.add(self._TYPE_TAG)
        merged_tags.add(f"owner:{owner}")

        # Persist the full tag set (incl. owner:/experience) in the payload so
        # a later retrieve() reconstructs the complete tag set, not just the
        # entry's own tags.
        entry.tags = sorted(merged_tags)
        self._memory.store(
            key=f"experience:{entry.id}",
            value=entry.to_payload(),
            tier=MemoryTier.LONG_TERM,
            scope=MemoryScope.L1,
            tags=merged_tags,
            space_id=self._space_id or None,
        )
        return True

    def retrieve(self, tags: Optional[List[str]] = None) -> List[ExperienceEntry]:
        """Retrieve experiences, optionally filtered by tag (subset match).

        Reads the real memory kernel via ``scope_filter`` (L0 = all scopes) and
        deserializes every entry tagged as an experience. When ``tags`` are
        supplied, only entries whose tags are a superset are returned.
        """
        wanted = set(tags) if tags else set()
        entries = self._memory.scope_filter(
            MemoryScope.L0, space_id=self._space_id or None
        )
        results: List[ExperienceEntry] = []
        for entry in entries:
            value = entry.value
            if not isinstance(value, dict) or value.get("__type__") != "experience":
                continue
            if wanted and not wanted.issubset(entry.tags):
                continue
            results.append(ExperienceEntry.from_payload(value))
        # Newest first.
        results.sort(key=lambda e: e.created_at, reverse=True)
        return results


__all__ = [
    "Verdict",
    "VerificationEngine",
    "ExperienceEntry",
    "ExperienceEngine",
]
