"""budget value judgement calling contract (budget-check-d).

Judgement lives ONLY in the TS core ``sidecar/src/budget-value-judgement.ts``
(IPC ``budget.value``); this module is a shape/adapter layer over
the shared dual-engine contract sole authority
(``contract.py``). The former copied adapter took container
spaces (repr, secret included) into the envelope, crashed
on unhashable methods and bare-string params, echoed
unknown methods and transport errors, rode secret-named
params into IPC and crashed/repr-rode on garbage
responses (budget-check-d probes). Garbage now fails
closed neutrally; no verdict is fabricated locally.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.budget_value import budget_verdict_or_none

from .computer import SidecarUnavailableError, Transport
from .contract import (
    CoreClient,
    CoreContract,
    CoreContractError,
    CoreRefusalError,
    GLOBAL_SPACE,
    build_request as _build_request,
    default_ts_core_path as _default_ts_core_path,
    envelope_space_id,
    make_default_client,
    oneshot_client as _oneshot_client,
    sidecar_core_path,
    sidecar_transport as _sidecar_transport,
    supervisor_transport,
    unwrap_response as _unwrap_response,
)

_PUBLIC_RE_EXPORTS = (GLOBAL_SPACE, envelope_space_id,
                      SidecarUnavailableError)

METHODS = frozenset({"limit_int", "cost_limit", "warn_ratio",
                     "release", "stored_extra"})

CORE_PATH = sidecar_core_path("budget-value-judgement.ts")


class BudgetValueContractError(CoreContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BudgetValueRefusalError(BudgetValueContractError, CoreRefusalError):
    """The TS core refused; ``reason`` is machine-readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.params = {}
        super().__init__(reason, message)


_SPEC = CoreContract(
    label="budget value",
    ipc_method="budget.value",
    ts_error_name="BudgetValueCoreError",
    methods=METHODS,
    contract_error=BudgetValueContractError,
    refusal_error=BudgetValueRefusalError,
    core_path=CORE_PATH,
    env_var="JARVIS_DUAL_ENGINE_BUDGET_VALUE_TS_CORE",
)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    return _build_request(_SPEC, method, space_id, params)


def unwrap_response(response: Mapping[str, Any]) -> Any:
    return _unwrap_response(_SPEC, response)


class BudgetValueClient(CoreClient):
    """Typed-ish facade over the contract; every call is one dispatch."""

    SPEC = _SPEC


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope."""
    return _sidecar_transport(_SPEC, sidecar)


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return supervisor_transport(_SPEC, request)


_default_client: BudgetValueClient | None = None


def default_client() -> BudgetValueClient:
    """Default client on the one supervised sidecar; fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = make_default_client(
            _SPEC, BudgetValueClient, _supervisor_transport)
    return _default_client


def default_ts_core_path() -> Path:
    return _default_ts_core_path(_SPEC)


def oneshot_client() -> BudgetValueClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return _oneshot_client(_SPEC, BudgetValueClient)


_resident_client: BudgetValueClient | None = None


def resident_test_client() -> BudgetValueClient:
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
        f'import {{ dispatchBudgetValue }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchBudgetValue(req);"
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
    # ci732626 fork safety: same resident-pipe inheritance
    # hazard as warning_value_judgement -- a forked child
    # must respawn its own driver, never share the parent's
    # JSON-lines pipe (interleaved verdicts fail closed).
    state: dict[str, Any] = {"pid": None, "proc": None,
                             "lock": threading.Lock()}

    def _driver() -> Any:
        if state["pid"] != os.getpid():
            proc = subprocess.Popen(
                [node, "--input-type=module", "-e", driver],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace")
            owner = os.getpid()
            atexit.register(
                lambda: proc.terminate()
                if os.getpid() == owner else None)
            state.update(pid=owner, proc=proc,
                         lock=threading.Lock())
        return state["proc"]

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        proc = _driver()
        with state["lock"]:
            if proc.poll() is not None or proc.stdin is None \
                    or proc.stdout is None:
                raise SidecarUnavailableError(
                    "budget value resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "budget value resident test driver closed")
            return json.loads(line)

    _resident_client = BudgetValueClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    verdict = budget_verdict_or_none(
        default_client().call(method, space_id, params))
    if verdict is None:
        raise BudgetValueContractError(
            "budget value core malformed verdict")
    return verdict
