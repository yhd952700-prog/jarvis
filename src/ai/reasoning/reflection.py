"""Reflection and self-improvement module.

Implements the reflection cycle: action -> observation -> reflection -> improved action.
Provides self-critique, iterative refinement, and improvement tracking.

Reflection is what turns a single-pass reasoner into an iterative improver —
it evaluates its own output, identifies flaws, and tries again, tracking
progress across iterations.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
import time
import uuid


class ReflectionPhase(str, Enum):
    """Phases of the reflection cycle."""

    ACTION = "action"
    """Initial action / output generation."""

    OBSERVATION = "observation"
    """Observing / measuring the output."""

    REFLECTION = "reflection"
    """Critiquing and analyzing the output."""

    IMPROVEMENT = "improvement"
    """Generating an improved version."""


class CritiqueDimension(str, Enum):
    """Dimensions along which output can be critiqued."""

    ACCURACY = "accuracy"
    """How factually correct is the output."""

    COMPLETENESS = "completeness"
    """Does the output cover everything needed."""

    CLARITY = "clarity"
    """How clear and understandable is the output."""

    RELEVANCE = "relevance"
    """How relevant is the output to the goal."""

    COHERENCE = "coherence"
    """How logically consistent is the output."""

    ORIGINALITY = "originality"
    """How creative/novel is the output."""


def _judged_dimension_score(dimension: Any, score: Any,
                            feedback: Any):
    """(dimension, judged score, judged feedback) or None."""
    from src.common.score_value import (
        critique_text_or_none, score_or_none)

    if type(dimension) is not CritiqueDimension:
        return None
    judged_score = score_or_none(score, allow_none=False)
    judged_feedback = critique_text_or_none(feedback)
    if judged_score is False or judged_feedback is None:
        return None
    if _score_line_mismatch(judged_feedback, judged_score):
        return None
    # Engine default-feedback shape contradicting its own
    # dimension/score/quality band is a second verdict
    # (reflect-check-d): "Accuracy is excellent (0.99)" and
    # the excellent band on a 0.5 score rode the dimension.
    import re

    match = re.fullmatch(
        r"([A-Za-z]+) is (excellent|good|adequate|"
        r"below average|poor) \(([0-9]+\.[0-9]+)\)",
        judged_feedback)
    if match:
        quality = (
            "excellent" if judged_score >= 0.9 else
            "good" if judged_score >= 0.75 else
            "adequate" if judged_score >= 0.6 else
            "below average" if judged_score >= 0.4 else "poor")
        if match.group(1).casefold() != dimension.value \
                or match.group(2) != quality \
                or abs(float(match.group(3))
                       - judged_score) > 0.005:
            return None
    return dimension, judged_score, judged_feedback


_SCORE_LINE = (
    r"\s*[\[\u3010\u300a\u300c\u300e\u3014\u3016"
    r"\u3008(]?\s*(?:overall[\s\-_]+)?"
    r"sc[0o]re\s*[\]\u3011\u300b\u300d\u300f\u3015"
    r"\u3017\u3009)]?\s*(?:[:\uff1a=\-]|\s)\s*"
    r"([0-9]+(?:\.[0-9]+)?)\s*%?\s*(?:$|\n)")


def _score_line_value(text: str):
    """Leading score-line value, or None.

    Variant spellings are the same second verdict
    (reflect-check-d): fullwidth colon, leet ``Sc0re``,
    wrapped ``【Score】``, ``Score=``/``Score -``/bare-space
    separators and an ``Overall`` prefix rode beside the
    judged score while the exact ``Score:`` shape already
    refused.  Only the score-line shape judges; prose
    mentioning scores keeps."""
    import re

    match = re.match(_SCORE_LINE, text, re.IGNORECASE)
    return float(match.group(1)) if match else None


def _score_line_mismatch(text: str, score: float) -> bool:
    """A leading score line contradicting the judged score
    is a second verdict (reflect-check-c/d)."""
    value = _score_line_value(text)
    return value is not None and abs(value - score) > 0.005


@dataclass(repr=False)
class CritiqueScore:
    """A score for a specific critique dimension.

    Judged at construction (score-check-b): dimension is the
    enum, score a [0, 1] judged score, feedback bounded
    non-secret text -- 999/NaN/string/bool scores and secret
    feedback refuse instead of riding the verdict.
    """

    dimension: CritiqueDimension
    score: float  # 0.0 - 1.0
    feedback: str  # Specific feedback for this dimension

    def __post_init__(self) -> None:
        judged = _judged_dimension_score(
            self.dimension, self.score, self.feedback)
        if judged is None:
            raise ValueError("invalid critique score")
        self.dimension, self.score, self.feedback = judged

    def to_dict(self) -> Dict[str, Any]:
        judged = _judged_dimension_score(
            self.dimension, self.score, self.feedback)
        if judged is None:
            raise ValueError("invalid critique score")
        dimension, score, feedback = judged
        return {
            "dimension": dimension.value,
            "score": score,
            "feedback": feedback,
        }

    def __repr__(self) -> str:
        # Tampered feedback never echoes through repr/logs
        # (critique-check); judged fields only.
        judged = _judged_dimension_score(
            self.dimension, self.score, self.feedback)
        if judged is None:
            return "CritiqueScore(<invalid>)"
        dimension, score, _ = judged
        return f"CritiqueScore({dimension.value!r}, {score!r})"


@dataclass(repr=False)
class SelfCritique:
    """Result of a self-critique evaluation."""

    overall_score: float
    scores: List[CritiqueScore]
    summary: str
    strengths: List[str]
    weaknesses: List[str]
    suggestions: List[str]

    def __post_init__(self) -> None:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid critique")
        self._apply(judged)

    def _judged(self):
        """Judged fields off current values, or None.

        Re-judged on every read face so a critique tampered
        after construction (overall 999, secret summary) never
        passes, converges, or echoes.
        """
        from src.common.score_value import critique_fields_judged

        if type(self.scores) not in (list, tuple) \
                or len(self.scores) > 64:
            return None
        triples = []
        for entry in self.scores:
            if type(entry) is not CritiqueScore:
                return None
            dim = entry.dimension
            triples.append((
                dim.value if type(dim) is CritiqueDimension else dim,
                entry.score, entry.feedback))
        judged = critique_fields_judged(
            self.overall_score, triples, self.summary,
            self.strengths, self.weaknesses, self.suggestions,
            {d.value for d in CritiqueDimension})
        if judged is not None and _score_line_mismatch(
                judged["summary"], judged["overall_score"]):
            return None
        return judged

    def _apply(self, judged: Dict[str, Any]) -> None:
        self.overall_score = judged["overall_score"]
        self.scores = [
            CritiqueScore(CritiqueDimension(dim), score, feedback)
            for dim, score, feedback in judged["scores"]]
        self.summary = judged["summary"]
        self.strengths = judged["strengths"]
        self.weaknesses = judged["weaknesses"]
        self.suggestions = judged["suggestions"]

    def judged_copy(self) -> "SelfCritique":
        """Clean judged copy, or ValueError on tampered fields."""
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid critique")
        copy = object.__new__(SelfCritique)
        copy._apply(judged)
        return copy

    def to_dict(self) -> Dict[str, Any]:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid critique")
        return {
            "overall_score": judged["overall_score"],
            "scores": [
                {"dimension": dim, "score": score,
                 "feedback": feedback}
                for dim, score, feedback in judged["scores"]],
            "summary": judged["summary"],
            "strengths": list(judged["strengths"]),
            "weaknesses": list(judged["weaknesses"]),
            "suggestions": list(judged["suggestions"]),
        }

    def __repr__(self) -> str:
        judged = self._judged()
        if judged is None:
            return "SelfCritique(<invalid>)"
        return (f"SelfCritique(overall_score="
                f"{judged['overall_score']!r}, "
                f"scores={len(judged['scores'])})")

    @property
    def passed(self) -> bool:
        """Whether the output passes the quality bar.

        Tampered/garbage overall never passes (999 read True
        before score-check-b).
        """
        judged = self._judged()
        return judged is not None and judged["overall_score"] >= 0.7


@dataclass(repr=False)
class IterationDelta:
    """Tracks improvement between two iterations.

    Judged at construction and on every read face
    (reflect-check): 999/NaN changes, secret dimension keys or
    descriptions, and reversed iteration spans refuse instead
    of riding the improvement verdict.
    """

    from_iteration: int
    to_iteration: int
    overall_change: float  # Positive = improved
    dimension_changes: Dict[str, float]
    description: str

    def __post_init__(self) -> None:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid iteration delta")
        self._apply(judged)

    def _judged(self):
        from src.common.score_value import delta_fields_judged

        judged = delta_fields_judged(
            self.from_iteration, self.to_iteration,
            self.overall_change, self.dimension_changes,
            self.description, {d.value for d in CritiqueDimension})
        if judged is None:
            return None
        # Engine-shaped description contradicting the judged
        # change is a second verdict (reflect-check-c); free
        # descriptions ("up") keep.
        import re

        # Case/partial variants are the same second verdict
        # (reflect-check-d): lowercase and "Improved by X"
        # without the from/to tail rode a contradicting
        # change while the exact engine shape already
        # refused.
        match = re.fullmatch(
            r"(improved|declined) by ([0-9]+(?:\.[0-9]+)?)"
            r"(?: from ([0-9]+(?:\.[0-9]+)?) to "
            r"([0-9]+(?:\.[0-9]+)?))?\s*\.?\s*",
            judged["description"], re.IGNORECASE)
        if match:
            sign = 1 if match.group(1).casefold() \
                == "improved" else -1
            if abs(sign * float(match.group(2))
                   - judged["overall_change"]) > 0.0005 \
                    or (match.group(3) is not None and abs(
                        float(match.group(3))
                        + judged["overall_change"]
                        - float(match.group(4))) > 0.0015):
                return None
        elif re.match(r"unchanged at ", judged["description"],
                      re.IGNORECASE) \
                and abs(judged["overall_change"]) > 0.0005:
            return None
        return judged

    def _apply(self, judged: Dict[str, Any]) -> None:
        self.from_iteration = judged["from_iteration"]
        self.to_iteration = judged["to_iteration"]
        self.overall_change = judged["overall_change"]
        self.dimension_changes = judged["dimension_changes"]
        self.description = judged["description"]

    def to_dict(self) -> Dict[str, Any]:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid iteration delta")
        return judged

    def __repr__(self) -> str:
        judged = self._judged()
        if judged is None:
            return "IterationDelta(<invalid>)"
        return (f"IterationDelta({judged['from_iteration']!r}->"
                f"{judged['to_iteration']!r}, "
                f"{judged['overall_change']!r})")


@dataclass(repr=False)
class ReflectionEntry:
    """A single entry in the reflection journal.

    Judged at construction and on every read face
    (reflect-check): secret id/content/metadata, far-future
    or NaN timestamps, bare-string phases, and non-critique
    critique values refuse instead of echoing or crashing
    to_dict.  Metadata is a judged copy, never an alias of
    caller lists.
    """

    entry_id: str
    iteration: int
    phase: ReflectionPhase
    content: str
    critique: Optional[SelfCritique] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid reflection entry")
        self._apply(judged)

    def _judged(self):
        from src.common.score_value import entry_fields_judged

        if type(self.phase) is not ReflectionPhase:
            return None
        if self.critique is not None \
                and type(self.critique) is not SelfCritique:
            return None
        # Critique only rides observation (engine shape): a
        # critique on action fabricated the result evidence
        # without an observation (reflect-check-b).
        if self.critique is not None \
                and self.phase is not ReflectionPhase.OBSERVATION:
            return None
        judged = entry_fields_judged(
            self.entry_id, self.iteration, self.phase.value,
            self.content, self.metadata, self.timestamp,
            {phase.value for phase in ReflectionPhase})
        if judged is None:
            return None
        if self.critique is not None:
            try:
                judged["critique"] = self.critique.judged_copy()
            except ValueError:
                return None
        else:
            judged["critique"] = None
        # Metadata contradicting its own entry/critique is a
        # second verdict (critique-check-b): engine writes
        # score/iteration from the same judged values.
        metadata = judged["metadata"]
        if "iteration" in metadata \
                and metadata["iteration"] != judged["iteration"]:
            return None
        if "score" in metadata and judged["critique"] is not None \
                and metadata["score"] != \
                judged["critique"].overall_score:
            return None
        # Engine observation score line is exactly
        # "Score: X.XX": variant spellings (score:/leading
        # space/Score :) beside a critique are a second
        # verdict spelling (reflect-check-c); free-text
        # observation content keeps the prior contract.
        content = judged["content"]
        if self.phase is ReflectionPhase.OBSERVATION \
                and judged["critique"] is not None:
            if _score_line_value(content) is not None:
                expected = (
                    f"Score: "
                    f"{judged['critique'].overall_score:.2f}")
                if content != expected:
                    return None
        for key in ("strengths", "weaknesses", "suggestions"):
            if key in metadata and judged["critique"] is not None \
                    and metadata[key] != getattr(
                        judged["critique"], key):
                return None
        # Improvement count content contradicting its own
        # suggestions metadata is a second verdict.
        import re

        match = re.fullmatch(
            r"applying ([0-9]+) suggestions?(?:\(s\))?\.?\s*",
            content, re.IGNORECASE)
        if match and "suggestions" in metadata \
                and int(match.group(1)) != len(
                    metadata["suggestions"]):
            return None
        return judged

    def _apply(self, judged: Dict[str, Any]) -> None:
        self.entry_id = judged["entry_id"]
        self.iteration = judged["iteration"]
        self.phase = ReflectionPhase(judged["phase"])
        self.content = judged["content"]
        self.critique = judged["critique"]
        self.metadata = judged["metadata"]
        self.timestamp = judged["timestamp"]

    def to_dict(self) -> Dict[str, Any]:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid reflection entry")
        critique = judged.pop("critique")
        judged["critique"] = critique.to_dict() if critique else None
        return judged

    def __repr__(self) -> str:
        judged = self._judged()
        if judged is None:
            return "ReflectionEntry(<invalid>)"
        return (f"ReflectionEntry({judged['entry_id']!r}, "
                f"iteration={judged['iteration']!r}, "
                f"phase={judged['phase']!r})")


@dataclass(repr=False)
class ReflectionResult:
    """Result of a full reflection process.

    Scalar faces judged at construction and on every read
    (reflect-check): 999/NaN final_score, 'yes' converged,
    and garbage improvement/journal entries refuse instead
    of fabricating a verdict.  final_output is the caller's
    real output and stays untouched.
    """

    iterations: int
    final_output: Any
    final_score: float
    improvements: List[IterationDelta]
    journal: List[ReflectionEntry]
    converged: bool
    total_time_ms: float

    def __post_init__(self) -> None:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid reflection result")
        self._apply(judged)

    def _judged(self):
        from src.common.score_value import result_fields_judged

        judged = result_fields_judged(
            self.iterations, self.final_score, self.converged,
            self.total_time_ms)
        if judged is None:
            return None
        if type(self.improvements) not in (list, tuple) \
                or len(self.improvements) > 10000:
            return None
        if type(self.journal) not in (list, tuple) \
                or len(self.journal) > 40000:
            return None
        improvements = []
        for delta in self.improvements:
            if type(delta) is not IterationDelta:
                return None
            delta_judged = delta._judged()
            if delta_judged is None:
                return None
            clean = object.__new__(IterationDelta)
            clean._apply(delta_judged)
            improvements.append(clean)
        journal = []
        for entry in self.journal:
            if type(entry) is not ReflectionEntry:
                return None
            entry_judged = entry._judged()
            if entry_judged is None:
                return None
            clean = object.__new__(ReflectionEntry)
            clean._apply(entry_judged)
            journal.append(clean)
        if not journal and improvements:
            # Delta evidence without a journal fabricated an
            # improvement (reflect-check-b); empty-journal
            # summary alone stays the reflect-check contract.
            return None
        # Evidence attached to a result must match its headline
        # (critique-check-b): journal final_score/iterations
        # and improvement deltas contradicting the journal
        # critiques fabricated a verdict.  Empty-journal
        # summary stays the reflect-check contract.
        if journal:
            ids = [entry.entry_id for entry in journal]
            phases = [(entry.iteration, entry.phase)
                      for entry in journal]
            iterations_seq = [entry.iteration for entry in journal]
            # Shadow duplicate ids (Ref_1/ref_1) are one entry
            # listed twice (reflect-check-c).
            from src.common.principal_names import shadow_fold_text
            from src.common.retention_value import shadow_word

            id_folds = [
                (shadow_fold_text(entry_id),
                 shadow_word(entry_id),
                 shadow_word(entry_id.replace("1", "i")))
                for entry_id in ids]
            seen_folds = set()
            shadow_duplicate = False
            for folds in id_folds:
                fold_set = set(folds)
                if seen_folds & fold_set:
                    shadow_duplicate = True
                seen_folds.update(fold_set)
            if len(set(ids)) != len(ids) \
                    or shadow_duplicate \
                    or len(set(phases)) != len(phases) \
                    or iterations_seq != sorted(iterations_seq):
                return None
            actions = sum(
                1 for entry in journal
                if entry.phase is ReflectionPhase.ACTION)
            if actions != judged["iterations"]:
                return None
            # Journal evidence covers exactly iterations
            # 1..N (reflect-check-c): labels beyond the
            # headline, a critique gap, a late first critique
            # or a stale last critique fabricated evidence.
            # Action-only summary journal keeps its contract.
            if any(entry.iteration > judged["iterations"]
                   for entry in journal):
                return None
            action_iterations = sorted(
                entry.iteration for entry in journal
                if entry.phase is ReflectionPhase.ACTION)
            if action_iterations != list(
                    range(1, judged["iterations"] + 1)):
                return None
            # Phase order within an iteration and journal time
            # only move forward (reflect-check-b).
            phase_order = {phase: index for index, phase in
                           enumerate(ReflectionPhase)}
            sequence = [(entry.iteration,
                         phase_order[entry.phase])
                        for entry in journal]
            if sequence != sorted(sequence):
                return None
            stamps = [entry.timestamp for entry in journal]
            if stamps != sorted(stamps):
                return None
            critiques = {}
            last_score = None
            for entry in journal:
                if entry.critique is not None:
                    critiques[entry.iteration] = entry.critique
                    last_score = entry.critique.overall_score
            if critiques and sorted(critiques) != list(
                    range(1, judged["iterations"] + 1)):
                return None
            if last_score is None:
                if judged["final_score"] != 0.0 \
                        or judged["converged"]:
                    return None
            elif judged["final_score"] != last_score:
                return None
            # Reserved metadata reconciles with the journal
            # critiques, not just its own entry: reflection
            # score 999 / stale previous_score / foreign
            # suggestions rode the result (reflect-check-b).
            for entry in journal:
                metadata = entry.metadata
                own = critiques.get(entry.iteration)
                # Reserved metadata placement is engine shape:
                # score on action/improvement, previous_score
                # off reflection, suggestions off improvement
                # are second-verdict placements (reflect-c).
                if "score" in metadata and entry.phase not in (
                        ReflectionPhase.OBSERVATION,
                        ReflectionPhase.REFLECTION):
                    return None
                if "previous_score" in metadata \
                        and entry.phase is not \
                        ReflectionPhase.REFLECTION:
                    return None
                if "suggestions" in metadata \
                        and entry.phase is not \
                        ReflectionPhase.IMPROVEMENT:
                    return None
                for key in ("strengths", "weaknesses"):
                    if key in metadata and (
                            own is None
                            or metadata[key]
                            != getattr(own, key)):
                        return None
                # Reflection overall-score line contradicting
                # its iteration critique is a second verdict.
                if entry.phase is ReflectionPhase.REFLECTION \
                        and own is not None:
                    import re

                    if _score_line_mismatch(
                            entry.content, own.overall_score):
                        return None
                    # Engine reflection shape reconciles whole
                    # (reflect-check-d): fabricated Strengths/
                    # Weaknesses lists and a compared-to-
                    # previous move contradicting the critique
                    # pair rode the journal.
                    for label, items, mark in (
                            ("Strengths", own.strengths, "+"),
                            ("Weaknesses", own.weaknesses, "-")):
                        head = re.search(
                            rf"^{label} \(([0-9]+)\):$",
                            entry.content, re.MULTILINE)
                        if head:
                            listed = re.findall(
                                rf"^  \{mark} (.*)$",
                                entry.content, re.MULTILINE)
                            # Engine truncation (critique-check
                            # long strengths): _build_reflection
                            # caps the whole text at exactly
                            # 3999 chars with a <truncated>
                            # tail, cutting listed items
                            # mid-item; the exact-prefix listed
                            # sequence is that engine shape, not
                            # a fabricated list.  A short forged
                            # <truncated> tail never exempts.
                            truncated = (
                                len(entry.content) == 3999
                                and entry.content.endswith(
                                    "\n<truncated>")
                                and 0 < len(listed) <= len(items)
                                and listed[:-1] == list(
                                    items[:len(listed) - 1])
                                and items[len(listed) - 1].startswith(
                                    listed[-1]))
                            if int(head.group(1)) != len(items) \
                                    or (listed != list(items)
                                        and not truncated):
                                return None
                    compared = re.search(
                        r"^Compared to previous iteration: "
                        r"(improved|declined|unchanged) by "
                        r"([0-9]+(?:\.[0-9]+)?)$",
                        entry.content,
                        re.MULTILINE | re.IGNORECASE)
                    if compared:
                        previous = critiques.get(
                            entry.iteration - 1)
                        if previous is None:
                            return None
                        move = own.overall_score \
                            - previous.overall_score
                        direction = (
                            "improved" if move > 0 else
                            "declined" if move < 0
                            else "unchanged")
                        if compared.group(1).casefold() \
                                != direction or abs(
                                    float(compared.group(2))
                                    - abs(move)) > 0.0005:
                            return None
                # Improvement count reconciles with the
                # iteration critique even without metadata.
                if entry.phase is ReflectionPhase.IMPROVEMENT \
                        and own is not None:
                    import re

                    match = re.fullmatch(
                        r"applying ([0-9]+) suggestions?"
                        r"(?:\(s\))?\.?\s*",
                        entry.content, re.IGNORECASE)
                    if match and int(match.group(1)) != len(
                            own.suggestions):
                        return None
                if "score" in metadata and (
                        own is None
                        or metadata["score"] != own.overall_score):
                    return None
                if "previous_score" in metadata:
                    previous = critiques.get(entry.iteration - 1)
                    expected_previous = (
                        previous.overall_score
                        if previous is not None else None)
                    if metadata["previous_score"] \
                            != expected_previous:
                        return None
                if "suggestions" in metadata and (
                        own is None
                        or metadata["suggestions"]
                        != own.suggestions):
                    return None
            spans = [(delta.from_iteration, delta.to_iteration)
                     for delta in improvements]
            # Every consecutive critique pair carries its delta:
            # two critiques with no delta hid the improvement
            # evidence (reflect-check-b).
            critique_iterations = sorted(critiques)
            expected_spans = [
                (critique_iterations[index],
                 critique_iterations[index + 1])
                for index in range(len(critique_iterations) - 1)]
            if spans != expected_spans:
                return None
            for delta in improvements:
                previous = critiques.get(delta.from_iteration)
                current = critiques.get(delta.to_iteration)
                if previous is None or current is None:
                    return None
                if abs(delta.overall_change - (
                        current.overall_score
                        - previous.overall_score)) > 1e-9:
                    return None
                current_dims = {
                    score.dimension.value: score.score
                    for score in current.scores}
                previous_dims = {
                    score.dimension.value: score.score
                    for score in previous.scores}
                # Dimension changes cover exactly the current
                # critique dimensions: an empty map hid every
                # dimension move (reflect-check-b).
                if set(delta.dimension_changes) != set(current_dims):
                    return None
                for dim, change in \
                        delta.dimension_changes.items():
                    if abs(change - (
                            current_dims[dim]
                            - previous_dims.get(dim, 0.0))) > 1e-9:
                        return None
        judged["improvements"] = improvements
        judged["journal"] = journal
        return judged

    def _apply(self, judged: Dict[str, Any]) -> None:
        self.iterations = judged["iterations"]
        self.final_score = judged["final_score"]
        self.improvements = judged["improvements"]
        self.journal = judged["journal"]
        self.converged = judged["converged"]
        self.total_time_ms = judged["total_time_ms"]

    def to_dict(self) -> Dict[str, Any]:
        judged = self._judged()
        if judged is None:
            raise ValueError("invalid reflection result")
        return {
            "iterations": judged["iterations"],
            "final_output": self.final_output,
            "final_score": judged["final_score"],
            "improvements": [i.to_dict()
                             for i in judged["improvements"]],
            "journal": [j.to_dict() for j in judged["journal"]],
            "converged": judged["converged"],
            "total_time_ms": judged["total_time_ms"],
        }

    def __repr__(self) -> str:
        # final_output never echoes through repr/logs, even
        # though to_dict returns it untouched by contract.
        judged = self._judged()
        if judged is None:
            return "ReflectionResult(<invalid>)"
        return (f"ReflectionResult(iterations="
                f"{judged['iterations']!r}, final_score="
                f"{judged['final_score']!r}, converged="
                f"{judged['converged']!r})")


def _journal_content(output: Any) -> str:
    """Journal-safe output text.

    Exact bounded non-secret str rides as-is; anything else
    (evil __str__, container, secret-shaped, huge) reads a
    placeholder -- the journal never crashes on or echoes it.
    The real output still returns as final_output untouched.
    """
    from src.common.score_value import critique_text_or_none

    judged = critique_text_or_none(output)
    return judged if judged is not None else "<output>"


class ReflectionEngine:
    """Reflection and self-improvement engine.

    Implements the action-observation-reflection-improvement cycle.
    Takes a generator function that produces output and an evaluator
    function that critiques it, then iteratively improves until
    convergence or max iterations.

    Usage::

        engine = ReflectionEngine(max_iterations=5)

        def generate(context, critique=None):
            # produce output based on context and optional previous critique
            return "some output"

        def evaluate(output, context):
            # critique the output
            return SelfCritique(...)

        result = engine.reflect(
            generate_fn=generate,
            evaluate_fn=evaluate,
            context="problem description",
        )
    """

    def __init__(
        self,
        max_iterations: int = 5,
        convergence_threshold: float = 0.05,
        target_score: float = 0.8,
    ):
        """Initialize the reflection engine.

        Args:
            max_iterations: Maximum number of refinement iterations.
            convergence_threshold: Stop if improvement is below this.
            target_score: Stop if score reaches or exceeds this.
        """
        from src.common.limit_value import clamped_limit
        from src.common.score_value import (
            convergence_threshold_or_default, target_score_or_default)

        self.max_iterations = clamped_limit(
            max_iterations, default=5, low=0, high=1000)
        # Garbage target/threshold (NaN/inf/string/999) read the
        # defaults: never/always-converge and comparison crashes
        # are not engine settings (score-check-b).
        self.convergence_threshold = \
            convergence_threshold_or_default(convergence_threshold)
        self.target_score = target_score_or_default(target_score)
        self._journal: List[ReflectionEntry] = []

    # ------------------------------------------------------------------
    # Core reflection cycle
    # ------------------------------------------------------------------

    def reflect(
        self,
        generate_fn: Callable[..., Any],
        evaluate_fn: Callable[..., SelfCritique],
        context: Any = None,
        initial_output: Any = None,
    ) -> ReflectionResult:
        """Run the full reflection cycle.

        Args:
            generate_fn: Function that produces output.
                Signature: generate_fn(context, critique=None) -> output
            evaluate_fn: Function that critiques output.
                Signature: evaluate_fn(output, context) -> SelfCritique
            context: Context passed to both generate and evaluate.
            initial_output: Optional initial output (skips first generation).

        Returns:
            ReflectionResult with full iteration history.
        """
        # Settings tampered after construction re-judge here:
        # NaN target never converged, string max crashed
        # (critique-check).
        from src.common.limit_value import clamped_limit
        from src.common.score_value import (
            convergence_threshold_or_default, target_score_or_default)

        self.max_iterations = clamped_limit(
            self.max_iterations, default=5, low=0, high=1000)
        self.convergence_threshold = \
            convergence_threshold_or_default(self.convergence_threshold)
        self.target_score = target_score_or_default(self.target_score)
        start_time = time.time()
        self._journal = []
        improvements: List[IterationDelta] = []
        previous_score: Optional[float] = None
        previous_critique: Optional[SelfCritique] = None
        current_output = initial_output
        last_critique: Optional[SelfCritique] = None
        converged = False

        for iteration in range(1, self.max_iterations + 1):
            # --- Phase 1: Action (generate output) ---
            if iteration == 1 and current_output is not None:
                # Initial output is iteration 1's action:
                # without the entry the journal showed a
                # critique beside iterations=0 (reflect-c).
                self._journal.append(ReflectionEntry(
                    entry_id=f"ref_{uuid.uuid4().hex[:8]}",
                    iteration=iteration,
                    phase=ReflectionPhase.ACTION,
                    content=_journal_content(current_output),
                    metadata={"iteration": iteration},
                ))
            if current_output is None or iteration > 1:
                # Caller gets a judged copy: mutating it must not
                # poison previous_critique/delta/journal
                # (critique-check).
                current_output = generate_fn(
                    context,
                    critique=(last_critique.judged_copy()
                              if last_critique is not None else None),
                )
                self._journal.append(ReflectionEntry(
                    entry_id=f"ref_{uuid.uuid4().hex[:8]}",
                    iteration=iteration,
                    phase=ReflectionPhase.ACTION,
                    content=_journal_content(current_output),
                    metadata={"iteration": iteration},
                ))

            # --- Phase 2: Observation (evaluate output) ---
            raw_critique = evaluate_fn(current_output, context)
            if type(raw_critique) is not SelfCritique:
                raise ValueError("invalid critique")
            # Re-judged clean copy: a tampered critique (999/NaN/
            # secret) fails closed instead of converging/echoing.
            critique = raw_critique.judged_copy()
            self._journal.append(ReflectionEntry(
                entry_id=f"ref_{uuid.uuid4().hex[:8]}",
                iteration=iteration,
                phase=ReflectionPhase.OBSERVATION,
                content=f"Score: {critique.overall_score:.2f}",
                critique=critique,
                metadata={"score": critique.overall_score},
            ))

            # Update last critique before any break checks
            last_critique = critique

            # --- Phase 3: Reflection (analyze improvement) ---
            reflection_text = self._build_reflection(critique, previous_critique)
            self._journal.append(ReflectionEntry(
                entry_id=f"ref_{uuid.uuid4().hex[:8]}",
                iteration=iteration,
                phase=ReflectionPhase.REFLECTION,
                content=reflection_text,
                metadata={
                    "score": critique.overall_score,
                    "previous_score": previous_score,
                },
            ))

            # Track improvement delta
            if previous_score is not None:
                delta = critique.overall_score - previous_score
                dim_changes = self._compute_dimension_changes(
                    critique, previous_critique,
                )
                improvements.append(IterationDelta(
                    from_iteration=iteration - 1,
                    to_iteration=iteration,
                    overall_change=delta,
                    dimension_changes=dim_changes,
                    # Wording judged as critique text: the
                    # old "Score changed by ..." line read
                    # split-secret and crashed legit reflect
                    # (reflect-check-c).
                    description=(
                        f"Improved by {delta:.3f} from "
                        f"{previous_score:.3f} to "
                        f"{critique.overall_score:.3f}"
                        if delta > 0 else
                        f"Declined by {-delta:.3f} from "
                        f"{previous_score:.3f} to "
                        f"{critique.overall_score:.3f}"
                        if delta < 0 else
                        f"Unchanged at {critique.overall_score:.3f}"
                    ),
                ))

                # Check convergence
                if abs(delta) < self.convergence_threshold:
                    converged = True
                    break

            # Check if we've hit the target
            if critique.overall_score >= self.target_score:
                converged = True
                break

            # --- Phase 4: Prepare for improvement ---
            previous_critique = critique.judged_copy()
            previous_score = critique.overall_score

            self._journal.append(ReflectionEntry(
                entry_id=f"ref_{uuid.uuid4().hex[:8]}",
                iteration=iteration,
                phase=ReflectionPhase.IMPROVEMENT,
                # "Improving based on N suggestions" read
                # split-secret and crashed legit reflect
                # (reflect-check-c).
                content=f"Applying {len(critique.suggestions)} suggestions",
                metadata={"suggestions": list(critique.suggestions)},
            ))

        total_time = (time.time() - start_time) * 1000

        return ReflectionResult(
            iterations=len([e for e in self._journal
                            if e.phase == ReflectionPhase.ACTION]),
            final_output=current_output,
            final_score=last_critique.overall_score if last_critique else 0.0,
            improvements=improvements,
            journal=list(self._journal),
            converged=converged,
            total_time_ms=round(total_time, 2),
        )

    # ------------------------------------------------------------------
    # Self-critique helpers
    # ------------------------------------------------------------------

    def create_critique(
        self,
        overall_score: float,
        dimension_scores: Optional[Dict[CritiqueDimension, float]] = None,
        summary: str = "",
        strengths: Optional[List[str]] = None,
        weaknesses: Optional[List[str]] = None,
        suggestions: Optional[List[str]] = None,
    ) -> SelfCritique:
        """Create a structured SelfCritique from individual scores.

        Args:
            overall_score: Overall quality score (0-1).
            dimension_scores: Per-dimension scores.
            summary: Summary of the critique.
            strengths: List of strengths.
            weaknesses: List of weaknesses.
            suggestions: List of improvement suggestions.

        Returns:
            A SelfCritique object.
        """
        scores: List[CritiqueScore] = []
        if dimension_scores is not None:
            if type(dimension_scores) is not dict \
                    or len(dimension_scores) > 64:
                raise ValueError("invalid critique")
            for dim, score in dimension_scores.items():
                # CritiqueScore judges dim/score; feedback text is
                # built only from the judged score.
                probe = CritiqueScore(dimension=dim, score=score,
                                      feedback="")
                probe.feedback = self._default_feedback(
                    probe.dimension, probe.score)
                scores.append(probe)

        return SelfCritique(
            overall_score=overall_score,
            scores=scores,
            summary=summary,
            strengths=[] if strengths is None else strengths,
            weaknesses=[] if weaknesses is None else weaknesses,
            suggestions=[] if suggestions is None else suggestions,
        )

    # ------------------------------------------------------------------
    # Journal / history
    # ------------------------------------------------------------------

    @property
    def journal(self) -> List[ReflectionEntry]:
        """Judged copies of the last run's journal.

        Bounded exact-list read (history-check-b) plus judged
        copies (critique-check): live handouts let callers
        tamper entries in place; tampered entries are skipped.
        """
        from src.common.history_value import history_rows

        copies = []
        for entry in history_rows(self._journal):
            if type(entry) is not ReflectionEntry:
                continue
            judged = entry._judged()
            if judged is None:
                continue
            clean = object.__new__(ReflectionEntry)
            clean._apply(judged)
            copies.append(clean)
        return copies

    def journal_by_phase(self, phase: ReflectionPhase) -> List[ReflectionEntry]:
        """Get journal entries filtered by phase.

        Exact enum only: a bare 'action' string matched the
        str-enum before reflect-check, and evil __eq__ hooks
        must never run in a lookup.
        """
        if type(phase) is not ReflectionPhase:
            return []
        return [e for e in self.journal if e.phase is phase]

    def journal_by_iteration(self, iteration: int) -> List[ReflectionEntry]:
        """Get journal entries for a specific iteration."""
        if type(iteration) is not int:
            return []
        return [e for e in self.journal
                if type(e.iteration) is int
                and e.iteration == iteration]

    def score_history(self) -> List[float]:
        """Get the list of overall scores across iterations."""
        history = []
        for entry in self.journal:
            if entry.phase is not ReflectionPhase.OBSERVATION \
                    or entry.critique is None:
                continue
            if type(entry.critique) is not SelfCritique:
                continue
            judged = entry.critique._judged()
            if judged is not None:
                history.append(judged["overall_score"])
        return history

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_reflection(
        self,
        current: SelfCritique,
        previous: Optional[SelfCritique],
    ) -> str:
        """Build a reflection summary text."""
        # Judged copies only: tampered previous crashed/echoed
        # here, and unbounded strengths overflowed the journal
        # entry cap and crashed reflect (critique-check).
        current = current.judged_copy()
        previous = (previous.judged_copy()
                    if previous is not None else None)
        parts = [f"Overall score: {current.overall_score:.3f}"]

        if current.strengths:
            parts.append(f"Strengths ({len(current.strengths)}):")
            for s in current.strengths:
                parts.append(f"  + {s}")

        if current.weaknesses:
            parts.append(f"Weaknesses ({len(current.weaknesses)}):")
            for w in current.weaknesses:
                parts.append(f"  - {w}")

        if previous is not None:
            delta = current.overall_score - previous.overall_score
            direction = "improved" if delta > 0 else "declined" if delta < 0 else "unchanged"
            parts.append(f"Compared to previous iteration: {direction} "
                         f"by {abs(delta):.3f}")

        text = "\n".join(parts)
        if len(text) > 4000:
            text = text[:3987] + "\n<truncated>"
        return text

    def _compute_dimension_changes(
        self,
        current: SelfCritique,
        previous: Optional[SelfCritique],
    ) -> Dict[str, float]:
        """Compute per-dimension score changes."""
        changes: Dict[str, float] = {}
        if previous is None:
            return changes
        current = current.judged_copy()
        previous = previous.judged_copy()
        prev_map = {s.dimension.value: s.score for s in previous.scores}
        for s in current.scores:
            prev = prev_map.get(s.dimension.value, 0.0)
            changes[s.dimension.value] = s.score - prev

        return changes

    def _default_feedback(self, dimension: CritiqueDimension, score: float) -> str:
        """Generate default feedback text for a dimension score."""
        if score >= 0.9:
            quality = "excellent"
        elif score >= 0.75:
            quality = "good"
        elif score >= 0.6:
            quality = "adequate"
        elif score >= 0.4:
            quality = "below average"
        else:
            quality = "poor"

        return f"{dimension.value.capitalize()} is {quality} ({score:.2f})"
