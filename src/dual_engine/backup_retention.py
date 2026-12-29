"""Python calling contract for the dual-engine backup retention core.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Backup retention judgement (only completed/verified
  backups are judged, sorted oldest first by timestamp
  with CPython timsort semantics; count-based retention
  removes the oldest excess past the cap, time-based
  removes backups strictly older than now minus
  max_age_days, both unions the two, an unknown policy
  type removes nothing; always_keep_full spares the
  newest full archive) lives ONLY in the TypeScript core
  ``sidecar/src/backup-retention.ts``, validator judgement
  form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths). This module
  deliberately does NOT reimplement any of those rules --
  the former Python judgement in
  ``src/backup/backup_manager.py``
  ``_apply_retention_policy`` was deleted when this
  contract landed; that module is now the adapter over
  this client (backup registry, metadata, files and
  deletion stay Python single truth; only typed facts --
  status/backup-type/policy enum strings,
  timestamp/cap/age/now numeric facts, the
  always-keep-full boolean -- cross IPC, never a backup
  id, file path, checksum, description or parent id;
  the verdict returns original entry indices and Python
  maps them back to ids locally).
- If no transport is available the caller must fail
  closed: pruning raises and deletes nothing; no Python
  fallback decision path runs when the core is down.

Space: backup-retention judgement is process-global
judgement over already-read facts with no Space of its
own, so calls travel under the ``global_legacy``
envelope bucket. The signed envelope and params space
must match, and the TS core refuses a payload
``space_id`` / ``backup_retention_space_id`` that
disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``backup.retention``; the default client is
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
    int/float with the int/float distinction the count
    slice depended on, nan/inf specials (a huge int that
    overflows float encodes as the matching infinity,
    integer flag kept), and ``other`` for any non-numeric
    value whose content never crosses IPC.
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
        # Key is "number", not "value": judged_retention_params
        # delegates to the report params authority, which drops
        # a bare "value" key as a plaintext field and broke every
        # retention call (ci48 startup-migration backup failure).
        return {"number": number, "integer": integer}
    return {"other": True}


def enum_fact(value: Any) -> dict[str, Any]:
    """Encode a Python enum-ish value as a typed enum fact.

    Structural encoding only (no judgement): a string, or
    an Enum whose value is a string, crosses as the enum
    value text (a plain string matched the str-Enum
    member in the deleted Python judgement); anything
    else is ``other`` and never equals a known member.
    Content of non-string values never crosses IPC.
    """
    if isinstance(value, Enum):
        value = value.value
    if isinstance(value, str):
        return {"kind": "text", "text": value}
    return {"kind": "other"}


def timestamp_facts(values: list[Any]) -> list[dict[str, Any]]:
    """Encode a batch of timestamps as typed timestamp facts.

    Structural encoding only (no judgement): numbers cross
    as numeric facts; strings, lists and tuples cross as
    their kind plus a batch rank (order-preserving within
    the kind, content itself never crosses IPC), because
    the deleted Python sort compared same-kind timestamps
    with each other and raised TypeError on every other
    pairing; ``None`` and anything else cross as their
    kind only and refuse at any comparison. A list/tuple
    batch whose members cannot be ranked against each
    other (``[1]`` vs ``["a"]``) encodes rank -1, which
    refuses when compared -- the same TypeError the old
    sort raised -- while uncompared entries (not
    completed/verified) never refuse.
    """
    facts: list[dict[str, Any]] = [{} for _ in values]
    ranked: dict[str, list[Any]] = {"str": [], "list": [], "tuple": []}
    for index, value in enumerate(values):
        if isinstance(value, (bool, int, float)):
            facts[index] = numeric_fact(value)
        elif isinstance(value, str):
            ranked["str"].append((index, value))
        elif isinstance(value, list):
            ranked["list"].append((index, value))
        elif isinstance(value, tuple):
            ranked["tuple"].append((index, value))
        elif value is None:
            facts[index] = {"kind": "none"}
        else:
            facts[index] = {"kind": "other"}
    for kind, members in ranked.items():
        if not members:
            continue
        try:
            ordered = sorted({v for _i, v in members}) \
                if kind == "str" else None
        except TypeError:
            ordered = None
        if kind != "str":
            unique: list[Any] = []
            for _i, value in members:
                if not any(value == seen for seen in unique):
                    unique.append(value)
            try:
                ordered = sorted(unique)
            except TypeError:
                ordered = None
        for index, value in members:
            rank = -1
            if ordered is not None:
                for r, seen in enumerate(ordered):
                    if seen == value:
                        rank = r
                        break
            facts[index] = {"kind": kind, "rank": rank}
    return facts


#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"apply"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "backup-retention.ts"
)


class BackupRetentionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class BackupRetentionRefusalError(BackupRetentionContractError):
    """The TS backup retention core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str):
        self.reason = reason
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.retention_value import judged_retention_space
    return judged_retention_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.retention_value import (
        judged_retention_method, judged_retention_params)
    judged_method = judged_retention_method(method, METHODS)
    if judged_method is None:
        raise BackupRetentionContractError("unknown backup retention method")
    judged_params = judged_retention_params(params)
    if judged_params is None:
        raise BackupRetentionContractError("backup retention params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.retention_value import retention_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = retention_error_parts(error, "backup retention core refused")
    if parts["name"] == "BackupRetentionCoreError" and parts["reason"]:
        raise BackupRetentionRefusalError(
            parts["reason"], parts["message"])
    raise BackupRetentionContractError(f"{parts['name']}: {parts['message']}")


class BackupRetentionClient:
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
                "backup retention sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``backup.retention`` with op = judgement method.
    A TS refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a local
    decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.retention_value import (
            judged_retention_method, judged_retention_params,
            judged_retention_space, retention_error_parts)
        space_id = judged_retention_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "backup retention op has no IPC envelope without a Space"
            )
        try:
            outcome = sidecar.call(
                "backup.retention",
                {
                    "space_id": space_id,
                    "op": judged_retention_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_retention_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
            if match and match.group(1) == "BackupRetentionCoreError":
                return {"ok": False, "error": retention_error_parts({
                    "name": "BackupRetentionCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)},
                    "backup retention core refused")}
            raise SidecarUnavailableError(
                "backup retention sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "backup retention sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: BackupRetentionClient | None = None


def default_client() -> BackupRetentionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = BackupRetentionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get("JARVIS_DUAL_ENGINE_BACKUP_RETENTION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> BackupRetentionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return BackupRetentionClient(node_oneshot_transport(default_ts_core_path()))
