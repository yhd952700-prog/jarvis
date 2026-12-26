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

import math
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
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
    """Envelope Space for a call: explicit space, else global bucket."""
    space = str(space_id or "").strip()
    return space or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in METHODS:
        raise EvaluationAggregateContractError(
            f"unknown evaluation aggregate method: {method}")
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(
        error.get("message") or "evaluation aggregate core refused")
    reason = error.get("reason")
    if name == "EvaluationAggregateCoreError" \
            and isinstance(reason, str) and reason:
        raise EvaluationAggregateRefusalError(reason, message)
    raise EvaluationAggregateContractError(f"{name}: {message}")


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
                f"evaluation aggregate sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``evaluation.aggregate`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "evaluation aggregate op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "evaluation.aggregate",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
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
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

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


def _raise_verdict_error(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        if error == "PercentileError":
            from src.common.percentile import PercentileError

            raise PercentileError(
                verdict.get("message")
                or "evaluation aggregate failed: PercentileError")
        raise _ERROR_CLASSES.get(error, ValueError)(
            verdict.get("message")
            or f"evaluation aggregate failed: {error}")


def _num_fact(value: Any) -> dict[str, Any]:
    """Numeric operand fact: exact int (bool as 1/0, as
    Python arithmetic treats it), double, or the
    registered-tightening refusal for non-numeric
    operands (surfaced by the core in evaluation
    order)."""
    if isinstance(value, bool):
        return {"t": "int", "v": "1" if value else "0"}
    if isinstance(value, int):
        return {"t": "int", "v": str(value)}
    if isinstance(value, float):
        if math.isnan(value):
            return {"t": "float", "v": "nan"}
        if math.isinf(value):
            return {"t": "float",
                    "v": "inf" if value > 0 else "-inf"}
        return {"t": "float", "v": value}
    return {
        "t": "error",
        "class": "ValueError",
        "message": (
            "evaluation aggregate operand must be int or "
            f"float, got {type(value).__name__}"),
    }


def _confidence_fact(value: Any) -> dict[str, Any]:
    """Confidence fact: numeric as above; a hashable
    non-numeric keeps the deleted z-table fallback
    (dict get default); unhashable captures the
    TypeError the deleted lookup raised."""
    if isinstance(value, (bool, int, float)):
        return _num_fact(value)
    try:
        hash(value)
    except Exception as exc:  # unhashable lookup refusal
        return {"t": "error", "class": type(exc).__name__,
                "message": str(exc)}
    return {"t": "other"}


def _decode_num(fact: dict[str, Any]) -> Any:
    if fact.get("t") == "int":
        return int(fact["v"])
    return float(fact["v"])


def _percentile_facts(values: list[Any]) -> list[dict[str, Any]]:
    """Percentile outcome facts from the numpy authority
    in deleted summary order (p25, p50, p75), captured
    not raised: the core surfaces them after mean/std/
    min/max exactly where the deleted dict literal
    evaluated them. Empty values never call it."""
    if not values:
        return []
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
    codes: dict[str, int] = {}

    def encode(tokens: list[str]) -> list[int]:
        out = []
        for token in tokens:
            if token not in codes:
                codes[token] = len(codes)
            out.append(codes[token])
        return out

    verdict = default_client().call("meteor", GLOBAL_SPACE, {
        "ref": encode(ref_tokens),
        "hyp": encode(hyp_tokens),
        "alpha": _num_fact(alpha),
        "beta": _num_fact(beta),
        "gamma": _num_fact(gamma),
    })
    _raise_verdict_error(verdict)
    return float(verdict["value"])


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
    _raise_verdict_error(verdict)
    return {
        "total_tokens": _decode_num(verdict["total"]),
        "cost": float(verdict["cost"]),
        "tokens_per_second": float(verdict["tokens_per_second"]),
    }


def judge_mean(values: list[Any]) -> float:
    """Aggregator mean verdict from the TS core."""
    verdict = default_client().call("mean", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
    })
    _raise_verdict_error(verdict)
    return float(verdict["value"])


def judge_std_dev(values: list[Any]) -> float:
    """Aggregator std-dev verdict from the TS core."""
    verdict = default_client().call("std_dev", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
    })
    _raise_verdict_error(verdict)
    return float(verdict["value"])


def judge_confidence_interval(
        values: list[Any], confidence: Any) -> Any:
    """Aggregator CI verdict from the TS core; the
    degenerate below-two case refills the original
    first value (or 0.0) locally, as deleted."""
    verdict = default_client().call(
        "confidence_interval", GLOBAL_SPACE, {
            "values": [_num_fact(v) for v in values],
            "confidence": _confidence_fact(confidence),
        })
    _raise_verdict_error(verdict)
    if verdict.get("degenerate"):
        val = values[0] if values else 0.0
        return (val, val)
    return (float(verdict["lower"]), float(verdict["upper"]))


def _decode_summary(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "count": verdict["count"],
        "mean": float(verdict["mean"]),
        "std_dev": float(verdict["std_dev"]),
        "min": _decode_num(verdict["min"]),
        "max": _decode_num(verdict["max"]),
        "p25": float(verdict["p25"]),
        "p50": float(verdict["p50"]),
        "p75": float(verdict["p75"]),
    }


def judge_summary(values: list[Any]) -> dict[str, Any]:
    """Aggregator summary verdict from the TS core."""
    verdict = default_client().call("summary", GLOBAL_SPACE, {
        "values": [_num_fact(v) for v in values],
        "percentiles": _percentile_facts(values),
    })
    _raise_verdict_error(verdict)
    return _decode_summary(verdict)


def judge_all_metrics(
        groups: list[tuple[str, list[Any]]],
) -> dict[str, dict[str, Any]]:
    """Aggregator all-metrics verdict from the TS core;
    metric names refill locally by index."""
    verdict = default_client().call("all_metrics", GLOBAL_SPACE, {
        "groups": [{
            "values": [_num_fact(v) for v in values],
            "percentiles": _percentile_facts(values),
        } for _name, values in groups],
    })
    _raise_verdict_error(verdict)
    return {
        name: _decode_summary(summary)
        for (name, _values), summary
        in zip(groups, verdict["summaries"], strict=True)
    }
