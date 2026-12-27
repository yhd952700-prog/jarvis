"""Python calling contract for the dual-engine
employee quality judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Employee quality judgement (status counts in
  first-seen order, terminal/in-progress split,
  completion/failure rates, average completed
  duration with missing-timestamp count, attempt
  total, last-task selection, manual retry/takeover
  rework counts, availability and note selection)
  lives ONLY in the TypeScript core
  ``sidecar/src/employee-quality.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/gateway/employees_ext.py`` (_quality_for)
  was deleted when this contract landed; that
  module is now a thin adapter that reads the task
  ledger rows, extracts typed facts (status
  strings, numeric conversion-outcome facts,
  takeover parse/match booleans, retry count) and
  refills the employee name and last-task
  timestamp text locally. Employee names, task ids
  and detail_json bodies never cross IPC. The
  ledger-missing/query-failed fail-soft empty face
  stays Python and does not call the core.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  quality verdict is fabricated.

Space: quality is read under the account gate the
gateway owns and travels under the global_legacy
envelope. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``employee_quality_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``employees.quality``; the default client is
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

from src.common.quality_value import (
    error_parts,
    method_or_none,
    outcome_or_none,
    identity_text,
    params_or_none,
    space_or_none,
)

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

METHODS = frozenset({"quality"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "employee-quality.ts"
)


class EmployeeQualityContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class EmployeeQualityRefusalError(EmployeeQualityContractError):
    """The TS employee quality core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    Garbage space shapes fail closed (quality_value): a container
    never repr-rides into the envelope and never widens to global.
    """
    space = space_or_none(space_id, GLOBAL_SPACE)
    if space is None:
        raise EmployeeQualityContractError("invalid employee quality space")
    return space


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged = method_or_none(method, METHODS)
    judged_params = params_or_none(params)
    if judged is None or judged_params is None:
        raise EmployeeQualityContractError("unknown employee quality method or params")
    return {
        "method": judged,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    parts = error_parts(response)
    if parts is None:
        if isinstance(response, Mapping) and response.get("ok") is True:
            return response.get("result")
        raise EmployeeQualityContractError("invalid employee quality response")
    name, message, reason, params = parts
    if name == "EmployeeQualityCoreError" and reason:
        raise EmployeeQualityRefusalError(reason, message, params)
    raise EmployeeQualityContractError(f"{name}: {message}")


class EmployeeQualityClient:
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
                f"employee quality sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``employees.quality`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = space_or_none(
            request.get("space_id")
            if isinstance(request, Mapping) else None,
            "") or ""
        if not space_id:
            raise SidecarUnavailableError(
                "employee quality op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "employees.quality",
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
                    "EmployeeQualityCoreError":
                return {"ok": False, "error": {
                    "name": "EmployeeQualityCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "employee quality sidecar unavailable: "
                f"{message}") from exc
        judged = outcome_or_none(outcome)
        if judged is None and not (
                isinstance(outcome, Mapping)
                and outcome.get("outcome") is None):
            raise SidecarUnavailableError(
                "employee quality sidecar returned invalid outcome")
        return {"ok": True, "result": judged}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: EmployeeQualityClient | None = None


def default_client() -> EmployeeQualityClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = EmployeeQualityClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_EMPLOYEE_QUALITY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> EmployeeQualityClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return EmployeeQualityClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: EmployeeQualityClient | None = None


def resident_test_client() -> EmployeeQualityClient:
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
        f'import {{ dispatchEmployeeQuality }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchEmployeeQuality(req);"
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
                    "employee quality resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "employee quality resident test driver closed")
            return json.loads(line)

    _resident_client = EmployeeQualityClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = params_or_none(params)
    if judged_params is None:
        raise EmployeeQualityContractError(
            "unknown employee quality method or params")
    return default_client().call(
        method, envelope_space_id(space_id), judged_params)


def _error_fact(exc: Exception) -> dict[str, Any]:
    return {"kind": "error", "error_type": type(exc).__name__,
            "message": str(exc)}


def attempt_fact(value: Any) -> dict[str, Any]:
    """Typed attempt fact: the int(value or 0) conversion
    outcome only; the TS core replays errors in row
    order and owns the total. The value crosses as a
    decimal string so bigint attempts stay exact."""
    try:
        return {"kind": "int", "value": str(int(value or 0))}
    except Exception as exc:  # conversion outcome fact
        return _error_fact(exc)


def stamp_fact(value: Any) -> dict[str, Any]:
    """Typed timestamp fact: null, the float(value)
    conversion outcome, or its error. Non-finite
    values cross as strings."""
    import math

    if value is None:
        return {"kind": "null"}
    try:
        number = float(value)
    except Exception as exc:  # conversion outcome fact
        return _error_fact(exc)
    if math.isnan(number):
        encoded: Any = "NaN"
    elif math.isinf(number):
        encoded = "Infinity" if number > 0 else "-Infinity"
    else:
        encoded = number
    return {"kind": "float", "value": encoded}


def takeover_fact(detail_json: Any, name: str) -> dict[str, Any]:
    """Typed takeover fact: parse outcome and whether
    the previous assignee matches ``name``. The
    detail body and employee name stay local; only
    the skip/match/error outcome crosses IPC."""
    import json

    try:
        detail = json.loads(detail_json or "{}")
    except (TypeError, ValueError):
        return {"kind": "skip"}
    if not isinstance(detail, Mapping):
        return {"kind": "skip"}
    previous = detail.get("previous_assignee")
    if not isinstance(previous, Mapping):
        return {"kind": "match", "matched": False}
    # Container name/id never match by repr (quality_value).
    prev_name = identity_text(previous.get("name"))
    prev_id = identity_text(previous.get("id"))
    judged_name = identity_text(name)
    return {"kind": "match",
            "matched": bool(judged_name) and (
                prev_name == judged_name or prev_id == judged_name)}


_PYTHON_ERROR_TYPES = {
    "ValueError": ValueError,
    "OverflowError": OverflowError,
    "TypeError": TypeError,
    "AttributeError": AttributeError,
}


def judge_or_python_error(
    method: str,
    params: Mapping[str, Any],
) -> dict[str, Any]:
    """Judge via TS; a Python-semantics error verdict
    (a replayed conversion/attribute error) is
    re-raised as that Python error type."""
    try:
        return judge(method, GLOBAL_SPACE, params)
    except EmployeeQualityRefusalError as exc:
        reason = exc.reason or ""
        if reason.startswith("python_error_"):
            error_type = _PYTHON_ERROR_TYPES.get(
                reason.removeprefix("python_error_"))
            if error_type is not None:
                raise error_type(str(exc)) from None
        raise
