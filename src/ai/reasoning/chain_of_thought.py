"""Chain-of-Thought (CoT) reasoning module.

Implements step-by-step reasoning generation with trace recording,
self-correction, confidence scoring, and multiple reasoning strategies.

The module provides a structured approach to deliberative thinking,
where each reasoning step builds on previous ones and can be
inspected, scored, and corrected.

Judgement (confidence clamping, strategy/metadata
picks, premise membership first-error, correction
target gate, finalize default premise filtering
and confidence picks with contradiction discount,
contradiction severity, type-weighted
auto-confidence, steps-by-type selection, trace
premise numbering) sole authority is the TS core
``sidecar/src/reasoning-chain-of-thought-judgement.ts``
(IPC ``reasoning.chain_of_thought``, global_legacy
envelope -- this module does not touch
account/Space); the former Python judgement was
deleted (dual-engine 290A). This module is a
thin adapter probing only (list copy, dict
membership, lower(), substring and overlap
counts, equality, truthiness, formatting),
typed facts cross IPC, content/premise/step-id
text never crosses IPC and is refilled locally,
and a core outage fails closed. Narrowing
registered: validated premises containers are
list/tuple and confidence values are exact
int/float/bool (the annotated shapes; arbitrary
iterables/numeric objects with evil hooks are
refused, no production caller passes them).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import time
import uuid


class ReasoningStrategy(str, Enum):
    """Supported reasoning strategies."""

    ANALYTICAL = "analytical"
    """Systematic, logical breakdown of problems into parts."""

    CREATIVE = "creative"
    """Divergent thinking, exploring multiple possibilities."""

    CRITICAL = "critical"
    """Evaluative, questioning assumptions and identifying flaws."""


class StepType(str, Enum):
    """Types of reasoning steps."""

    PREMISE = "premise"
    """A starting assumption or known fact."""

    INFERENCE = "inference"
    """A conclusion drawn from previous steps."""

    SUB_CONCLUSION = "sub_conclusion"
    """An intermediate conclusion."""

    CORRECTION = "correction"
    """A correction to a previous step."""

    FINAL_CONCLUSION = "final_conclusion"
    """The final answer or decision."""


@dataclass
class ReasoningStep:
    """A single step in a chain-of-thought reasoning process.

    Attributes:
        step_id: Unique identifier for this step.
        step_type: The type of reasoning step.
        content: The textual content of this step.
        premises: IDs of steps this step is based on.
        confidence: Confidence score (0.0 - 1.0) for this step.
        justification: Why this step follows from its premises.
        strategy: Which reasoning strategy produced this step.
        metadata: Additional key-value metadata.
        created_at: Timestamp when the step was created.
    """

    step_id: str
    step_type: StepType
    content: str
    premises: List[str] = field(default_factory=list)
    confidence: float = 0.5
    justification: str = ""
    strategy: ReasoningStrategy = ReasoningStrategy.ANALYTICAL
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    def __repr__(self) -> str:
        from src.common.trace_value import judged_enum_value
        return (f"ReasoningStep(step_id={self.step_id!r}, "
                f"step_type={judged_enum_value(self.step_type, [t.value for t in StepType])!r})")

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the step to a dictionary (trace_value judged)."""
        from src.common.trace_value import (
            judged_enum_value, judged_epoch_or_none, judged_id_list,
            judged_metadata, judged_ratio_or_none,
            judged_step_id_or_none, judged_text_or_none)
        return {
            "step_id": judged_step_id_or_none(self.step_id),
            "step_type": judged_enum_value(
                self.step_type, [t.value for t in StepType]),
            "content": judged_text_or_none(self.content),
            "premises": judged_id_list(self.premises),
            "confidence": judged_ratio_or_none(self.confidence),
            "justification": judged_text_or_none(self.justification),
            "strategy": judged_enum_value(
                self.strategy, [t.value for t in ReasoningStrategy]),
            "metadata": judged_metadata(self.metadata),
            "created_at": judged_epoch_or_none(self.created_at),
        }


