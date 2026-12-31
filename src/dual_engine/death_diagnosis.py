"""Python calling contract for the dual-engine
death diagnosis core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Death-cause judgement (spawn failure, planned
  replacement, clean exit, signal branches -- SIGKILL
  known killer / probable OOM at RSS >= 90% of limit
  / unknown sender, SIGBUS quota-mmap signature,
  SIGTERM, other signals with or without a log error
  line, nonzero exit with or without log evidence,
  vanished process probable OOM or unlocated;
  located/confidence and evidence / follow-up
  selection; death-kind derivation priority) lives
  ONLY in the TypeScript core
  ``sidecar/src/death-diagnosis.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules
  -- the former Python judgement in
  ``src/observability/death_report.py`` diagnose /
  _derive_death_kind was deleted when this contract
  landed; those functions are now thin adapters that
  extract typed facts (death-kind category, presence
  booleans, exit-code / signal / RSS numeric facts
  with platform signal values, base-evidence codes,
  log error-line presence state) and refill reason /
  killer / spawn-error / log text locally by verdict
  code. That text never crosses IPC; report fields
  and writes stay Python single truth. The error line
  is extracted lazily on the core's request, so
  extraction errors surface exactly where the deleted
  code would have raised.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  diagnosis is fabricated.

Space: death reports carry no Space binding, so
calls travel under the ``global_legacy`` bucket. The
signed envelope and params space must match, and the
TS core refuses a payload ``space_id`` /
``death_diagnosis_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``death.diagnosis``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
import os
import re
import signal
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

METHODS = frozenset({"diagnose", "derive_kind"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "death-diagnosis.ts"
)


class DeathDiagnosisContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DeathDiagnosisRefusalError(DeathDiagnosisContractError):
    """The TS death diagnosis core refused; ``reason``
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
        raise DeathDiagnosisContractError(
            f"unknown death diagnosis method: {method}")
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
        error.get("message") or "death diagnosis core refused")
    reason = error.get("reason")
    if name == "DeathDiagnosisCoreError" \
            and isinstance(reason, str) and reason:
        raise DeathDiagnosisRefusalError(reason, message)
    raise DeathDiagnosisContractError(f"{name}: {message}")


class DeathDiagnosisClient:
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
                f"death diagnosis sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``memory.sleep`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "death diagnosis op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "death.diagnosis",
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
                    "DeathDiagnosisCoreError":
                return {"ok": False, "error": {
                    "name": "DeathDiagnosisCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "death diagnosis sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DeathDiagnosisClient | None = None


def default_client() -> DeathDiagnosisClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DeathDiagnosisClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DEATH_DIAGNOSIS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DeathDiagnosisClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DeathDiagnosisClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: DeathDiagnosisClient | None = None


def resident_test_client() -> DeathDiagnosisClient:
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
        f'import {{ dispatchDeathDiagnosis }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchDeathDiagnosis(req);"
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
                    "death diagnosis resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "death diagnosis resident test driver closed")
            return json.loads(line)

    _resident_client = DeathDiagnosisClient(transport)
    return _resident_client


def _num_fact(value: Any) -> dict[str, Any]:
    """Numeric fact classified exactly as the deleted
    comparisons saw it: None is absent, bool keeps its
    own kind (False == 0 was a clean exit), int/float
    subclasses keep their kind, everything else is
    "other" with its type name for the deleted
    TypeError messages. The value travels as text so
    NaN/inf/big ints survive IPC exactly."""
    if value is None:
        return {"kind": "none", "text": "",
                "type_name": "NoneType"}
    if isinstance(value, bool):
        return {"kind": "bool", "text": str(value),
                "type_name": "bool"}
    if isinstance(value, int):
        return {"kind": "int", "text": str(value),
                "type_name": "int"}
    if isinstance(value, float):
        if math.isnan(value):
            text = "nan"
        elif math.isinf(value):
            text = "inf" if value > 0 else "-inf"
        else:
            text = repr(float(value))
        return {"kind": "float", "text": text,
                "type_name": "float"}
    return {"kind": "other", "text": "",
            "type_name": type(value).__name__}


def _raise_verdict_error(verdict: Mapping[str, Any]) -> None:
    """Surface a deleted-code error at its deleted
    branch position, with the deleted message."""
    error = verdict.get("error")
    if error == "sigbus_attr_missing":
        raise AttributeError(
            "module 'signal' has no attribute 'SIGBUS'")
    if error == "rss_mul_type":
        if verdict["right_type"] in (
                "str", "list", "tuple", "bytes", "bytearray"):
            raise TypeError(
                "can't multiply sequence by non-int of "
                f"type '{verdict['left_type']}'")
        raise TypeError(
            "unsupported operand type(s) for *: "
            f"'{verdict['left_type']}' and "
            f"'{verdict['right_type']}'")
    if error == "rss_cmp_type":
        raise TypeError(
            "'>=' not supported between instances of "
            f"'{verdict['left_type']}' and "
            f"'{verdict['right_type']}'")


def judge_diagnose(*, death_kind: Any, planned: Any,
                   reason_present: bool,
                   killed_by_present: bool,
                   spawn_error_present: bool,
                   exit_code: Any, signal_number: Any,
                   rss_peak_kb: Any, rss_limit_kb: Any,
                   base_evidence: list[str],
                   extract_error_line: Any) -> dict[str, Any]:
    """Death-diagnosis verdict codes from the TS core.
    Fail closed. Two-phase in deleted order: the core
    decides the branch first and only asks for the log
    error line when the deleted code would have read
    it, so extraction errors keep their position.
    Reason / killer / spawn-error / log text never
    cross IPC; the caller refills them by code."""
    client = default_client()
    params: dict[str, Any] = {
        "death_kind": death_kind if isinstance(death_kind, str)
        else "other",
        "planned": bool(planned),
        "reason_present": bool(reason_present),
        "killed_by_present": bool(killed_by_present),
        "spawn_error_present": bool(spawn_error_present),
        "exit_code": _num_fact(exit_code),
        "signal_number": _num_fact(signal_number),
        "sigkill_value": int(signal.SIGKILL),
        "sigbus_value": (int(signal.SIGBUS)
                         if hasattr(signal, "SIGBUS") else None),
        "sigterm_value": int(signal.SIGTERM),
        "rss_peak_kb": _num_fact(rss_peak_kb),
        "rss_limit_kb": _num_fact(rss_limit_kb),
        "base_evidence": list(base_evidence),
        "error_line_state": "unknown",
    }
    verdict = client.call("diagnose", GLOBAL_SPACE, params)
    if verdict.get("need_error_line"):
        error_line = extract_error_line()
        params["error_line_state"] = (
            "present" if error_line else "absent")
        verdict = client.call("diagnose", GLOBAL_SPACE, params)
        verdict = {**verdict, "error_line": error_line}
    if verdict.get("state") == "error":
        # TS error descriptor keys are camelCase in the
        # core; normalise for the raiser above.
        _raise_verdict_error({
            "error": verdict.get("error"),
            "left_type": verdict.get("leftType"),
            "right_type": verdict.get("rightType"),
        })
    return verdict


def judge_derive_kind(*, planned: Any,
                      spawn_error_present: bool,
                      exit_code: Any,
                      signal_number: Any) -> str:
    """Death-kind derivation verdict from the TS core.
    Fail closed; no kind is fabricated."""
    verdict = default_client().call("derive_kind", GLOBAL_SPACE, {
        "planned": bool(planned),
        "spawn_error_present": bool(spawn_error_present),
        "exit_code": _num_fact(exit_code),
        "signal_present": signal_number is not None,
    })
    return str(verdict["kind"])
