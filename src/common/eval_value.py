"""Evaluation residual shape judgement sole authority (eval-check).

Judges the Python-side shapes around the TS evaluation cores:
llm-eval ledger scope/fields and stored summary rows, metric
aggregator inputs, benchmark sizing counts, mlops experiment
identity. Before this, a bare-string visible_space_ids widened the
summary to single-character spaces, container space/dataset values
were ``str()``-ified and their reprs became ledger identity/fields,
the aggregator accepted NaN/string/bool values and container
metadata, sizing counts accepted bool and crashed on string/float,
and a container experiment_id rode into mlops results. TS cores
keep all evaluation judgement; this module only judges shapes,
fail-closed. Identity/score judgement delegates to quality_value.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.quality_value import identity_text, score_or_raise
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_eval_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_eval_method = _failure_method_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_eval_params = _failure_params_judged

MAX_SCOPE_IDS = 1000
MAX_BENCH_EVENTS = 1_000_000


def field_text(value: Any) -> str:
    """Ledger field text: real str only, containers never repr-ride.

    Surrogate text reads empty (cannot be stored safely); other
    real text passes through for the TS record_fields cuts.
    """
    if not isinstance(value, str):
        return ""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    return value


def scope_ids(value: Any) -> Optional[list]:
    """Judged visible-space ids; None stays None (no member view).

    A bare string is ONE space (never widened to its characters);
    container/blank/control entries are dropped, deduped, capped.
    An explicitly supplied scope with no judged ids reads [] so
    the caller returns zero rows instead of widening to all.
    """
    if value is None:
        return None
    if isinstance(value, str):
        raw = [value]
    elif type(value) in (list, tuple, set, frozenset):
        raw = list(value)
    else:
        return []
    ids = []
    for item in raw:
        text = identity_text(item)
        if text and text not in ids:
            ids.append(text)
        if len(ids) >= MAX_SCOPE_IDS:
            break
    return ids


def summary_row(row: Any) -> Optional[dict]:
    """One stored llm-eval summary group, judged, or None to skip.

    Tampered groups (blank/container metric, non-finite or
    non-numeric aggregates) never crash or ride into the summary.
    """
    # Stored rows arrive as sqlite3.Row (eval_summary row_factory)
    # or dict; dict subclasses read via dict.__getitem__ so evil
    # hooks never run, other shapes skip.
    if isinstance(row, dict):
        get = lambda k: dict.__getitem__(row, k)  # noqa: E731
    elif type(row).__name__ == "Row" \
            and type(row).__module__ == "sqlite3":
        get = lambda k: row[k]  # noqa: E731
    else:
        return None
    try:
        metric = identity_text(get("metric"))
        count = get("n")
        avg = _finite_number_or_none(get("avg_value"))
        low = _finite_number_or_none(get("min_value"))
        high = _finite_number_or_none(get("max_value"))
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if not metric or not isinstance(count, int) \
            or isinstance(count, bool) or count <= 0:
        return None
    count = int.__int__(count)
    if avg is None or low is None or high is None:
        return None
    if not all(math.isfinite(v) for v in (avg, low, high)):
        return None
    return {"metric": metric, "count": count,
            "avg": round(avg, 6), "min": low, "max": high}


def aggregator_entry(name: Any, value: Any,
                     metadata: Any) -> tuple:
    """Judged (name, value, metadata) or raise fail-closed."""
    text = identity_text(name)
    if not text:
        raise ValueError("metric name must be real text")
    number = score_or_raise(value)
    if metadata is not None and type(metadata) is not dict:
        raise TypeError("metadata must be a dict or None")
    return text, number, metadata


def bench_count(value: Any, name: str) -> int:
    """Real int benchmark count in [1, MAX_BENCH_EVENTS]."""
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < 1 or value > MAX_BENCH_EVENTS:
        raise ValueError(
            f"{name} must be in [1, {MAX_BENCH_EVENTS}]")
    return value


def experiment_id(value: Any) -> str:
    """Real experiment identity or raise; containers never echo."""
    text = identity_text(value)
    if not text:
        raise ValueError("experiment_id must be real text")
    return text


eval_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def eval_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'llm eval core refused')


_EVAL_ERRORS = {
    "validate": {"metric_error", "import_error", "regex_error"},
    "finalize": {"value_error", "name_error", "reason_error"},
    "require_space": {"space_error"},
    "record_fields": {"dataset_error", "model_error",
                      "actor_error"},
}
_EVAL_CODES = {
    "validate": {"unsupported_metric", "output_not_str",
                 "reference_required", "reference_empty",
                 "opik_unavailable", "regex_required"},
    "finalize": {"score_failed", "value_not_finite",
                 "value_out_of_range", "negation_probe_empty",
                 "negation_probe_failed", "negated_match"},
    "require_space": {"space_empty"},
    "record_fields": set(),
}
_EVAL_EXTRA = {"validate": "metric_match",
               "finalize": "use_name",
               "record_fields": "cuts"}


def eval_verdict_or_none(method: Any, params: Any,
                         verdict: Any) -> Optional[dict]:
    """Exact TS llm-eval verdict shape, consistent with facts.

    Only the shapes ``llm-evaluation-judgement.ts`` truly sends:
    plain dict, exact keys, error/code from the per-method sets
    (never both), success extras equal to the facts sent
    (metric_match / use_name / record cuts). Anything else --
    container or unknown error/code, wrapped metric index,
    string use_name, huge/negative/bare-string cuts, extra
    secret keys -- reads None so the caller fails closed
    neutral instead of crashing, echoing, or fabricating.
    """
    if type(method) is not str or method not in _EVAL_ERRORS:
        return None
    if type(params) is not dict or type(verdict) is not dict:
        return None
    error, code = verdict.get("error"), verdict.get("code")
    if error is not None and (type(error) is not str
                              or error not in _EVAL_ERRORS[method]):
        return None
    if code is not None and (type(code) is not str
                             or code not in _EVAL_CODES[method]):
        return None
    if error is not None and code is not None:
        return None
    extra = _EVAL_EXTRA.get(method)
    if error is not None or code is not None:
        if set(verdict) != {"error", "code"}:
            return None
        if method == "finalize":
            if (code == "score_failed") != \
                    (params.get("score_failed") is True):
                # TS judges score failure first, always.
                if params.get("score_failed") is True \
                        or code == "score_failed":
                    return None
            if code in ("negation_probe_empty",
                        "negation_probe_failed", "negated_match") \
                    and params.get("negation_applies") is not True:
                return None
            if code == "value_not_finite" and not (
                    params.get("value_is_nan") is True
                    or params.get("value_is_inf") is True):
                return None
            if code == "value_out_of_range" and \
                    params.get("value_out_of_range") is not True:
                return None
        return {"error": error, "code": code}
    keys = {"error", "code"} | ({extra} if extra else set())
    if set(verdict) != keys:
        return None
    if method == "validate":
        match = verdict["metric_match"]
        if type(match) is not int or not 0 <= match <= 4 \
                or match != params.get("metric_match"):
            return None
    elif method == "finalize":
        if params.get("score_failed") is True:
            return None
        use_name = verdict["use_name"]
        if type(use_name) is not bool \
                or use_name is not params.get("name_present"):
            return None
    elif method == "record_fields":
        cuts = verdict["cuts"]
        expected = []
        for field in ("dataset", "model", "actor"):
            length = params.get(f"{field}_length")
            if type(length) is not int:
                return None
            expected.append(min(max(length, 0), 128))
        if type(cuts) is not list or len(cuts) != 3 \
                or any(type(c) is not int for c in cuts) \
                or cuts != expected:
            return None
    return dict(verdict)


# --- knowledge retrieval evaluation (eval-check-c) -------------------------
# Provider/probe/row/sweep/comparison shapes around
# src/knowledge/evaluation.py. Before this, container provider/base/key
# crashed raw, unknown provider echoed unbounded, credential URLs rode
# into report notes, probe read unbounded payloads and str()-ified
# model names, bare-string relevant/ranked widened to characters,
# marker/abstained "false" read true, NaN top score read confident,
# NaN/out-of-range metrics rode summaries, empty sweep fabricated a
# recommended threshold set holding abstention, container
# calibrated_for rode into env, comparison rows forged lines and
# secret reprs, bare-string providers widened to characters,
# available="false" expanded, and NaN baseline metrics read
# regression=False (fake pass).

MAX_EVAL_TEXT = 512
MAX_EVAL_IDS = 1000
MAX_EVAL_GRID = 64
MAX_EVAL_MODELS = 1000


def eval_text(value: Any, cap: int = MAX_EVAL_TEXT) -> Optional[str]:
    """Bounded single-line real text or None; never repr-rides."""
    if type(cap) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def provider_key(value: Any) -> Optional[str]:
    """Provider name; None/blank keeps the hashing default."""
    if value is None or (type(value) is str and not value.strip()):
        return "hashing"
    text = eval_text(value, 64)
    return text.lower() if text else None


def optional_eval_text(value: Any, field: str) -> Optional[str]:
    """Optional override text; blank falls back, garbage raises."""
    if value is None or (type(value) is str and not value.strip()):
        return None
    text = eval_text(value)
    if text is None:
        raise ValueError(f"{field} must be bounded text")
    return text


def eval_base_url(value: Any) -> Optional[str]:
    """http(s) base URL, no userinfo/query/fragment; else None.

    Delegates to the integration config authority so a credential
    URL can never ride into a report note or a probe request.
    """
    text = eval_text(value, 2048)
    if text is None:
        return None
    from src.common.integration_value import (
        base_url_or_raise as _judged)
    try:
        judged = _judged(text)
    except ValueError:
        return None
    return judged.rstrip("/") or None


def eval_score(value: Any) -> Optional[float]:
    """Finite exact-number score or None (bool/str/NaN never pass)."""
    number = _finite_number_or_none(value)
    if number is None or abs(number) > 1e6:
        return None
    return number


def eval_unit(value: Any) -> Optional[float]:
    """Finite metric in [0, 1] or None."""
    number = eval_score(value)
    if number is None or not 0.0 <= number <= 1.0:
        return None
    return number


def eval_count(value: Any, cap: int = 1_000_000) -> int:
    """Exact non-negative count; garbage reads 0."""
    if type(value) is not int or value < 0 or type(cap) is not int:
        return 0
    return min(value, cap)


def eval_ids(value: Any) -> list:
    """Id list; a bare string is ONE id, garbage entries dropped."""
    if type(value) is str:
        raw = [value]
    elif type(value) in (list, tuple):
        raw = list(value)
    else:
        return []
    ids = []
    for item in raw[:MAX_EVAL_IDS]:
        text = eval_text(item, 256)
        if text and text not in ids:
            ids.append(text)
    return ids


def eval_grid(value: Any) -> Optional[list]:
    """Threshold grid: bounded exact finite values in [0, 1]."""
    if type(value) not in (list, tuple) or not value:
        return None
    if len(value) > MAX_EVAL_GRID:
        return None
    grid = []
    for item in value:
        number = eval_unit(item)
        if number is None:
            return None
        if number not in grid:
            grid.append(number)
    return grid or None


def eval_model_names(value: Any) -> list:
    """Ollama model names: exact bounded text only, capped."""
    if type(value) is not list:
        return []
    names = []
    for item in value[:MAX_EVAL_MODELS]:
        if type(item) is not dict:
            continue
        text = eval_text(item.get("name"), 256)
        if text and text not in names:
            names.append(text)
    return sorted(names)


# --- assertion-set judgement (Promptfoo audit 2026-12-29) ------------------
# Promptfoo's matrix evals mix deterministic assertions (contains,
# is-json, cost, latency: free, exact) with model-graded ones
# (llm-rubric, g-eval: every check spends grader tokens), scored as
# a weighted set against a threshold. Jarvis had eval shapes but no
# authority telling the two apart, so a model-graded check could
# ride in with no grader chosen (or a silent default), and a grader
# could be attached to a deterministic set and spend for nothing.
# Judged here, fail-closed: exact types, exact weights, threshold
# in (0, 1], model-graded sets require an explicitly chosen grader
# model (no default model), deterministic sets refuse one.

_DETERMINISTIC_ASSERTIONS = frozenset({
    "contains", "icontains", "equals", "is-json", "regex",
    "cost", "latency"})
_MODEL_ASSERTIONS = frozenset({"llm-rubric", "g-eval", "factuality"})
MAX_ASSERTIONS = 64
MAX_ASSERTION_WEIGHT = 100.0


def judged_assertion_set(value: Any) -> Optional[dict]:
    """Judged assertion set, or None; garbage never defaults."""
    if type(value) is not dict:
        return None
    if not {"assertions", "threshold"} <= set(value) \
            <= {"assertions", "threshold", "grader_model"}:
        return None
    threshold = value["threshold"]
    if type(threshold) not in (int, float) \
            or not math.isfinite(threshold) \
            or not 0 < threshold <= 1:
        return None
    raw = value["assertions"]
    if type(raw) is not list or not 1 <= len(raw) <= MAX_ASSERTIONS:
        return None
    assertions = []
    model_graded = False
    for item in raw:
        if type(item) is not dict or set(item) != {"type", "weight"}:
            return None
        kind, weight = item["type"], item["weight"]
        if type(kind) is not str or kind not in (
                _DETERMINISTIC_ASSERTIONS | _MODEL_ASSERTIONS):
            return None
        if type(weight) not in (int, float) \
                or not math.isfinite(weight) \
                or not 0 < weight <= MAX_ASSERTION_WEIGHT:
            return None
        model_graded = model_graded or kind in _MODEL_ASSERTIONS
        assertions.append({"type": kind, "weight": float(weight)})
    grader = value.get("grader_model")
    if model_graded:
        grader = eval_text(grader, 256)
        if grader is None:
            return None
    elif grader is not None:
        return None
    return {"assertions": assertions,
            "threshold": float(threshold),
            "grader_model": grader,
            "model_graded": model_graded}


def assertion_set_may_pass(spec: Any, outcomes: Any) -> bool:
    """Weighted pass only on exact aligned bool outcomes."""
    judged = judged_assertion_set(spec)
    if judged is None or type(outcomes) is not list:
        return False
    assertions = judged["assertions"]
    if len(outcomes) != len(assertions) \
            or any(type(o) is not bool for o in outcomes):
        return False
    total = sum(a["weight"] for a in assertions)
    earned = sum(a["weight"] for a, o in zip(assertions, outcomes) if o)
    return earned / total >= judged["threshold"]


def judged_online_sample(trace_id: Any, rule_id: Any,
                         rate: Any) -> Optional[bool]:
    """Deterministic online-evaluation sampling verdict (Opik audit).

    Online rules score a sampled share of production traces. The
    sample decision must be a pure function of (rule_id, trace_id):
    re-ingesting the same trace can never flip whether it is scored
    (upstream random sampling has exactly that lossy edge), and
    raising the rate never un-samples a trace already in. Exact
    bounded ids (no surrounding whitespace) and an exact rate in
    [0, 1] only; garbage reads None, never a guessed sample.
    """
    trace = eval_text(trace_id, 256)
    rule = eval_text(rule_id, 256)
    if trace is None or rule is None:
        return None
    if trace != trace_id or rule != rule_id:
        return None
    unit = eval_unit(rate)
    if unit is None:
        return None
    if unit == 0.0:
        return False
    if unit == 1.0:
        return True
    import hashlib
    digest = hashlib.sha256(
        f"{rule}\x00{trace}".encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") / 2**64
    return bucket < unit


def online_sample_may_score(trace_id: Any, rule_id: Any,
                            rate: Any) -> bool:
    """True only when the judged sample includes this trace."""
    return judged_online_sample(trace_id, rule_id, rate) is True


# DeepEval audit (2026-12-29, Apache-2.0 design): every metric
# carries a direction, a threshold and an explanation. Jarvis had
# unit scores but no direction authority, so a lower-is-better
# metric (hallucination/toxicity style) read higher-is-better
# would pass the worst output, and a bare judge score with no
# explanation could gate a release. Sole authority here.
_METRIC_DIRECTIONS = ("higher_is_better", "lower_is_better")
MAX_METRIC_EXPLANATION = 2048


def judged_metric_verdict(score: Any, threshold: Any,
                          direction: Any,
                          explanation: Any) -> Optional[str]:
    """pass/fail/refuse_no_explanation, or None on garbage.

    Direction is exact spelling; score and threshold are exact
    unit numbers (bool/str/NaN/out-of-range read None, never a
    guessed pass). The boundary is inclusive. A valid score
    with no bounded explanation refuses: an unexplained judge
    number never gates anything.
    """
    judged_score = eval_unit(score)
    judged_threshold = eval_unit(threshold)
    if judged_score is None or judged_threshold is None:
        return None
    if type(direction) is not str \
            or direction not in _METRIC_DIRECTIONS:
        return None
    if eval_text(explanation, MAX_METRIC_EXPLANATION) is None:
        return "refuse_no_explanation"
    if direction == "higher_is_better":
        return "pass" if judged_score >= judged_threshold else "fail"
    return "pass" if judged_score <= judged_threshold else "fail"


def metric_case_may_pass(score: Any, threshold: Any,
                         direction: Any, explanation: Any) -> bool:
    """Only an explained, direction-correct pass may pass."""
    return judged_metric_verdict(
        score, threshold, direction, explanation) == "pass"


# Phoenix audit (ELv2, design only): versioned datasets and
# experiments are comparable only on the same dataset version,
# the same evaluator set, and the same completed sample count;
# a newer dataset version never silently compares against an
# older run, and an incomplete run never compares at all.


MAX_EVALUATORS = 64
MAX_EXPERIMENT_SAMPLES = 1_000_000


def judged_experiment_run(value: Any) -> Optional[dict]:
    """Judged completed experiment run, or None; garbage refused."""
    if type(value) is not dict or set(value) != {
            "dataset_id", "dataset_version", "evaluators",
            "status", "sample_count"}:
        return None
    if value["status"] != "complete":
        return None
    dataset_id = eval_text(value["dataset_id"], 256)
    version = eval_text(value["dataset_version"], 256)
    if dataset_id is None or version is None:
        return None
    raw = value["evaluators"]
    if type(raw) is not list or not 1 <= len(raw) <= MAX_EVALUATORS:
        return None
    evaluators = []
    for item in raw:
        name = eval_text(item, 256)
        if name is None or name in evaluators:
            return None
        evaluators.append(name)
    count = value["sample_count"]
    if type(count) is not int \
            or not 1 <= count <= MAX_EXPERIMENT_SAMPLES:
        return None
    return {"dataset_id": dataset_id, "dataset_version": version,
            "evaluators": evaluators, "status": "complete",
            "sample_count": count}


def experiments_may_compare(left: Any, right: Any) -> bool:
    """Compare only same dataset version, evaluators, samples."""
    a = judged_experiment_run(left)
    b = judged_experiment_run(right)
    if a is None or b is None:
        return False
    return (a["dataset_id"] == b["dataset_id"]
            and a["dataset_version"] == b["dataset_version"]
            and sorted(a["evaluators"]) == sorted(b["evaluators"])
            and a["sample_count"] == b["sample_count"])
