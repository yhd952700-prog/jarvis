"""Python calling contract for dual-engine money/time core (316A). Judgement in sidecar/src/money-time-judgement.ts IPC money.time; Python adapter probes only, timestamp/zone text and FX source never cross IPC, fail closed. Envelope is the global_legacy bucket itself."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.exchange_value import (
    exchange_error_parts,
    judged_exchange_method,
    judged_exchange_params,
    judged_exchange_space,
)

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

METHODS = frozenset({"validate_money", "parse_utc", "format_zone", "convert"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "money-time-judgement.ts"
)


class MoneyTimeContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MoneyTimeRefusalError(MoneyTimeContractError):
    """The TS money time core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_exchange_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    exchange-check: a container space must never repr-ride
    into the IPC envelope and a huge/secret space never
    rides; garbage reads the global bucket.
    """
    return judged_exchange_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    exchange-check: unhashable method crashed, unknown
    method echoed, bare-string params crashed, secret
    extra params rode, huge/secret space rode. All judged
    fail-closed, nothing echoes; missing/garbage Space
    still MissingSpaceError.
    """
    judged_method = judged_exchange_method(method, METHODS)
    if judged_method is None:
        raise MoneyTimeContractError(
            "unknown money time method")
    judged_space = judged_exchange_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_exchange_params(params)
    if judged_params is None:
        raise MoneyTimeContractError(
            "money time params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # exchange-check: non-mapping response/error crashed,
    # an evil dict get() faked ok/result, and secret error
    # text rode the raised error; stored-value reads and
    # judged parts, true TS refusal stays typed.
    if type(response) is not dict:
        raise MoneyTimeContractError(
            "money time core refused: malformed response")
    if dict.get(response, "ok") is True:
        result = dict.get(response, "result")
        if type(result) is not dict:
            raise MoneyTimeContractError(
                "money time core refused: malformed response")
        return result
    parts = exchange_error_parts(dict.get(response, "error"))
    if parts["name"] == "MoneyTimeCoreError" and parts["reason"]:
        raise MoneyTimeRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MoneyTimeContractError(
        f"{parts['name']}: {parts['message']}")


class MoneyTimeClient:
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
                "money time sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``money.time`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # exchange-check: garbage envelope fields rode IPC
        # (secret included), a non-mapping outcome crashed,
        # and sidecar exceptions echoed raw. Garbage raises
        # before the call (zero sidecar touch); exceptions
        # keep only the type name, except a typed TS refusal
        # mapped to envelope (judged on unwrap).
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "money time op has no IPC envelope "
                "without a Space"
            )
        space_id = judged_exchange_space(
            dict.get(request, "space_id"))
        method = judged_exchange_method(
            dict.get(request, "method"), METHODS)
        params = judged_exchange_params(
            dict.get(request, "params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "money time op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "money.time",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = getattr(exc, "message", None)
            if type(message) is not str:
                message = str(exc)
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "MoneyTimeCoreError":
                return {"ok": False, "error": {
                    "name": "MoneyTimeCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "money time sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) is not dict \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "money time sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MoneyTimeClient | None = None


def default_client() -> MoneyTimeClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MoneyTimeClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MONEY_TIME_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MoneyTimeClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MoneyTimeClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MoneyTimeClient | None = None


def resident_test_client() -> MoneyTimeClient:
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
        f'import {{ dispatchMoneyTime }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMoneyTime(req);"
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
                    "money time resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "money time resident test driver closed")
            return json.loads(line)

    _resident_client = MoneyTimeClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    caller's Space envelope (``global_legacy`` only
    for an invalid Space claim the core must
    refuse). Fail closed; no verdict is fabricated
    locally."""
    return default_client().call(method, space_id, params)
