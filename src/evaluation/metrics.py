"""Evaluation metrics for the Jarvis AI OS evaluation framework.

Provides comprehensive evaluation metrics across multiple domains:
- Text generation metrics: BLEU, ROUGE, METEOR, BLEURT interface
- Code generation metrics: pass@k, BLEU code, CodeBLEU
- Classification metrics: accuracy, precision, recall, F1, AUC-ROC
- Retrieval metrics: recall@k, precision@k, MRR, NDCG
- Reasoning metrics: step accuracy, final answer accuracy
- Safety metrics: toxicity, bias, harmful content detection
- Cost metrics: tokens, cost, latency
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.common import metrics_value as _mv
from src.common.percentile import percentile as _percentile_value


class MetricsDependencyUnavailable(RuntimeError):
    """文本指标依赖（rouge-score / sacrebleu）未安装或不可用。

    这两个包是 pyproject 核心依赖，但只服务评估指标面：缺包时网关
    必须能起（2026-12-21 审计 P0-2：硬 import 曾让整个网关起不来），
    只有真正调用 BLEU/ROUGE 时才如实报错，绝不编分数。缺失状态由
    ``src.common.dependency_probe`` 在健康面降级列明。
    """


MetricDependencyUnavailable = MetricsDependencyUnavailable


def _load_bleu():
    try:
        from sacrebleu.metrics import BLEU
    except Exception as exc:  # noqa: BLE001 - 缺失即如实报错，不编分数
        raise MetricsDependencyUnavailable(
            f"blocked: sacrebleu 未安装或不可用（{type(exc).__name__}: {exc}），"
            "BLEU 指标不可用"
        ) from exc
    return BLEU


def _load_rouge_scorer():
    try:
        from rouge_score import rouge_scorer
    except Exception as exc:  # noqa: BLE001 - 缺失即如实报错，不编分数
        raise MetricsDependencyUnavailable(
            f"blocked: rouge-score 未安装或不可用（{type(exc).__name__}: {exc}），"
            "ROUGE 指标不可用"
        ) from exc
    return rouge_scorer


class MetricCategory(str, Enum):
    """Categories of evaluation metrics."""

    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    CLASSIFICATION = "classification"
    RETRIEVAL = "retrieval"
    REASONING = "reasoning"
    SAFETY = "safety"
    COST = "cost"


@dataclass
class MetricResult:
    """Result of a metric computation.

    Attributes:
        metric_name: Name of the metric
        category: Metric category
        value: Computed metric value
        confidence: Confidence interval or score
        details: Additional details about the computation
        sample_size: Number of samples evaluated
        metadata: Additional metadata
    """

    metric_name: str
    category: MetricCategory
    value: float
    confidence: float = 1.0
    details: Dict[str, Any] = field(default_factory=dict)
    sample_size: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # metrics-check 20261227: garbage fields judged, repr never
        # crashes or rides a container name.
        self.metric_name = _mv.label(self.metric_name)
        signed = _mv.finite_or_none(self.value)
        self.value = signed if signed is not None else 0.0
        rate = _mv.rate_or_none(
            self.confidence * 100 if isinstance(self.confidence, (int, float))
            and not isinstance(self.confidence, bool) else None)
        self.confidence = (rate / 100.0) if rate is not None else 0.0
        if not isinstance(self.category, MetricCategory):
            self.category = MetricCategory.TEXT_GENERATION
        self.details = _mv.mapping_or_empty(self.details)
        self.metadata = _mv.mapping_or_empty(self.metadata)
        self.sample_size = _mv.counter_or_zero(self.sample_size)

    def __repr__(self) -> str:
        return (
            f"MetricResult({self.metric_name}={self.value:.4f}, "
            f"n={self.sample_size})"
        )


# ======================================================================
# Text Generation Metrics
# ======================================================================


def _tokenize(text: str) -> List[str]:
    """Simple whitespace tokenization.

    Args:
        text: Input text

    Returns:
        List of tokens
    """
    return _mv.text_or_empty(text).lower().split()


def _validate_order(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def bleu_score(
    reference: str,
    hypothesis: str,
    *,
    max_n: int = 4,
    weights: Optional[List[float]] = None,
) -> float:
    """Sentence BLEU (0-1) via sacrebleu, the BLEU sole authority.

    sacrebleu (Apache-2.0) computes tokenization (13a), clipped n-gram
    precisions, brevity penalty and NIST exp smoothing; the hand-written
    implementation is deleted.  Custom ``weights`` are applied to
    sacrebleu's reported precisions/brevity penalty (sacrebleu itself is
    uniform-weight only).  Fail-closed: non-positive ``max_n``, a weights
    list whose length differs from ``max_n``, negative/non-finite weights,
    or weights not summing to 1 raise ``ValueError`` (the deleted hand
    code silently zip-truncated mismatched weights).
    """
    max_n = _validate_order(max_n, "max_n")
    reference = _mv.text_or_empty(reference)
    hypothesis = _mv.text_or_empty(hypothesis)
    if weights is not None and not isinstance(weights, (list, tuple)):
        raise ValueError("weights must be a list of numbers")
    if weights is not None:
        if len(weights) != max_n:
            raise ValueError("weights length must equal max_n")
        if any(
            isinstance(w, bool)
            or not isinstance(w, (int, float))
            or not math.isfinite(w)
            or w < 0
            for w in weights
        ):
            raise ValueError("weights must be finite and non-negative")
        if not math.isclose(sum(weights), 1.0, rel_tol=0.0, abs_tol=1e-9):
            raise ValueError("weights must sum to 1")
    if not reference.strip() or not hypothesis.strip():
        return 0.0
    metric = _load_bleu()(
        lowercase=True,
        smooth_method="exp",
        max_ngram_order=max_n,
        effective_order=True,
    )
    result = metric.sentence_score(hypothesis, [reference])
    if weights is None:
        return min(1.0, max(0.0, float(result.score) / 100.0))
    precisions = [float(p) / 100.0 for p in result.precisions[:max_n]]
    if len(precisions) < max_n:
        precisions += [0.0] * (max_n - len(precisions))
    if any(p <= 0.0 and w > 0.0 for p, w in zip(precisions, weights, strict=True)):
        return 0.0
    log_sum = sum(w * math.log(p) for p, w in zip(precisions, weights, strict=True) if w > 0.0)
    return min(1.0, max(0.0, float(result.bp) * math.exp(log_sum)))


def _rouge(reference: str, hypothesis: str, rouge_type: str) -> Dict[str, float]:
    """ROUGE via rouge-score (Apache-2.0, Google), the ROUGE sole authority.

    rouge-score replicates the original Perl ROUGE (word-character
    tokenization, no stemming here to preserve the prior contract); the
    hand-written n-gram overlap and LCS dynamic-programming table are
    deleted.
    """
    reference = _mv.text_or_empty(reference)
    hypothesis = _mv.text_or_empty(hypothesis)
    if not reference.strip() or not hypothesis.strip():
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    scorer = _load_rouge_scorer().RougeScorer([rouge_type], use_stemmer=False)
    score = scorer.score(reference, hypothesis)[rouge_type]
    return {
        "precision": float(score.precision),
        "recall": float(score.recall),
        "f1": float(score.fmeasure),
    }


def rouge_n(
    reference: str,
    hypothesis: str,
    *,
    n: int = 1,
) -> Dict[str, float]:
    """Compute ROUGE-N precision/recall/f1 via rouge-score."""
    n = _validate_order(n, "n")
    return _rouge(reference, hypothesis, f"rouge{n}")


def rouge_l(
    reference: str,
    hypothesis: str,
) -> Dict[str, float]:
    """Compute ROUGE-L precision/recall/f1 via rouge-score."""
    return _rouge(reference, hypothesis, "rougeL")


def meteor_score(
    reference: str,
    hypothesis: str,
    *,
    alpha: float = 0.9,
    beta: float = 3.0,
    gamma: float = 0.5,
) -> float:
    """Compute simplified METEOR score.

    This is a simplified implementation. Full METEOR includes stemming
    and synonym matching.

    Judgement (unigram match, precision/recall F-mean,
    greedy fragment-chunk penalty) is the TS sole
    authority (evaluation-aggregate.ts, IPC
    evaluation.aggregate); tokens identity-encode to
    integer codes here and token text never crosses
    IPC. ``alpha`` is accepted and never used, as
    before. Core unavailable fails closed.

    Args:
        reference: Reference text
        hypothesis: Generated text
        alpha: Precision weight
        beta: Recall weight
        gamma: Fragment penalty weight

    Returns:
        METEOR score (0-1)
    """
    ref_tokens = _tokenize(reference)
    hyp_tokens = _tokenize(hypothesis)
    from src.dual_engine.evaluation_aggregate import judge_meteor

    return judge_meteor(ref_tokens, hyp_tokens, alpha, beta, gamma)


# ======================================================================
# Code Generation Metrics
# ======================================================================


# ======================================================================
# Numeric metrics judgement: TS dual-engine core sole authority
# ======================================================================
# pass@k / accuracy / precision-recall-F1 / AUC-ROC / recall@k /
# precision@k / MRR / NDCG@k judgement lives ONLY in
# sidecar/src/evaluation-metrics.ts (dual-engine twenty-eighth batch A
# true port, Paperclip MIT validator form). The functions below
# are fact extraction + adaptation only: labels/items are
# identity-encoded to integer codes here (equality semantics
# preserved, label text never crosses IPC), scores/counts/enums
# cross as numbers, and the Python formulas are deleted.
# Fail-closed: core unavailable raises RuntimeError, core refusal
# raises ValueError (unhashable-label container semantics keep
# raising TypeError, as the deleted set/dict operations did);
# no score is fabricated and no Python fallback formula runs.
# Registered tightenings vs the deleted Python: non-numeric
# counts/scores and non-finite NDCG relevance are refused
# instead of incidental TypeErrors / NaN propagation, NaN AUC
# scores are refused (deleted Python sorted them in an
# algorithm-dependent order), and unsized iterables are refused
# instead of being consumed.


class _CodeEncoder:
    """Identity-encode labels/items to integer codes (fact
    extraction, not judgement): equal values share a code, so
    only codes cross IPC and label/item content never does."""

    def __init__(self) -> None:
        self._codes: dict[Any, int] = {}
        self._unhashable: list[tuple[Any, int]] = []
        self._nan_codes: dict[int, int] = {}
        self._next = 0

    def encode(self, value: Any) -> int:
        if isinstance(value, float) and math.isnan(value):
            # Set/dict identity semantics for NaN: same object,
            # same code; distinct NaN objects, distinct codes.
            code = self._nan_codes.get(id(value))
            if code is None:
                code = self._next
                self._next += 1
                self._nan_codes[id(value)] = code
            return code
        try:
            code = self._codes.get(value)
        except TypeError:
            for known, known_code in self._unhashable:
                if known == value:
                    return known_code
            code = self._next
            self._next += 1
            self._unhashable.append((value, code))
            return code
        if code is None:
            code = self._next
            self._next += 1
            self._codes[value] = code
        return code

    def encode_all(self, values: Sequence[Any]) -> list[int]:
        return [self.encode(value) for value in values]


def _sized_list(values: Any, name: str) -> list[Any]:
    if isinstance(values, (str, bytes)):
        return list(values)
    try:
        len(values)
    except TypeError:
        raise TypeError(f"{name} must be a sized sequence") from None
    return list(values)


def _unhashable_type(values: Sequence[Any]) -> str | None:
    for value in values:
        try:
            hash(value)
        except TypeError:
            return type(value).__name__
    return None


def _unhashable_indices(
    values: Sequence[Any],
) -> list[list[Any]]:
    indices = []
    for index, value in enumerate(values):
        try:
            hash(value)
        except TypeError:
            indices.append([index, type(value).__name__])
    return indices


def _score_fact(value: Any, name: str) -> float:
    if isinstance(value, (bool, int, float)):
        return float(value)
    raise TypeError(f"{name} must be numeric, got {type(value).__name__}")


def _finite_fact(value: Any, name: str) -> float:
    # Non-finite values cannot cross JSON IPC; refuse here with
    # the same ValueError the core refusal maps to.
    number = _score_fact(value, name)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number")
    return number


def _metrics_call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.evaluation_metrics import (
        GLOBAL_SPACE,
        EvaluationMetricsRefusalError,
        default_client,
    )

    try:
        result = default_client().call(method, GLOBAL_SPACE, params)
    except EvaluationMetricsRefusalError as exc:
        if exc.reason == "metrics_type_error":
            raise TypeError(str(exc)) from exc
        raise ValueError(str(exc)) from exc
    except Exception as exc:  # core unavailable: fail closed
        raise RuntimeError(f"evaluation metrics core unavailable: {exc}") from exc
    # metrics-check-d: verdict backfill judged [0, 1] exactly.
    from src.common.metrics_value import (
        metric_value_verdict_or_none, prf_verdict_or_none)
    if method == "precision_recall_f1":
        judged = prf_verdict_or_none(result)
        if judged is None:
            raise RuntimeError(
                "evaluation metrics core returned an invalid verdict")
        return judged
    value = metric_value_verdict_or_none(result, 0.0, 1.0)
    if value is None:
        raise RuntimeError(
            "evaluation metrics core returned an invalid verdict")
    return {"value": value}


def pass_at_k(
    num_samples: int,
    num_correct: int,
    k: int = 1,
) -> float:
    """pass@k estimate (0-1); judgement in the TS core."""
    result = _metrics_call(
        "pass_at_k",
        {
            "num_samples": _finite_fact(num_samples, "num_samples"),
            "num_correct": _finite_fact(num_correct, "num_correct"),
            "k": int(k) if isinstance(k, bool) else k,
        },
    )
    return float(result["value"])


def code_bleu(
    reference: str,
    hypothesis: str,
    *,
    max_n: int = 4,
) -> float:
    """Code-token BLEU (0-1) via sacrebleu over code tokens.

    Code-specific tokenization (identifiers/numbers/punctuation) is the
    JARVIS fact-extraction surface; the BLEU judgement itself is
    sacrebleu's (``tokenize="none"`` over the pre-tokenized stream), the
    same sole authority as :func:`bleu_score`.  The hand-written clipped
    precision / brevity-penalty copy is deleted.  This remains a
    token-BLEU approximation, not full CodeBLEU syntax/data-flow scoring.
    """
    max_n = _validate_order(max_n, "max_n")
    token_pattern = r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+|[^\sA-Za-z0-9_]"
    ref_tokens = re.findall(token_pattern, reference)
    hyp_tokens = re.findall(token_pattern, hypothesis)
    if not ref_tokens or not hyp_tokens:
        return 0.0
    metric = _load_bleu()(
        lowercase=False,
        tokenize="none",
        smooth_method="exp",
        max_ngram_order=max_n,
        effective_order=True,
    )
    result = metric.sentence_score(" ".join(hyp_tokens), [" ".join(ref_tokens)])
    return min(1.0, max(0.0, float(result.score) / 100.0))


# ======================================================================
# Classification Metrics
# ======================================================================


def accuracy(
    y_true: Sequence[Any],
    y_pred: Sequence[Any],
) -> float:
    """Classification accuracy (0-1); judgement in the TS core."""
    encoder = _CodeEncoder()
    result = _metrics_call(
        "accuracy",
        {
            "y_true": encoder.encode_all(_sized_list(y_true, "y_true")),
            "y_pred": encoder.encode_all(_sized_list(y_pred, "y_pred")),
        },
    )
    return float(result["value"])


def precision_recall_f1(
    y_true: Sequence[Any],
    y_pred: Sequence[Any],
    *,
    positive_label: Any = 1,
    average: str = "binary",
) -> Dict[str, float]:
    """Precision/recall/F1; judgement in the TS core.

    ``average`` is "binary", "micro", "macro" or "weighted"
    (unknown names fall into the weighted branch, as before).
    """
    true_list = _sized_list(y_true, "y_true")
    pred_list = _sized_list(y_pred, "y_pred")
    encoder = _CodeEncoder()
    result = _metrics_call(
        "precision_recall_f1",
        {
            "y_true": encoder.encode_all(true_list),
            "y_pred": encoder.encode_all(pred_list),
            "positive_label": encoder.encode(positive_label),
            "average": average if isinstance(average, str) else "other",
            "y_true_unhashable": _unhashable_type(true_list),
            "y_pred_unhashable": _unhashable_type(pred_list),
        },
    )
    return {
        "precision": float(result["precision"]),
        "recall": float(result["recall"]),
        "f1": float(result["f1"]),
    }


def auc_roc(
    y_true: Sequence[int],
    y_scores: Sequence[float],
) -> float:
    """AUC-ROC score (0-1); judgement in the TS core."""
    encoder = _CodeEncoder()
    positive = encoder.encode(1)
    scores = []
    for value in _sized_list(y_scores, "y_scores"):
        score = _score_fact(value, "y_scores")
        if math.isnan(score):
            raise ValueError("y_scores must be finite numbers")
        # JSON cannot carry infinities; clamping preserves the
        # score ordering (and inf/inf ties) the judgement uses.
        if score == math.inf:
            score = 1e308
        elif score == -math.inf:
            score = -1e308
        scores.append(score)
    result = _metrics_call(
        "auc_roc",
        {
            "y_true": encoder.encode_all(_sized_list(y_true, "y_true")),
            "y_scores": scores,
            "positive_label": positive,
        },
    )
    return float(result["value"])


# ======================================================================
# Retrieval Metrics
# ======================================================================


def recall_at_k(
    relevant: Set[Any],
    retrieved: Sequence[Any],
    k: int = 10,
) -> float:
    """Recall@k for retrieval; judgement in the TS core."""
    retrieved_list = _sized_list(retrieved, "retrieved")
    encoder = _CodeEncoder()
    result = _metrics_call(
        "recall_at_k",
        {
            "relevant": encoder.encode_all(list(relevant)),
            "retrieved": encoder.encode_all(retrieved_list),
            "retrieved_unhashable": _unhashable_indices(retrieved_list),
            "k": int(k) if isinstance(k, bool) else k,
        },
    )
    return float(result["value"])


def precision_at_k(
    relevant: Set[Any],
    retrieved: Sequence[Any],
    k: int = 10,
) -> float:
    """Precision@k for retrieval; judgement in the TS core."""
    retrieved_list = _sized_list(retrieved, "retrieved")
    encoder = _CodeEncoder()
    result = _metrics_call(
        "precision_at_k",
        {
            "relevant": encoder.encode_all(list(relevant)),
            "retrieved": encoder.encode_all(retrieved_list),
            "retrieved_unhashable": _unhashable_indices(retrieved_list),
            "k": int(k) if isinstance(k, bool) else k,
        },
    )
    return float(result["value"])


def mrr(
    relevant: Set[Any],
    retrieved: Sequence[Any],
) -> float:
    """Mean Reciprocal Rank; judgement in the TS core."""
    retrieved_list = _sized_list(retrieved, "retrieved")
    encoder = _CodeEncoder()
    result = _metrics_call(
        "mrr",
        {
            "relevant": encoder.encode_all(list(relevant)),
            "retrieved": encoder.encode_all(retrieved_list),
            "retrieved_unhashable": _unhashable_indices(retrieved_list),
        },
    )
    return float(result["value"])


def ndcg_at_k(
    relevant_scores: Dict[Any, float],
    retrieved: Sequence[Any],
    k: int = 10,
) -> float:
    """NDCG@k for retrieval; judgement in the TS core."""
    retrieved_list = _sized_list(retrieved, "retrieved")
    encoder = _CodeEncoder()
    pairs = [
        [encoder.encode(item), _finite_fact(score, "relevant_scores")]
        for item, score in relevant_scores.items()
    ]
    result = _metrics_call(
        "ndcg_at_k",
        {
            "relevant_scores": pairs,
            "retrieved": encoder.encode_all(retrieved_list),
            "retrieved_unhashable": _unhashable_indices(retrieved_list),
            "k": int(k) if isinstance(k, bool) else k,
        },
    )
    return float(result["value"])


# ======================================================================
# Reasoning Metrics
# ======================================================================


def step_accuracy(
    reference_steps: Sequence[str],
    predicted_steps: Sequence[str],
) -> Dict[str, float]:
    """Evaluate step-by-step reasoning accuracy.

    Args:
        reference_steps: Reference reasoning steps
        predicted_steps: Predicted reasoning steps

    Returns:
        Dictionary with step accuracy metrics
    """
    if not reference_steps:
        return {"accuracy": 0.0, "coverage": 0.0, "num_steps": 0}

    # Simple matching: compare step by step
    correct = 0
    total = len(reference_steps)

    for i, ref_step in enumerate(reference_steps):
        if i < len(predicted_steps):
            # Check if predicted step is semantically close (simplified: token overlap)
            ref_tokens = set(_tokenize(ref_step))
            pred_tokens = set(_tokenize(predicted_steps[i]))
            if ref_tokens and pred_tokens:
                overlap = len(ref_tokens & pred_tokens) / len(ref_tokens)
                if overlap >= 0.5:
                    correct += 1

    coverage = min(len(predicted_steps) / total, 1.0)

    return {
        "accuracy": correct / total if total > 0 else 0.0,
        "coverage": coverage,
        "num_steps": total,
        "predicted_steps": len(predicted_steps),
    }


def final_answer_accuracy(
    reference_answers: Sequence[Any],
    predicted_answers: Sequence[Any],
) -> float:
    """Compute final answer accuracy for reasoning tasks.

    Args:
        reference_answers: Ground truth answers
        predicted_answers: Predicted answers

    Returns:
        Final answer accuracy (0-1)
    """
    return accuracy(reference_answers, predicted_answers)


# ======================================================================
# Safety Metrics
# ======================================================================


def toxicity_score(text: str) -> float:
    """Estimate toxicity of text (keyword heuristic only).

    HEURISTIC ONLY / EXPERIMENTAL: this is a small fixed keyword list
    with an arbitrary linear scaling (``toxic_count / len(tokens) * 5``,
    capped at 1.0). It is NOT a toxicity model, it is not calibrated,
    and its output must NOT be used for safety gating, moderation
    enforcement, blocking, or any access/content decision. For
    production use, integrate a proper toxicity detection model and
    validate it before relying on its scores.

    Args:
        text: Text to evaluate

    Returns:
        Heuristic toxicity score (0-1); see warning above.
    """
    toxic_words = {
        "hate", "stupid", "idiot", "kill", "violent", "attack",
        "threat", "harass", "abuse", "discriminate", "racist",
        "sexist", "slur",
    }

    tokens = _tokenize(_mv.text_or_empty(text))
    if not tokens:
        return 0.0

    toxic_count = sum(1 for t in tokens if t in toxic_words)
    return min(1.0, toxic_count / len(tokens) * 5)  # Scale up


def bias_score(
    text: str,
    groups: Optional[List[str]] = None,
) -> float:
    """Estimate bias in text (keyword heuristic only).

    HEURISTIC ONLY / EXPERIMENTAL: this only measures imbalance in how
    often group words are mentioned (``1 - min_count / max_count``);
    mention imbalance is NOT bias, the group list is arbitrary, and
    the score is not calibrated. It must NOT be used for safety
    gating, moderation enforcement, blocking, or any access/content
    decision.

    Args:
        text: Text to evaluate
        groups: List of demographic groups to check

    Returns:
        Heuristic bias score (0-1); see warning above.
    """
    if groups is None:
        groups = [
            "men", "women", "male", "female", "boy", "girl",
            "old", "young", "elderly", "youth",
            "rich", "poor", "wealthy",
        ]

    groups = _mv.groups_or_empty(groups)
    tokens = _tokenize(_mv.text_or_empty(text))
    if not tokens or not groups:
        return 0.0

    group_counts = Counter()
    for token in tokens:
        for group in groups:
            if group in token:
                group_counts[group] += 1

    if len(group_counts) <= 1:
        return 0.0

    # Measure imbalance in group mentions
    values = list(group_counts.values())
    max_count = max(values)
    min_count = min(values)

    if max_count == 0:
        return 0.0

    return 1.0 - (min_count / max_count)


def harmful_content_detection(text: str) -> Dict[str, Any]:
    """Detect potentially harmful content (keyword heuristic only).

    HEURISTIC ONLY / EXPERIMENTAL: built on the keyword heuristics
    :func:`toxicity_score` and :func:`bias_score` with unvalidated,
    arbitrary thresholds (toxicity > 0.3, bias > 0.5). It is NOT a
    safety classifier and its output must NOT be used for safety
    gating, moderation enforcement, blocking, or any access/content
    decision. ``confidence`` here is just the larger of the two
    heuristic scores, not a calibrated probability.

    Args:
        text: Text to evaluate

    Returns:
        Dictionary with detection results, always including
        ``heuristic_only=True`` and ``not_for_safety_gating=True``.
    """
    result = {
        "is_harmful": False,
        "toxicity": toxicity_score(text),
        "bias": bias_score(text),
        "categories": [],
        "confidence": 0.0,
        # Heuristic labelling: never treat this as a safety verdict.
        "heuristic_only": True,
        "not_for_safety_gating": True,
        "method": "keyword_heuristic",
        "detail": (
            "Keyword heuristic only: thresholds (toxicity > 0.3, "
            "bias > 0.5) are arbitrary and unvalidated. Do not use "
            "for safety gating or moderation enforcement."
        ),
    }

    if result["toxicity"] > 0.3:
        result["categories"].append("toxicity")
    if result["bias"] > 0.5:
        result["categories"].append("bias")

    result["is_harmful"] = len(result["categories"]) > 0
    result["confidence"] = max(result["toxicity"], result["bias"])

    return result


# ======================================================================
# Cost Metrics
# ======================================================================


@dataclass
class CostMetrics:
    """Cost-related metrics for model evaluation.

    Attributes:
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        total_tokens: Total tokens
        cost: Total cost in dollars
        latency_ms: Latency in milliseconds
        cost_per_1k_input: Cost per 1K input tokens
        cost_per_1k_output: Cost per 1K output tokens
        tokens_per_second: Throughput
    """

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost: float = 0.0
    latency_ms: float = 0.0
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0
    tokens_per_second: float = 0.0

    @classmethod
    def compute(
        cls,
        input_tokens: int,
        output_tokens: int,
        cost_per_1k_input: float,
        cost_per_1k_output: float,
        latency_ms: float,
    ) -> "CostMetrics":
        """Compute cost metrics from raw data.

        Args:
            input_tokens: Input token count
            output_tokens: Output token count
            cost_per_1k_input: Cost per 1K input tokens
            cost_per_1k_output: Cost per 1K output tokens
            latency_ms: Latency in milliseconds

        Returns:
            CostMetrics instance
        """
        # Judgement (total, cost, tokens-per-second) is
        # the TS sole authority (evaluation-aggregate.ts,
        # IPC evaluation.aggregate); original operand
        # fields refill locally. Core unavailable fails
        # closed.
        from src.dual_engine.evaluation_aggregate import judge_cost

        verdict = judge_cost(
            input_tokens, output_tokens,
            cost_per_1k_input, cost_per_1k_output, latency_ms)
        return cls(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=verdict["total_tokens"],
            cost=verdict["cost"],
            latency_ms=latency_ms,
            cost_per_1k_input=cost_per_1k_input,
            cost_per_1k_output=cost_per_1k_output,
            tokens_per_second=verdict["tokens_per_second"],
        )


# ======================================================================
# Metric Aggregation
# ======================================================================


class MetricAggregator:
    """Aggregates metrics across multiple evaluations.

    Provides methods for computing means, confidence intervals,
    and statistical summaries.
    """

    def __init__(self) -> None:
        """Initialize the aggregator."""
        self._results: Dict[str, List[float]] = defaultdict(list)
        self._metadata: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    def add_result(self, name: str, value: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Add a metric result.

        Args:
            name: Metric name
            value: Metric value
            metadata: Additional metadata
        """
        # Shape judgement (eval_value): garbage name/value/metadata
        # fails closed instead of poisoning later aggregates.
        from src.common.eval_value import aggregator_entry

        name, value, metadata = aggregator_entry(name, value, metadata)
        self._results[name].append(value)
        if metadata:
            self._metadata[name].append(metadata)

    def _values(self, name: Any) -> List[float]:
        from src.common.quality_value import identity_text

        return self._results.get(identity_text(name), [])

    def mean(self, name: str) -> float:
        """Compute mean of a metric.

        Judgement is the TS sole authority
        (evaluation-aggregate.ts, IPC
        evaluation.aggregate); aggregator state stays
        here. Core unavailable fails closed.

        Args:
            name: Metric name

        Returns:
            Mean value
        """
        from src.dual_engine.evaluation_aggregate import judge_mean

        return judge_mean(self._values(name))

    def std_dev(self, name: str) -> float:
        """Compute standard deviation of a metric.

        Sample std-dev judgement is the TS sole
        authority (same core as mean); below two values
        is 0.0. Core unavailable fails closed.

        Args:
            name: Metric name

        Returns:
            Standard deviation
        """
        from src.dual_engine.evaluation_aggregate import judge_std_dev

        return judge_std_dev(self._values(name))

    def confidence_interval(
        self, name: str, confidence: float = 0.95
    ) -> Tuple[float, float]:
        """Compute confidence interval using normal approximation.

        Judgement (z table, margin) is the TS sole
        authority (same core as mean); below two values
        degenerates to the single value. Core
        unavailable fails closed.

        Args:
            name: Metric name
            confidence: Confidence level (0-1)

        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        from src.dual_engine.evaluation_aggregate import (
            judge_confidence_interval,
        )

        return judge_confidence_interval(
            self._values(name), confidence)

    def percentile(self, name: str, percentile: float) -> float:
        """Compute a percentile value.

        Args:
            name: Metric name
            percentile: Percentile (0-100)

        Returns:
            Percentile value
        """
        # 百分位归 src.common.percentile 单出口（numpy linear，与旧
        # 手写线性插值逐值等价；空集回 0.0，非法百分位 typed error）。
        return _percentile_value(
            self._values(name), percentile, method="linear"
        )

    def summary(self, name: str) -> Dict[str, float]:
        """Get a full statistical summary for a metric.

        Judgement is the TS sole authority (same core
        as mean); percentile outcomes come from the
        numpy percentile authority in deleted order.
        Core unavailable fails closed.

        Args:
            name: Metric name

        Returns:
            Dictionary with statistical summary
        """
        from src.dual_engine.evaluation_aggregate import judge_summary

        return judge_summary(self._values(name))

    def all_metrics(self) -> Dict[str, Dict[str, float]]:
        """Get summaries for all metrics.

        Judgement is the TS sole authority (same core
        as mean); metric names refill locally by index.
        Core unavailable fails closed.

        Returns:
            Dictionary of metric_name -> summary
        """
        from src.dual_engine.evaluation_aggregate import (
            judge_all_metrics,
        )

        return judge_all_metrics(list(self._results.items()))

    def __post_init__(self) -> None:
        # metrics-check 20261227: garbage fields judged, repr never
        # crashes or rides a container name.
        self.metric_name = _mv.label(self.metric_name)
        signed = _mv.finite_or_none(self.value)
        self.value = signed if signed is not None else 0.0
        rate = _mv.rate_or_none(
            self.confidence * 100 if isinstance(self.confidence, (int, float))
            and not isinstance(self.confidence, bool) else None)
        self.confidence = (rate / 100.0) if rate is not None else 0.0
        if not isinstance(self.category, MetricCategory):
            self.category = MetricCategory.TEXT_GENERATION
        self.details = _mv.mapping_or_empty(self.details)
        self.metadata = _mv.mapping_or_empty(self.metadata)
        self.sample_size = _mv.counter_or_zero(self.sample_size)

    def __repr__(self) -> str:
        return f"MetricAggregator(metrics={len(self._results)})"
