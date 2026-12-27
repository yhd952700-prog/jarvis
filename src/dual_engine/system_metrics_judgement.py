"""Python calling contract for the dual-engine
system-metrics judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The host/process metrics verdicts (formerly
  ``src/common/system_metrics.py``: the interval
  gate, the pid gate, the percent finite/
  non-negative/clamp gate, the RSS integer/
  non-negative gate, the RSS/total percent and
  the sampling-failure unification, in old
  short-circuit order) live ONLY in the TypeScript
  core ``sidecar/src/system-metrics-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: kind booleans, probe error sources
  and numeric encodings (float repr text, integer
  decimal text). Exception text and reprs never
  cross IPC and are refilled locally; psutil
  sampling stays Python probe/executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: system-metrics calls carry no Space of
their own and travel under the ``global_legacy``
envelope. The TS core refuses a payload
``space_id`` / ``system_metrics_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``system.metrics``; the default client is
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

METHODS = frozenset({"system_metrics"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "system-metrics-judgement.ts"
)


class SystemMetricsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SystemMetricsRefusalError(SystemMetricsContractError):
    """The TS system_metrics core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        from src.common.metrics_value import judged_metric_params
        self.params = judged_metric_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Container/overlong garbage reads the global bucket, never a
    str() repr (secrets included) into the IPC envelope."""
    from src.common.metrics_value import judged_metric_space
    return judged_metric_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.metrics_value import (
        judged_metric_method, judged_metric_params)
    judged_method = judged_metric_method(method, METHODS)
    if judged_method is None:
        raise SystemMetricsContractError("unknown system_metrics method")
    judged_params = judged_metric_params(params)
    if judged_params is None:
        raise SystemMetricsContractError("system_metrics params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.metrics_value import metric_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = metric_error_parts(error, "system_metrics core refused")
    if parts["name"] == "SystemMetricsCoreError" and parts["reason"]:
        raise SystemMetricsRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise SystemMetricsContractError(f"{parts['name']}: {parts['message']}")


class SystemMetricsClient:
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
                "system_metrics sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``system.metrics`` with op = metrics method. A TS refusal is mapped
    back to the envelope; transport failure raises and the caller
    fails closed - never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.metrics_value import (
            judged_metric_method, judged_metric_params,
            judged_metric_space, metric_error_parts)
        space_id = judged_metric_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "system_metrics op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "system.metrics",
                {
                    "space_id": space_id,
                    "op": judged_metric_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_metric_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == "SystemMetricsCoreError":
                parts = metric_error_parts({
                    "name": "SystemMetricsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}, "system_metrics core refused")
                return {"ok": False, "error": parts}
            raise SidecarUnavailableError(
                "system_metrics sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "system_metrics sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SystemMetricsClient | None = None


def default_client() -> SystemMetricsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SystemMetricsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SYSTEM_METRICS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SystemMetricsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SystemMetricsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: SystemMetricsClient | None = None


def resident_test_client() -> SystemMetricsClient:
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
        f'import {{ dispatchSystemMetrics }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchSystemMetrics(req);"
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
                    "system_metrics resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "system_metrics resident test driver closed")
            return json.loads(line)

    _resident_client = SystemMetricsClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(
        method, space_id, params)