@dataclass
class Contradiction:
    """Represents a detected contradiction between two steps."""

    step_a_id: str
    step_b_id: str
    description: str
    severity: float  # 0.0 - 1.0

    def __repr__(self) -> str:
        return (f"Contradiction(step_a_id={self.step_a_id!r}, "
                f"step_b_id={self.step_b_id!r})")

    def to_dict(self) -> Dict[str, Any]:
        from src.common.trace_value import (
            judged_ratio_or_none, judged_step_id_or_none,
            judged_text_or_none)
        return {
            "step_a_id": judged_step_id_or_none(self.step_a_id),
            "step_b_id": judged_step_id_or_none(self.step_b_id),
            "description": judged_text_or_none(self.description),
            "severity": judged_ratio_or_none(self.severity),
        }


@dataclass
class ChainOfThoughtResult:
    """Result of a chain-of-thought reasoning process.

    Attributes:
        steps: All reasoning steps in order.
        final_conclusion: The final conclusion step, if reached.
        overall_confidence: Aggregated confidence across the chain.
        contradictions: Detected contradictions between steps.
        strategy: The primary reasoning strategy used.
        duration_ms: Total time spent reasoning.
    """

    steps: List[ReasoningStep]
    final_conclusion: Optional[ReasoningStep]
    overall_confidence: float
    contradictions: List[Contradiction]
    strategy: ReasoningStrategy
    duration_ms: float

    def __repr__(self) -> str:
        return (f"ChainOfThoughtResult(steps={len(self.steps) if type(self.steps) in (list, tuple) else 0!r}, "
                f"contradictions={len(self.contradictions) if type(self.contradictions) in (list, tuple) else 0!r})")

    def to_dict(self) -> Dict[str, Any]:
        from src.common.trace_value import (
            judged_duration_ms_or_none, judged_enum_value,
            judged_ratio_or_none)
        steps = self.steps if isinstance(self.steps, (list, tuple)) else []
        contradictions = self.contradictions \
            if isinstance(self.contradictions, (list, tuple)) else []
        return {
            "steps": [s.to_dict() for s in steps
                      if isinstance(s, ReasoningStep)],
            "final_conclusion": (
                self.final_conclusion.to_dict()
                if isinstance(self.final_conclusion, ReasoningStep)
                else None
            ),
            "overall_confidence": judged_ratio_or_none(
                self.overall_confidence),
            "contradictions": [c.to_dict() for c in contradictions
                               if isinstance(c, Contradiction)],
            "strategy": judged_enum_value(
                self.strategy, [t.value for t in ReasoningStrategy]),
            "duration_ms": judged_duration_ms_or_none(self.duration_ms),
        }


