"""Python calling contract for the dual-engine
evaluation aggregate core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Evaluation aggregate judgement (simplified METEOR
  unigram match / fragment penalty, CostMetrics
  compute total/cost/tokens-per-second, MetricAggregator
  mean / sample std-dev / confidence interval /
  summary / all-metrics) lives ONLY in the TypeScript
  core ``sidecar/src/evaluation-aggregate.ts``,
  validator judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/evaluation/metrics.py`` meteor_score /
  CostMetrics.compute / MetricAggregator was deleted
  when this contract landed; those functions are now
  thin adapters that call the judge_* functions below,
  which extract typed facts in the old order (token
  identity codes, numeric operand facts, percentile
  outcome facts from the numpy percentile authority,
  so refusal errors surface exactly where the deleted
  code would have raised). Aggregator state stays
  Python single truth; only typed facts cross IPC --
  token codes, exact integers / doubles, percentile
  outcomes. Reference/hypothesis text, metric names,
  user content and credentials never cross; metric
  names refill locally by index. BLEU/ROUGE stay with
  their mature authorities (sacrebleu / rouge-score),
  percentile stays with the numpy authority, and the
  toxicity/bias/harmful keyword heuristics are not
  moved (sensitive-content surface).
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  score is fabricated.

Space: evaluation rows carry no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``evaluation_aggregate_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``evaluation.aggregate``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.aggregate_value import (
    aggregate_decode_num,
    aggregate_error_parts,
    aggregate_verdict_count,
    aggregate_verdict_float,
    judged_aggregate_groups,
    judged_aggregate_method,
    judged_aggregate_params,
    judged_aggregate_space,
    judged_aggregate_tokens,
    judged_aggregate_envelope,
    judged_aggregate_num_fact,
    judged_aggregate_outcome,
    judged_aggregate_values,
    judged_aggregate_verdict,
)
from src.common.failure_value import failure_text_or_empty

from .computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset(
    {"meteor", "cost", "mean", "std_dev",
     "confidence_interval", "summary", "all_metrics"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "evaluation-aggregate.ts"
)


class EvaluationAggregateContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class EvaluationAggregateRefusalError(EvaluationAggregateContractError):
    """The TS evaluation aggregate core refused; ``reason``
    is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    aggregate-check: a container space stringified (secret fields
    included) into the IPC envelope and a huge space rode; garbage
    reads the global bucket, never repr.
    """
    return judged_aggregate_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    aggregate-check: unhashable method crashed, unknown method
    echoed, bare-string params crashed, secret params rode, huge
    space rode. All judged fail-closed, nothing echoes.
    """
    judged_method = judged_aggregate_method(method, METHODS)
    if judged_method is None:
        raise EvaluationAggregateContractError(
            "unknown evaluation aggregate method")
    judged_space = judged_aggregate_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_aggregate_params(params)
    if judged_params is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # aggregate-check-c: shadow ok/result/error fields are
    # those fields, an ok beside a present error never hides
    # the refusal, evil mapping hooks never run.
    fields = judged_aggregate_envelope(response)
    if fields is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed response")
    if fields.get("ok") is True:
        return fields.get("result")
    parts = aggregate_error_parts(fields.get("error"))
    if parts["name"] == "EvaluationAggregateCoreError" \
            and parts["reason"]:
        raise EvaluationAggregateRefusalError(
            parts["reason"], parts["message"])
    raise EvaluationAggregateContractError(
        f"{parts['name']}: {parts['message']}")


class EvaluationAggregateClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "evaluation aggregate sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``evaluation.aggregate`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # aggregate-check: garbage envelope fields rode IPC (secret
        # included), a non-mapping outcome crashed, and sidecar
        # exceptions echoed raw. Garbage raises before the call
        # (zero sidecar touch); exceptions keep only the type name,
        # except a typed TS refusal mapped back to the envelope.
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "evaluation aggregate op has no IPC envelope "
                "without a Space"
            )
        from src.common.report_value import _fields
        envelope = _fields(
            request, ("space_id", "method", "params"))
        if envelope is None:
            raise SidecarUnavailableError(
                "evaluation aggregate op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_aggregate_space(envelope.get("space_id"))
        method = judged_aggregate_method(envelope.get("method"), METHODS)
        params = judged_aggregate_params(envelope.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "evaluation aggregate op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "evaluation.aggregate",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "EvaluationAggregateCoreError":
                return {"ok": False, "error": {
                    "name": "EvaluationAggregateCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "evaluation aggregate sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        judged_outcome = judged_aggregate_outcome(outcome)
        if judged_outcome is None:
            raise SidecarUnavailableError(
                "evaluation aggregate sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": judged_outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: EvaluationAggregateClient | None = None


def default_client() -> EvaluationAggregateClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = EvaluationAggregateClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_EVALUATION_AGGREGATE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> EvaluationAggregateClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return EvaluationAggregateClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: EvaluationAggregateClient | None = None


def resident_test_client() -> EvaluationAggregateClient:
    """Explicit resident test transport against the in-repo
    TS core: one Node driver process per Python process,
    JSON lines in/out. Production uses the supervised
    sidecar transport."""
    global _resident_client
    if _resident_client is not None:
        return _resident_client
    import atexit
    import json
    import subprocess
    import threading

    core_uri = default_ts_core_path().as_uri()
    driver = (
        'import { createInterface } from "node:readline";'
        f'import {{ dispatchEvaluationAggregate }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchEvaluationAggregate(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason } }) + '\\n');"
        "  }"
        "}"
    )
    node = os.environ.get("JARVIS_NODE_BIN") or "node"
    proc = subprocess.Popen(
        [node, "--input-type=module", "-e", driver],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    atexit.register(proc.terminate)
    lock = threading.Lock()

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        with lock:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "evaluation aggregate resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "evaluation aggregate resident test driver closed")
            return json.loads(line)

    _resident_client = EvaluationAggregateClient(transport)
    return _resident_client


_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


def _raise_verdict_error(verdict: Any) -> dict[str, Any]:
    """Judged verdict mapping, or raise: malformed verdict and
    container/unknown error shapes fail closed neutral, never
    echo; a known typed error still surfaces its class."""
    judged = judged_aggregate_verdict(verdict)
    if judged is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    error = judged.get("error")
    if error:
        from src.common.report_value import judged_report_vocab
        name = judged_report_vocab(
            error, tuple(_ERROR_CLASSES) + ("PercentileError",))
        message = failure_text_or_empty(judged.get("message"))
        from src.common.aggregate_value import aggregate_text
        if not message or aggregate_text(message) != message:
            message = "evaluation aggregate failed"
        if name == "PercentileError":
            from src.common.percentile import PercentileError

            raise PercentileError(message)
        if name in _ERROR_CLASSES:
            raise _ERROR_CLASSES[name](message)
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return judged


def _verdict_float(verdict: dict[str, Any], key: str) -> float:
    number = aggregate_verdict_float(verdict, key)
    if number is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return number


def _judged_values(values: Any) -> list[Any]:
    judged = judged_aggregate_values(values)
    if judged is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate values must be a list")
    return judged


def _num_fact(value: Any) -> dict[str, Any]:
    """Numeric operand fact (aggregate_value sole authority;
    aggregate-check-c giant/evil/-0.0 shapes judged there)."""
    return judged_aggregate_num_fact(value)


def _confidence_fact(value: Any) -> dict[str, Any]:
    """Confidence fact: numeric as above; a hashable
    non-numeric keeps the deleted z-table fallback
    (dict get default); unhashable captures the
    TypeError the deleted lookup raised."""
    if type(value) in (bool, int, float):
        return _num_fact(value)
    if type(value) in (list, dict, set):
        # unhashable lookup refusal, without running any
        # evil subclass hash hook (aggregate-check-c)
        return {"t": "error", "class": "TypeError",
                "message": "evaluation aggregate operand refused: "
                           "TypeError"}
    return {"t": "other"}


def _decode_num(fact: Any) -> Any:
    decoded = aggregate_decode_num(fact)
    if decoded is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return decoded


def _percentile_facts(values: list[Any]) -> list[dict[str, Any]]:
    """Percentile outcome facts from the numpy authority
    in deleted summary order (p25, p50, p75), captured
    not raised: the core surfaces them after mean/std/
    min/max exactly where the deleted dict literal
    evaluated them. Empty values never call it."""
    if not values:
        return []
    if any(type(v) not in (bool, int, float) for v in values):
        # evil/garbage operands never reach the percentile
        # authority; the core surfaces the operand refusal
        # first, in deleted order (aggregate-check-c)
        return [{"t": "error", "class": "ValueError",
                 "message": "evaluation aggregate operand "
                            "must be int or float"}] * 3
    from src.common.percentile import percentile

    facts = []
    for pct in (25, 50, 75):
        try:
            facts.append(_num_fact(
                percentile(values, pct, method="linear")))
        except Exception as exc:  # percentile refusal fact
            facts.append({"t": "error",
                          "class": type(exc).__name__,
                          "message": str(exc)})
    return facts


def judge_meteor(ref_tokens: list[str], hyp_tokens: list[str],
                 alpha: Any, beta: Any, gamma: Any) -> float:
    """METEOR verdict from the TS core. Fail closed.
    Tokens identity-encode to shared integer codes;
    token text never crosses IPC."""
    ref = judged_aggregate_tokens(ref_tokens)
    hyp = judged_aggregate_tokens(hyp_tokens)
    if ref is None or hyp is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate tokens must be a list of text")
    codes: dict[str, int] = {}

    def encode(tokens: list[str]) -> list[int]:
        out = []
        for token in tokens:
            if token not in codes:
                codes[token] = len(codes)
            out.append(codes[token])
        return out

    verdict = default_client().call("meteor", GLOBAL_SPACE, {
        "ref": encode(ref),
        "hyp": encode(hyp),
        "alpha": _num_fact(alpha),
        "beta": _num_fact(beta),
        "gamma": _num_fact(gamma),
    })
    verdict = _raise_verdict_error(verdict)
    return _verdict_float(verdict, "value")


def judge_cost(input_tokens: Any, output_tokens: Any,
               cost_per_1k_input: Any, cost_per_1k_output: Any,
               latency_ms: Any) -> dict[str, Any]:
    """CostMetrics.compute verdict from the TS core.
    Fail closed."""
    verdict = default_client().call("cost", GLOBAL_SPACE, {
        "input_tokens": _num_fact(input_tokens),
        "output_tokens": _num_fact(output_tokens),
        "cost_per_1k_input": _num_fact(cost_per_1k_input),
        "cost_per_1k_output": _num_fact(cost_per_1k_output),
        "latency_ms": _num_fact(latency_ms),
    })
    verdict = _raise_verdict_error(verdict)
    total = _decode_num(verdict.get("total"))
    cost = _verdict_float(verdict, "cost")
    tps = _verdict_float(verdict, "tokens_per_second")
    # aggregate-check-c: a fabricated total beside exact
    # token counts, and negative cost/rate beside
    # non-negative inputs, never ride.
    if type(input_tokens) is int and type(output_tokens) is int \
            and total != input_tokens + output_tokens:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    inputs = (input_tokens, output_tokens, cost_per_1k_input,
              cost_per_1k_output, latency_ms)
    if all(type(v) in (int, float) and v >= 0 for v in inputs) \
            and (cost < 0 or tps < 0):
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return {
        "total_tokens": total,
        "cost": cost,
        "tokens_per_second": tps,
    }


def judge_mean(values: list[Any]) -> float:
    """Aggregator mean verdict from the TS core."""
    values = _judged_values(values)
    verdict = default_client().call("mean", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
    })
    verdict = _raise_verdict_error(verdict)
    return _verdict_float(verdict, "value")


def judge_std_dev(values: list[Any]) -> float:
    """Aggregator std-dev verdict from the TS core."""
    values = _judged_values(values)
    verdict = default_client().call("std_dev", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
    })
    verdict = _raise_verdict_error(verdict)
    value = _verdict_float(verdict, "value")
    if value < 0:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return value


def judge_confidence_interval(
        values: list[Any], confidence: Any) -> Any:
    """Aggregator CI verdict from the TS core; the
    degenerate below-two case refills the original
    first value (or 0.0) locally, as deleted."""
    values = _judged_values(values)
    verdict = default_client().call(
        "confidence_interval", GLOBAL_SPACE, {
            "values": [_num_fact(v) for v in values],
            "confidence": _confidence_fact(confidence),
        })
    verdict = _raise_verdict_error(verdict)
    if verdict.get("degenerate") is True:
        if len(values) >= 2:
            raise EvaluationAggregateContractError(
                "evaluation aggregate core refused: "
                "malformed verdict")
        val = values[0] if values else 0.0
        if type(val) is float:
            val = val + 0.0
        return (val, val)
    if len(values) < 2:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    lower = _verdict_float(verdict, "lower")
    upper = _verdict_float(verdict, "upper")
    if lower > upper:
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return (lower, upper)


def _decode_summary(verdict: Any,
                    expected_count: Any = None) -> dict[str, Any]:
    judged = judged_aggregate_verdict(verdict)
    count = aggregate_verdict_count(judged, "count") \
        if judged is not None else None
    if judged is None or count is None or (
            expected_count is not None
            and count != expected_count):
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    summary = {
        "count": count,
        "mean": _verdict_float(judged, "mean"),
        "std_dev": _verdict_float(judged, "std_dev"),
        "min": _decode_num(judged.get("min")),
        "max": _decode_num(judged.get("max")),
        "p25": _verdict_float(judged, "p25"),
        "p50": _verdict_float(judged, "p50"),
        "p75": _verdict_float(judged, "p75"),
    }
    # aggregate-check-c: fabricated ordering (negative
    # std-dev, min>max, percentile inversion, mean outside
    # the range) never rides beside the real values.
    ordered = [summary["min"], summary["p25"], summary["p50"],
               summary["p75"], summary["max"]]
    tolerance = 1e-9 * max(1.0, abs(summary["min"]),
                            abs(summary["max"]))
    if summary["std_dev"] < 0 or any(
            a > b + tolerance
            for a, b in zip(ordered, ordered[1:])) or not (
            summary["min"] - tolerance <= summary["mean"]
            <= summary["max"] + tolerance):
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return summary


def judge_summary(values: list[Any]) -> dict[str, Any]:
    """Aggregator summary verdict from the TS core."""
    values = _judged_values(values)
    verdict = default_client().call("summary", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
        "percentiles": _percentile_facts(values),
    })
    verdict = _raise_verdict_error(verdict)
    return _decode_summary(verdict, len(values))


def judge_all_metrics(
        groups: list[tuple[str, list[Any]]],
) -> dict[str, dict[str, Any]]:
    """Aggregator all-metrics verdict from the TS core;
    metric names refill locally by index."""
    judged_groups = judged_aggregate_groups(groups)
    if judged_groups is None:
        raise EvaluationAggregateContractError(
            "evaluation aggregate groups must be name/values pairs")
    verdict = default_client().call("all_metrics", GLOBAL_SPACE, {
        "groups": [{
            "values": [_num_fact(v) for v in values],
            "percentiles": _percentile_facts(values),
        } for _name, values in judged_groups],
    })
    verdict = _raise_verdict_error(verdict)
    summaries = verdict.get("summaries")
    if type(summaries) not in (list, tuple) \
            or len(summaries) != len(judged_groups):
        raise EvaluationAggregateContractError(
            "evaluation aggregate core refused: malformed verdict")
    return {
        name: _decode_summary(summary, len(values))
        for (name, values), summary
        in zip(judged_groups, summaries, strict=True)
    }
