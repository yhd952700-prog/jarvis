"""Python calling contract for the dual-engine computer cores.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Decisions (recovery transitions, lease expiry/fence rules, legal state
  graph, cross-Space refusal) live ONLY in the TypeScript core
  ``sidecar/src/computer-recovery.ts``, ported from Rakazo
  (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3).
- Python owns persistence and state: it passes snapshots in and stores the
  returned decision. This module deliberately does NOT reimplement the
  transition table or lease rules — a second Python copy would be exactly
  the patch-overlap / dual-truth the ruling forbids.
- If no transport is available the caller must fail closed; there is no
  Python fallback decision path here.

Transport: the default client is backed by the single persistent
sidecar supervisor (src.dual_engine.supervisor, HMAC loopback IPC).
``node_oneshot_transport`` remains an explicit test transport only —
it spawns Node 24 on the erasable-syntax TS file directly (no build
step, no mock) and speaks the same JSON envelope: request
``{method, space_id, params}``, response ``{ok: true, result}`` or
``{ok: false, error: {name, message}}``.
Dates cross the wire as epoch milliseconds; ``None`` is JSON null.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

LEASE_METHODS = frozenset(
    {
        "lease_acquire",
        "lease_action",
        "lease_renew_decision",
        "lease_release_decision",
        "lease_transition",
        "lease_wake",
        "lease_replace",
        "lease_idle_sweep",
        "lease_live",
        "lease_desktop_gate",
        "lease_damage_recovery",
        "lease_abandoned_claim",
    }
)

#: Pure/system lease ops with no Space of their own (TS enforces the same).
SPACELESS_METHODS = frozenset(
    {"lease_idle_sweep", "lease_damage_recovery", "lease_abandoned_claim"}
)

METHODS = frozenset(
    {
        "damage_recovery",
        "provision_rollback",
        "failed_provision",
        "needs_workspace_restore",
        "failed_replacement_state",
        "assert_transition",
        "lease_check",
        "lease_renew",
        "lease_release",
        "lifecycle_claim",
    }
) | LEASE_METHODS

IDLE_METHODS = frozenset(
    {
        "idle_config",
        "sleep_decision",
        "schedule_sleep",
        "wake_decision",
        "stopped_fields",
        "control_after_pause",
        "parked_control_where",
        "sleep_defer_reason",
    }
)

Transport = Callable[[dict[str, Any]], dict[str, Any]]


class ComputerContractError(Exception):
    """Base for contract/transport failures. Fail closed on any of these."""


class MissingSpaceError(ComputerContractError):
    """space_id absent or blank — refused before anything is sent."""


class CrossSpaceError(ComputerContractError):
    """Computer/lease belongs to another Space; transfer refused by TS core."""


class IllegalTransitionError(ComputerContractError):
    """State transition outside the legal graph; refused by TS core."""


class SidecarUnavailableError(ComputerContractError):
    """Transport failed; caller must not decide locally instead."""


_ERROR_BY_NAME: dict[str, type[ComputerContractError]] = {
    "MissingSpaceError": MissingSpaceError,
    "CrossSpaceError": CrossSpaceError,
    "IllegalTransitionError": IllegalTransitionError,
}


def require_space_id(space_id: object) -> str:
    if not isinstance(space_id, str) or not space_id.strip():
        raise MissingSpaceError("space_id is required")
    return space_id


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
    methods: frozenset[str] = METHODS,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in methods:
        raise ComputerContractError(f"unknown computer method: {method}")
    if method in SPACELESS_METHODS:
        return {"method": method, "space_id": "", "params": dict(params or {})}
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
    message = str(error.get("message") or "computer recovery core refused")
    raise _ERROR_BY_NAME.get(name, ComputerContractError)(message)


def node_oneshot_transport(
    module_path: str | Path, node: str = "node", timeout_s: float = 10.0
) -> Transport:
    """Real one-shot transport: one Node process per call, JSON in/out.

    Suitable for tests and pre-host integration. The persistent sidecar
    host replaces this with pooled IPC; the envelope does not change.
    """
    path = str(module_path)

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        try:
            proc = subprocess.run(
                [node, path],
                input=json.dumps(request),
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise SidecarUnavailableError(f"computer sidecar unavailable: {exc}") from exc
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise SidecarUnavailableError(
                f"computer sidecar returned non-JSON (exit {proc.returncode}): "
                f"{proc.stdout[:200]!r} {proc.stderr[:200]!r}"
            ) from exc

    return transport


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope.

    Routing (one IPC contract, sidecar/src/protocol.ts): lease_* ops go
    to ``computer.lease``, recovery ops to ``computer.recovery``, the
    spaceless idle sweep to the ``system.idle_sweep`` system op, and
    the spaceless pure lease helpers to ``system.lease_pure``. Denied
    lease verdicts return as results; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        method = str(request["method"])
        payload = dict(request.get("params") or {})
        space_id = str(request.get("space_id") or "")
        if method == "lease_idle_sweep":
            outcome = sidecar.call(
                "system.idle_sweep", {"payload": payload})
        elif method in ("lease_damage_recovery", "lease_abandoned_claim"):
            outcome = sidecar.call(
                "system.lease_pure", {"op": method, "payload": payload})
        else:
            if not space_id:
                raise MissingSpaceError("space_id is required")
            ipc = "computer.lease" if method in LEASE_METHODS \
                else "computer.recovery"
            outcome = sidecar.call(
                ipc,
                {"space_id": space_id, "op": method, "payload": payload},
                space_id=space_id,
            )
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def default_ts_core_path() -> Path:
    """Locate sidecar/src/computer-recovery.ts (env override for packaging).

    Only the explicit one-shot test transport uses this; the default
    client is supervisor-backed (see default_client)."""
    override = (os.environ.get("JARVIS_DUAL_ENGINE_TS_CORE") or "").strip()
    if override:
        return Path(override)
    return (
        Path(__file__).resolve().parents[2]
        / "sidecar"
        / "src"
        / "computer-recovery.ts"
    )


_default_supervisor: Any = None
_default_client: "ComputerRecoveryClient | None" = None


def default_supervisor() -> Any:
    """Process-wide single sidecar supervisor (lazy: not started until
    first call, so importing/constructing registries spawns nothing)."""
    global _default_supervisor
    if _default_supervisor is None:
        from src.dual_engine.supervisor import SidecarSupervisor

        _default_supervisor = SidecarSupervisor()
    return _default_supervisor


_default_started = False


def ensure_default_supervisor() -> Any:
    """Running default supervisor, lazy first start only: after an
    explicit stop (emergency stop) callers fail closed instead of
    silently respawning; reset_default_client() recovers explicitly."""
    global _default_started
    supervisor = default_supervisor()
    from src.dual_engine.supervisor import SupervisorState

    if supervisor.state is not SupervisorState.RUNNING:
        if _default_started:
            raise SidecarUnavailableError(
                "sidecar is stopped (emergency stop latch); "
                "reset_default_client() to recover")
        supervisor.start()  # raises typed SidecarError; caller fails closed
        _default_started = True
    return supervisor


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return sidecar_transport(ensure_default_supervisor())(request)


def default_client() -> "ComputerRecoveryClient":
    """Default decision client: the one supervised sidecar.

    Convergence (backend five-fusion batch 4): the default registry
    auto-wires this supervisor-backed client; there is no second
    supervisor and no one-shot default. Node missing / sidecar down
    raises and guarded operations fail closed."""
    global _default_client
    if _default_client is None:
        _default_client = ComputerRecoveryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def reset_default_client() -> None:
    """Stop the default supervisor and forget the default client."""
    global _default_supervisor, _default_client, _default_started
    _default_started = False
    if _default_supervisor is not None:
        try:
            _default_supervisor.stop()
        finally:
            _default_supervisor = None
    _default_client = None


class ComputerRecoveryClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None) -> None:
        self._transport = transport
        #: The backing SidecarSupervisor when supervisor-backed (default
        #: client / registry auto-wiring); None for explicit transports.
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(f"computer sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def lease_decide(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """One lease verdict from the TS core (allowed/reason dict)."""
        if method not in LEASE_METHODS:
            raise ComputerContractError(f"unknown computer lease method: {method}")
        result = self.call(method, space_id, params)
        if not isinstance(result, dict) or "allowed" not in result:
            raise SidecarUnavailableError(
                f"computer lease core returned malformed verdict: {result!r}"
            )
        return result

    def damage_recovery(
        self, space_id: str, computer: Mapping[str, Any], ref: Mapping[str, Any]
    ) -> str:
        result = self.call(
            "damage_recovery", space_id, {"computer": dict(computer), "ref": dict(ref)}
        )
        return str(result["decision"])

    def failed_provision(
        self, space_id: str, existing: Mapping[str, Any], provision_input: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self.call(
            "failed_provision",
            space_id,
            {"existing": dict(existing), "input": dict(provision_input)},
        )

    def assert_transition(
        self,
        space_id: str,
        from_state: str,
        to_state: str,
        computer_space_id: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"from": from_state, "to": to_state}
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        return self.call("assert_transition", space_id, params)

    def lease_check(
        self,
        space_id: str,
        leases: list[Mapping[str, Any]],
        computer_id: str,
        bot_id: str,
        now_ms: int,
        own: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.call(
            "lease_check",
            space_id,
            {
                "leases": [dict(lease) for lease in leases],
                "computerId": computer_id,
                "botId": bot_id,
                "nowMs": now_ms,
                "own": dict(own) if own is not None else None,
            },
        )

    def lease_renew(
        self,
        space_id: str,
        lease: Mapping[str, Any],
        now_ms: int,
        hold_for_takeover: bool = False,
    ) -> int | None:
        result = self.call(
            "lease_renew",
            space_id,
            {"lease": dict(lease), "nowMs": now_ms, "holdForTakeover": hold_for_takeover},
        )
        expiry = result["expiresAtMs"]
        return int(expiry) if expiry is not None else None

    def lease_release(
        self, space_id: str, lease: Mapping[str, Any], now_ms: int
    ) -> dict[str, Any]:
        result = self.call(
            "lease_release", space_id, {"lease": dict(lease), "nowMs": now_ms}
        )
        return result["lease"]

    def lifecycle_claim(
        self,
        space_id: str,
        state: str,
        updated_at_ms: int | None,
        now_ms: int,
        computer_space_id: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "state": state,
            "updatedAtMs": updated_at_ms,
            "nowMs": now_ms,
        }
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        return self.call("lifecycle_claim", space_id, params)


class ComputerIdleClient:
    """Facade over sidecar/src/computer-idle.ts (Rakazo idle/wake core).

    Same envelope and fail-closed rule as ComputerRecoveryClient: if the
    transport is unavailable the caller must not decide locally instead.
    """

    def __init__(self, transport: Transport, *, supervisor: Any = None) -> None:
        self._transport = transport
        #: The backing SidecarSupervisor when supervisor-backed (default
        #: client / registry auto-wiring); None for explicit transports.
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params, methods=IDLE_METHODS)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(f"computer sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def idle_config(
        self, space_id: str, env: Mapping[str, str] | None = None, now_ms: int | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"env": dict(env) if env is not None else None}
        if now_ms is not None:
            params["nowMs"] = now_ms
        return self.call("idle_config", space_id, params)

    def sleep_decision(
        self,
        space_id: str,
        computer: Mapping[str, Any],
        env: Mapping[str, str] | None = None,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "computer": dict(computer),
            "env": dict(env) if env is not None else None,
        }
        if now_ms is not None:
            params["nowMs"] = now_ms
        return self.call("sleep_decision", space_id, params)

    def wake_decision(
        self,
        space_id: str,
        state: str,
        computer_space_id: str | None = None,
        start_size: str | None = None,
        trial: bool = False,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"state": state, "trial": trial}
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        if start_size is not None:
            params["startSize"] = start_size
        return self.call("wake_decision", space_id, params)