def _judge(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import (
        reasoning_chain_of_thought_judgement as contract,
    )

    return contract.judge(
        method, contract.GLOBAL_SPACE, facts)


def _numeric_fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact; text never crosses IPC."""
    if type(value) is bool:
        return {"t": "bool", "v": value}
    if type(value) is int:
        return {"t": "int", "text": str(value)}
    if type(value) is float:
        if value != value:
            return {"t": "nan"}
        if value in (float("inf"), float("-inf")):
            return {"t": "inf", "sign": 1 if value > 0 else -1}
        return {"t": "float", "v": value}
    if type(value) is complex:
        return {"t": "complex",
                "re": _numeric_fact(value.real),
                "im": _numeric_fact(value.imag)}
    return {"t": "other", "type_name": type(value).__name__}


def _numeric_value(fact: dict[str, Any]) -> Any:
    """Refill a TS numeric verdict locally."""
    if fact["t"] == "complex":
        return complex(_numeric_value(fact["re"]),
                       _numeric_value(fact["im"]))
    if fact["t"] == "bool":
        return fact["v"]
    if fact["t"] == "int":
        return int(fact["text"])
    if fact["t"] == "nan":
        return float("nan")
    if fact["t"] == "inf":
        return float("inf") * fact["sign"]
    return float(fact["v"])


_NEGATION_PAIRS = [
    ("is true", "is false"),
    ("are true", "are false"),
    ("is correct", "is incorrect"),
    ("is right", "is wrong"),
    ("is possible", "is impossible"),
    ("can", "cannot"),
    ("will", "will not"),
    ("does", "does not"),
    ("has", "does not have"),
]


def _phrase_in(phrase: str, text: str) -> bool:
    """Word-boundary phrase probe: ``all`` never matches
    inside ``small``, ``no`` never inside ``know``."""
    import re
    return re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


_QUANTIFIER_PAIRS = [
    ("all", "no"),
    ("every", "none"),
    ("always", "never"),
    ("all", "some not"),
    ("every", "not every"),
]


def _judged_strategy(value: Any) -> ReasoningStrategy:
    """Exact enum keeps; wrapped/leet spellings read the true
    word, garbage refuses (reasoning-check-b)."""
    if type(value) is ReasoningStrategy:
        return value
    from src.common.reasoning_value import shadow_enum_value_or_none
    judged = shadow_enum_value_or_none(
        value, [s.value for s in ReasoningStrategy])
    if judged is None:
        raise ValueError("strategy must be a reasoning strategy")
    return ReasoningStrategy(judged)


class ChainOfThought:
    """Chain-of-Thought reasoning engine.

    Builds a step-by-step reasoning chain with trace recording,
    self-correction via contradiction detection, and per-step
    confidence scoring. Supports multiple reasoning strategies.

    Usage::

        cot = ChainOfThought(strategy=ReasoningStrategy.ANALYTICAL)
        cot.add_premise("All humans are mortal")
        cot.add_premise("Socrates is human")
        cot.add_inference(
            "Socrates is mortal",
            premises=[cot.steps[0].step_id, cot.steps[1].step_id],
            justification="syllogism",
            confidence=0.95,
        )
        result = cot.finalize("Socrates is mortal")
    """

    def __init__(
        self,
        strategy: ReasoningStrategy = ReasoningStrategy.ANALYTICAL,
        min_confidence: float = 0.0,
    ):
        """Initialize the CoT engine.

        Args:
            strategy: The default reasoning strategy.
            min_confidence: Minimum confidence to consider a step valid.
        """
        self.strategy = _judged_strategy(strategy)
        if type(min_confidence) not in (int, float) or \
                min_confidence != min_confidence or \
                min_confidence in (float("inf"), float("-inf")):
            raise ValueError("min_confidence must be finite")
        self.min_confidence = max(0.0, min(1.0, float(min_confidence)))
        self._steps: List[ReasoningStep] = []
        self._step_index: Dict[str, ReasoningStep] = {}
        self._start_time: float = time.time()

    # ------------------------------------------------------------------
    # Step creation
    # ------------------------------------------------------------------

    def add_premise(
        self,
        content: str,
        confidence: float = 1.0,
        source: str = "given",
    ) -> ReasoningStep:
        """Add a premise (starting fact/assumption) to the chain.

        Args:
            content: The premise text.
            confidence: How confident we are in this premise (0-1).
            source: Where this premise came from.

        Returns:
            The created ReasoningStep.
        """
        step = self._create_step(
            step_type=StepType.PREMISE,
            content=content,
            premises=[],
            confidence=confidence,
            justification=f"premise from {source}",
            metadata={"source": source},
        )
        return step

    def add_inference(
        self,
        content: str,
        premises: List[str],
        justification: str = "",
        confidence: float = 0.7,
        strategy: Optional[ReasoningStrategy] = None,
    ) -> ReasoningStep:
        """Add an inference step based on previous steps.

        Args:
            content: The inferred conclusion.
            premises: IDs of premise steps this inference is based on.
            justification: Why this inference follows.
            confidence: Confidence in this inference (0-1).
            strategy: Override the default strategy for this step.

        Returns:
            The created ReasoningStep.
        """
        self._validate_premises(premises)
        # Probe only, in the old order: strategy
        # truthiness; the pick is the TS core's.
        probe_error: Exception | None = None
        try:
            truthy = bool(strategy)
        except Exception as exc:
            probe_error = exc
            facts: dict[str, Any] = {
                "strategy_probe": {"outcome": "error"}}
        else:
            facts = {"strategy_probe": {
                "outcome": "value", "truthy": truthy}}
        verdict = _judge("inference_strategy", facts)
        if verdict.get("pick") == "raise_probe":
            raise probe_error  # type: ignore[misc]
        resolved = _judged_strategy(strategy) \
            if verdict["pick"] == "given" else self.strategy
        step = self._create_step(
            step_type=StepType.INFERENCE,
            content=content,
            premises=premises,
            confidence=confidence,
            justification=justification,
            strategy=resolved,
        )
        return step

    def add_sub_conclusion(
        self,
        content: str,
        premises: List[str],
        justification: str = "",
        confidence: float = 0.8,
    ) -> ReasoningStep:
        """Add a sub-conclusion (intermediate result) to the chain.

        Args:
            content: The sub-conclusion text.
            premises: IDs of supporting steps.
            justification: Why this sub-conclusion holds.
            confidence: Confidence score (0-1).

        Returns:
            The created ReasoningStep.
        """
        self._validate_premises(premises)
        step = self._create_step(
            step_type=StepType.SUB_CONCLUSION,
            content=content,
            premises=premises,
            confidence=confidence,
            justification=justification,
        )
        return step

    def add_correction(
        self,
        target_step_id: str,
        corrected_content: str,
        reason: str,
        confidence: float = 0.8,
    ) -> ReasoningStep:
        """Add a correction to a previous step.

        Self-correction is a key feature: when the reasoner detects
        a flaw in its own reasoning, it can issue a correction step
        rather than silently backtracking.

        Args:
            target_step_id: The step being corrected.
            corrected_content: The corrected version.
            reason: Why the correction is needed.
            confidence: Confidence in the correction (0-1).

        Returns:
            The correction ReasoningStep.
        """
        # Probe only: dict membership; the gate
        # verdict is the TS core's.
        probe_error: Exception | None = None
        try:
            present = target_step_id in self._step_index
        except Exception as exc:
            probe_error = exc
            outcome = "error"
        else:
            outcome = "present" if present else "absent"
        verdict = _judge(
            "correction_target", {"outcome": outcome})
        if verdict.get("pick") == "raise_probe":
            raise probe_error  # type: ignore[misc]
        if verdict.get("pick") == "raise_unknown":
            raise ValueError(f"Unknown step id: {target_step_id}")

        step = self._create_step(
            step_type=StepType.CORRECTION,
            content=corrected_content,
            premises=[target_step_id],
            confidence=confidence,
            justification=f"Correction to step {target_step_id}: {reason}",
            metadata={
                "corrects": target_step_id,
                "reason": reason,
                "original": self._step_index[target_step_id].content,
            },
        )
        return step

    # ------------------------------------------------------------------
    # Finalization
    # ------------------------------------------------------------------

    def finalize(
        self,
        conclusion: str,
        premises: Optional[List[str]] = None,
        justification: str = "",
        confidence: Optional[float] = None,
    ) -> ChainOfThoughtResult:
        """Finalize the reasoning chain with a final conclusion.

        Args:
            conclusion: The final conclusion text.
            premises: IDs of supporting steps (defaults to all steps).
            justification: Why the conclusion follows.
            confidence: Override overall confidence (auto-computed if None).

        Returns:
            A ChainOfThoughtResult summarizing the full reasoning chain.
        """
        if any(s.step_type is StepType.FINAL_CONCLUSION
               for s in self._steps):
            raise ValueError("chain already finalized")
        # reasoning-check-b: overall confidence override
        # rode raw (2.0/-1.0/nan/inf/True) beside the clamped
        # step/to_dict faces.  Finite clamps like the step
        # face; bool/non-finite refuse before finalizing.
        if confidence is not None and (
                type(confidence) is bool
                or (type(confidence) is float
                    and confidence != confidence)
                or confidence in (float("inf"), float("-inf"))):
            raise ValueError("confidence must be finite")
        if type(confidence) in (int, float):
            confidence = max(0.0, min(1.0, float(confidence)))
        if premises is not None:
            self._validate_premises(premises)
            premises = list(dict.fromkeys(premises))
        # Probe only: correction/final equality per step
        # when premises default; the filter pick
        # is the TS core's.
        if premises is None:
            is_correction = [
                s.step_type in (StepType.CORRECTION,
                                StepType.FINAL_CONCLUSION)
                for s in self._steps
            ]
            verdict = _judge("finalize_premises", {
                "premises_is_none": True,
                "is_correction": is_correction,
            })
            chosen = [self._steps[i].step_id
                      for i in verdict["indices"]]
        else:
            _judge("finalize_premises", {
                "premises_is_none": False,
                "is_correction": [],
            })
            chosen = premises

        step_confidence = confidence \
            if confidence is not None else self._auto_confidence()
        final_step = self._create_step(
            step_type=StepType.FINAL_CONCLUSION,
            content=conclusion,
            premises=chosen,
            confidence=step_confidence,
            justification=justification,
        )

        contradictions = self.detect_contradictions()
        if confidence is not None:
            overall_facts: dict[str, Any] = {
                "confidence_present": True,
                "confidence": _numeric_fact(confidence),
                "auto": None,
            }
        else:
            overall_facts = {
                "confidence_present": False,
                "confidence": None,
                "auto": _numeric_fact(self._auto_confidence()),
            }
        overall_facts["severities"] = [
            c.severity for c in contradictions]
        verdict = _judge("finalize_overall", overall_facts)
        if verdict.get("pick") == "raise_overflow":
            raise OverflowError(
                "int too large to convert to float")
        if verdict.get("pick") == "raise_confidence_arith":
            raise TypeError(
                "can't multiply sequence by non-int of "
                "type 'float'"
                if verdict["type_name"] in (
                    "str", "list", "tuple", "bytes",
                    "bytearray")
                else "unsupported operand type(s) for *: "
                f"'{verdict['type_name']}' and 'float'")
        overall_conf = _numeric_value(verdict["value"])

        duration = (time.time() - self._start_time) * 1000

        return ChainOfThoughtResult(
            steps=list(self._steps),
            final_conclusion=final_step,
            overall_confidence=round(overall_conf, 4),
            contradictions=contradictions,
            strategy=self.strategy,
            duration_ms=round(duration, 2),
        )

    # ------------------------------------------------------------------
    # Self-correction: contradiction detection
    # ------------------------------------------------------------------

    def detect_contradictions(self) -> List[Contradiction]:
        """Detect contradictions between steps in the chain.

        Uses heuristic-based detection:
        - Direct negation patterns (e.g., "X is true" vs "X is false")
        - Conflicting quantitative claims
        - Mutually exclusive categories

        Returns:
            List of detected Contradiction objects.
        """
        # Probe only, in the old order: step-type
        # membership, then lower() per included
        # step. Severity verdicts are the TS
        # core's; content text stays local.
        contents: list[tuple[str, str]] = []
        probe_error: Exception | None = None
        try:
            for s in self._steps:
                if s.step_type in (StepType.PREMISE,
                                   StepType.INFERENCE,
                                   StepType.SUB_CONCLUSION):
                    lowered = s.content.lower()
                    if type(lowered) is not str:
                        raise TypeError(
                            "step content must lower to str")
                    # reasoning-check-b: shadow spellings
                    # (fullwidth, double space, isn't, leet
                    # fa1se) are the same claim; fold before
                    # the phrase probe, severity stays TS.
                    import unicodedata

                    from src.common.retention_value import (
                        shadow_word)
                    folded = " ".join(unicodedata.normalize(
                        "NFKC", lowered).split())
                    folded = folded.replace(
                        "isn't true", "is false").replace(
                        "isnt true", "is false").replace(
                        "is not true", "is false").replace(
                        "aren't true", "are false").replace(
                        "arent true", "are false").replace(
                        "are not true", "are false").replace(
                        "is not correct", "is incorrect")
                    folded = " ".join(
                        shadow_word(token)
                        if any(ch.isdigit() for ch in token)
                        else token
                        for token in folded.split(" "))
                    contents.append((s.step_id, folded))
        except Exception as exc:
            probe_error = exc
        if probe_error is not None:
            verdict = _judge("detect_contradictions", {
                "probe_error": True,
                "contents_count": 0,
                "pairs": [],
            })
            if verdict.get("pick") == "raise_probe":
                raise probe_error
            raise probe_error

        pairs: list[dict[str, Any]] = []
        for i in range(len(contents)):
            for j in range(i + 1, len(contents)):
                text_a = contents[i][1]
                text_b = contents[j][1]
                negation = []
                for pos, neg in _NEGATION_PAIRS:
                    pos_a = _phrase_in(pos, text_a)
                    neg_b = _phrase_in(neg, text_b)
                    neg_a = _phrase_in(neg, text_a)
                    pos_b = _phrase_in(pos, text_b)
                    overlap_ab = None
                    if pos_a and neg_b:
                        words_a = set(
                            text_a.replace(pos, "").split())
                        words_b = set(
                            text_b.replace(neg, "").split())
                        overlap_ab = len(words_a & words_b) >= 2
                    overlap_ba = None
                    if neg_a and pos_b:
                        words_a = set(
                            text_a.replace(neg, "").split())
                        words_b = set(
                            text_b.replace(pos, "").split())
                        overlap_ba = len(words_a & words_b) >= 2
                    negation.append({
                        "pos_a": pos_a,
                        "neg_b": neg_b,
                        "neg_a": neg_a,
                        "pos_b": pos_b,
                        "overlap_ab": overlap_ab,
                        "overlap_ba": overlap_ba,
                    })
                quantifier = []
                for q1, q2 in _QUANTIFIER_PAIRS:
                    quantifier.append({
                        "q1_a": _phrase_in(q1, text_a),
                        "q2_b": _phrase_in(q2, text_b),
                        "q2_a": _phrase_in(q2, text_a),
                        "q1_b": _phrase_in(q1, text_b),
                    })
                pairs.append({
                    "a": i,
                    "b": j,
                    "negation": negation,
                    "quantifier": quantifier,
                })
        verdict = _judge("detect_contradictions", {
            "probe_error": False,
            "contents_count": len(contents),
            "pairs": pairs,
        })
        return [
            Contradiction(
                step_a_id=contents[item["a"]][0],
                step_b_id=contents[item["b"]][0],
                description="Potential contradiction detected",
                severity=item["severity"],
            )
            for item in verdict["contradictions"]
        ]

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    @property
    def steps(self) -> List[ReasoningStep]:
        """Get all steps in order."""
        return list(self._steps)

    @property
    def step_count(self) -> int:
        """Number of steps in the chain."""
        return len(self._steps)

    def get_step(self, step_id: str) -> Optional[ReasoningStep]:
        """Get a step by its ID."""
        return self._step_index.get(step_id)

    def steps_by_type(self, step_type: StepType) -> List[ReasoningStep]:
        """Get all steps of a given type."""
        # Probe only: equality per step; the
        # selection is the TS core's.
        matches = [s.step_type == step_type for s in self._steps]
        verdict = _judge(
            "steps_by_type", {"matches": matches})
        return [self._steps[i] for i in verdict["indices"]]

    def trace(self) -> str:
        """Generate a human-readable reasoning trace.

        Returns:
            A formatted string showing the full reasoning chain.
        """
        # Probe only, in the old order per step:
        # formatting, premises truthiness and
        # premise equality search (stopping at
        # the first match), justification
        # truthiness. Line inclusion and premise
        # numbering are the TS core's.
        heads: list[str] = []
        justifications: list[Any] = []
        step_facts: list[dict[str, Any]] = []
        probe_error: Exception | None = None
        try:
            from src.common.trace_value import (
                judged_enum_value, judged_ratio_or_none,
                judged_text_or_none)
            for i, step in enumerate(self._steps, 1):
                step_type = judged_enum_value(
                    step.step_type, [t.value for t in StepType]) or "unknown"
                prefix = f"[{i}] ({step_type})"
                confidence = judged_ratio_or_none(step.confidence)
                conf = (f"[conf={confidence:.2f}]"
                        if confidence is not None else "[conf=?]")
                content = judged_text_or_none(step.content) or ""
                heads.append(f"{prefix} {conf} {content}")
                premises_truthy = bool(step.premises)
                premise_matches: list[list[bool]] = []
                if premises_truthy:
                    for pid in step.premises:
                        matches = []
                        for s in self._steps:
                            matched = s.step_id == pid
                            matches.append(matched)
                            if matched:
                                break
                        premise_matches.append(matches)
                justification_truthy = bool(step.justification)
                justifications.append(judged_text_or_none(step.justification) or "")
                step_facts.append({
                    "premises_truthy": premises_truthy,
                    "justification_truthy": justification_truthy,
                    "premise_matches": premise_matches,
                })
        except Exception as exc:
            probe_error = exc
        if probe_error is not None:
            verdict = _judge("trace_plan", {
                "probe_error": True,
                "steps": [],
            })
            if verdict.get("pick") == "raise_probe":
                raise probe_error
            raise probe_error
        verdict = _judge("trace_plan", {
            "probe_error": False,
            "steps": step_facts,
        })
        lines = []
        for head, justification, plan in zip(
                heads, justifications, verdict["steps"],
                strict=True):
            lines.append(head)
            if plan["include_premises"]:
                premise_nums = [
                    str(n) for n in plan["premise_numbers"]]
                lines.append(
                    f"     ↳ based on steps: "
                    f"{', '.join(premise_nums)}")
            if plan["include_justification"]:
                lines.append(f"     ↳ reason: {justification}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _create_step(
        self,
        step_type: StepType,
        content: str,
        premises: List[str],
        confidence: float,
        justification: str,
        strategy: Optional[ReasoningStrategy] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ReasoningStep:
        """Create and register a new reasoning step."""
        step_id = f"cot_{uuid.uuid4().hex[:8]}"
        # Probe only, in the old order, stopping
        # at the first potential refusal: list
        # copy, confidence shape, strategy
        # truthiness, metadata truthiness. The
        # clamp and picks are the TS core's.
        placeholder = {"outcome": "error"}
        errors: dict[str, Exception] = {}
        pending: Exception | None = None
        try:
            premises_copy = list(premises)
        except Exception as exc:
            errors["list"] = exc
            verdict = _judge("create_step", {
                "list_outcome": "error",
                "confidence": _numeric_fact(confidence),
                "strategy_probe": placeholder,
                "metadata_probe": placeholder,
            })
            pending = errors[verdict["probe"]] \
                if verdict.get("pick") == "raise_probe" else exc
        if pending is not None:
            raise pending
        confidence_fact = _numeric_fact(confidence)
        if confidence_fact["t"] in ("other", "complex"):
            verdict = _judge("create_step", {
                "list_outcome": "value",
                "confidence": confidence_fact,
                "strategy_probe": placeholder,
                "metadata_probe": placeholder,
            })
            if verdict.get("pick") == "raise_confidence":
                raise TypeError(
                    "'<' not supported between instances of "
                    f"'{verdict['type_name']}' and 'float'")
            raise TypeError("confidence must be numeric")
        pending = None
        try:
            strategy_truthy = bool(strategy)
        except Exception as exc:
            errors["strategy"] = exc
            verdict = _judge("create_step", {
                "list_outcome": "value",
                "confidence": confidence_fact,
                "strategy_probe": placeholder,
                "metadata_probe": placeholder,
            })
            pending = errors[verdict["probe"]] \
                if verdict.get("pick") == "raise_probe" else exc
        if pending is not None:
            raise pending
        pending = None
        try:
            metadata_truthy = bool(metadata)
        except Exception as exc:
            errors["metadata"] = exc
            verdict = _judge("create_step", {
                "list_outcome": "value",
                "confidence": confidence_fact,
                "strategy_probe": {
                    "outcome": "value",
                    "truthy": strategy_truthy,
                },
                "metadata_probe": placeholder,
            })
            pending = errors[verdict["probe"]] \
                if verdict.get("pick") == "raise_probe" else exc
        if pending is not None:
            raise pending
        verdict = _judge("create_step", {
            "list_outcome": "value",
            "confidence": confidence_fact,
            "strategy_probe": {
                "outcome": "value", "truthy": strategy_truthy},
            "metadata_probe": {
                "outcome": "value", "truthy": metadata_truthy},
        })
        from src.common.reasoning_value import (
            MAX_ITEMS, reasoning_text_or_none)
        from src.common.trace_value import judged_metadata
        if len(self._steps) >= MAX_ITEMS:
            raise ValueError("reasoning step cap reached")
        judged_content = reasoning_text_or_none(
            content, required=True)
        if judged_content is None:
            raise ValueError("step content must be judged text")
        if float(verdict["confidence"]) < self.min_confidence:
            raise ValueError("step confidence below min_confidence")
        content = judged_content
        justification = reasoning_text_or_none(justification) or ""
        if metadata_truthy:
            metadata = judged_metadata(metadata)
        step = ReasoningStep(
            step_id=step_id,
            step_type=step_type,
            content=content,
            premises=premises_copy,
            confidence=float(verdict["confidence"]),
            justification=justification,
            strategy=strategy
            if verdict["strategy_pick"] == "given"
            else self.strategy,
            metadata=metadata
            if verdict["metadata_pick"] == "given" else {},
        )
        self._steps.append(step)
        self._step_index[step_id] = step
        return step

    def _validate_premises(self, premise_ids: List[str]) -> None:
        """Validate that all premise IDs exist in the chain."""
        # Probe only, in the old order, stopping
        # at the first absent id or probe error;
        # the first-error verdict is the TS
        # core's. Narrowing: list/tuple only.
        if type(premise_ids) not in (list, tuple):
            raise TypeError(
                "premises must be a list or tuple")
        membership: list[bool] = []
        probe_error: Exception | None = None
        for pid in premise_ids:
            try:
                present = pid in self._step_index
            except Exception as exc:
                probe_error = exc
                break
            membership.append(present)
            if not present:
                break
        verdict = _judge("validate_premises", {
            "membership": membership,
            "probe_error": probe_error is not None,
        })
        if verdict.get("pick") == "raise_probe":
            raise probe_error  # type: ignore[misc]
        if verdict.get("pick") == "raise_at":
            pid = premise_ids[verdict["index"]]
            raise ValueError(f"Unknown premise step id: {pid}")

    def _auto_confidence(self) -> float:
        """Compute automatic overall confidence from step confidences.

        Uses a weighted product: multiply confidences along the chain,
        weighted by step type importance.
        """
        # Probe only: step-type tag/hashability
        # and confidence shape per step; the
        # weighted average is the TS core's.
        step_facts: list[dict[str, Any]] = []
        errors: dict[int, Exception] = {}
        for index, step in enumerate(self._steps):
            type_tag = step.step_type.value \
                if isinstance(step.step_type, StepType) else "other"
            try:
                hash(step.step_type)
            except Exception as exc:
                errors[index] = exc
                type_error = True
            else:
                type_error = False
            step_facts.append({
                "type_tag": type_tag,
                "type_probe_error": type_error,
                "confidence": _numeric_fact(step.confidence),
            })
        verdict = _judge(
            "auto_confidence", {"steps": step_facts})
        if verdict.get("pick") == "raise_probe":
            raise errors[verdict["index"]]
        if verdict.get("pick") == "raise_overflow":
            raise OverflowError(
                "int too large to convert to float")
        if verdict.get("pick") == "raise_confidence_arith":
            raise TypeError(
                "can't multiply sequence by non-int of "
                "type 'float'"
                if verdict["type_name"] in (
                    "str", "list", "tuple", "bytes",
                    "bytearray")
                else "unsupported operand type(s) for *: "
                f"'{verdict['type_name']}' and 'float'")
        return _numeric_value(verdict["value"])
