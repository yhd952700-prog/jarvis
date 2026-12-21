"""Python calling contract for the dual-engine working memory core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Working-memory judgement (priority weights / initial
  activation / decay-rate tables; add capacity eviction
  order; decay amount with the critical reprieve floor;
  active threshold filter + weight*activation sort +
  limit slice; focus/defocus/refresh/chunk activation
  boosts with caps; promote only to a strictly higher
  weight; maintenance rehearsal refreshing critical/high
  only; stats distributions / average / utilization
  rounding) lives ONLY in the TypeScript core
  ``sidecar/src/working-memory.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/ai/memory/working_memory.py`` was deleted when
  this contract landed; that module is now the adapter
  over this client (items -- content, ids, tags, type
  names, source -- stay Python single truth; only typed
  facts -- priority enum facts, activation / decay-rate /
  capacity / threshold / duration numeric facts, group
  indices and match booleans -- cross IPC, never content,
  an item id, a tag, a type name or a source; verdicts
  return indices / encoded activations mapped back
  locally, including partial mutations before a refusal).
- If no transport is available the caller must fail
  closed: judged operations raise and add, evict and
  fabricate nothing; no Python fallback decision path
  runs when the core is down.

Space: this module has no Space binding, so calls travel
under the ``global_legacy`` bucket. The signed envelope
and params space must match, and the TS core refuses a
payload ``space_id`` / ``working_memory_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``working.memory``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only.
"""
from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    require_space_id,
)


def numeric_fact(value: Any) -> dict[str, Any]:
    """Encode a Python value as a typed numeric fact.

    Structural encoding only (no judgement): bool, finite
    int/float with the int/float distinction the limit
    slice depended on, nan/inf specials (a huge int that
    overflows float encodes as the matching infinity,
    integer flag kept), and ``other`` for any non-numeric
    value whose content never crosses IPC (the deleted
    Python arithmetic/comparison raised TypeError).
    """
    if isinstance(value, bool):
        return {"bool": value}
    if isinstance(value, (int, float)):
        integer = isinstance(value, int)
        try:
            number = float(value)
        except OverflowError:
            return {
                "special": "inf" if value > 0 else "-inf",
                "integer": integer,
            }
        if math.isnan(number):
            return {"special": "nan", "integer": integer}
        if math.isinf(number):
            return {
                "special": "inf" if number > 0 else "-inf",
                "integer": integer,
            }
        return {"value": number, "integer": integer}
    return {"other": True}


def priority_fact(value: Any, priority_type: Any = None) -> dict[str, Any]:
    """Encode a priority value as a typed enum fact.

    Structural encoding only (no judgement): a
    MemoryPriority member or a plain string crosses as
    the enum value text (the str-Enum member matched the
    plain string in the deleted Python dict lookups and
    equality checks; a different Enum with the same value
    did not, hence ``is_priority``); a list/dict/set
    crosses as ``unhashable`` (dict lookup raised
    TypeError); anything else is ``other`` and never
    equals a known member. ``is_enum`` records whether
    ``.value`` exists (stats raised AttributeError for a
    plain string). Content of non-string values never
    crosses IPC.
    """
    is_enum = isinstance(value, Enum)
    is_priority = priority_type is not None and isinstance(
        value, priority_type)
    raw = value.value if is_enum else value
    if isinstance(raw, str):
        return {
            "kind": "text", "text": raw,
            "is_enum": is_enum, "is_priority": is_priority,
        }
    if isinstance(value, (list, dict, set, bytearray)):
        return {
            "kind": "unhashable",
            "is_enum": is_enum, "is_priority": is_priority,
        }
    return {
        "kind": "other",
        "is_enum": is_enum, "is_priority": is_priority,
    }


def limit_fact(value: Any) -> dict[str, Any]:
    """Encode an active-items limit as a typed fact.

    Structural encoding only: ``None`` crosses as
    ``none`` (no slice); numbers/bools cross as numeric
    facts (0/False meant all items, a float/nan slice
    raised TypeError, a huge int sliced everything or
    nothing by sign); anything else crosses as ``other``
    with its truthiness (a truthy non-number slice raised
    TypeError, a falsy one meant all items). Content
    never crosses IPC.
    """
    if value is None:
        return {"kind": "none"}
    if isinstance(value, (bool, int, float)):
        return numeric_fact(value)
    return {"kind": "other", "truthy": bool(value)}


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({
    "add", "decay", "active", "filter", "boost", "promote",
    "chunk", "maintenance", "stats", "is_full",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "working-memory.ts"
)


class WorkingMemoryContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class WorkingMemoryRefusalError(WorkingMemoryContractError):
    """The TS working memory core refused; ``reason`` is readable."""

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
        raise WorkingMemoryContractError(
            f"unknown working memory method: {method}")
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
    message = str(error.get("message") or "working memory core refused")
    reason = error.get("reason")
    if name == "WorkingMemoryCoreError" and isinstance(reason, str) and reason:
        raise WorkingMemoryRefusalError(reason, message)
    raise WorkingMemoryContractError(f"{name}: {message}")


class WorkingMemoryClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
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
            raise SidecarUnavailableError(
                f"working memory sidecar unavailable: {exc}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``working.memory`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "working memory op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "working.memory",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": dict(request.get("params") or {}),
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "WorkingMemoryCoreError":
                return {"ok": False, "error": {
                    "name": "WorkingMemoryCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                f"working memory sidecar unavailable: {message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: WorkingMemoryClient | None = None


def default_client() -> WorkingMemoryClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = WorkingMemoryClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_WORKING_MEMORY_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> WorkingMemoryClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return WorkingMemoryClient(node_oneshot_transport(default_ts_core_path()))
