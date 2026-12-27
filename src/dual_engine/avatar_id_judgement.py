"""Python calling contract for the dual-engine
avatar-id judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Avatar-id judgement
  (src/avatar_state_adapters.py: validate_avatar_id
  returns "" for None, raises ValueError for a
  non-str, strips, returns the cleaned value for
  "" / "custom" / jarvis-family-01..14, rejects
  jarvis-family-00 as the Jarvis master itself and
  everything else with the cleaned value in the
  message; is_valid_avatar_id swallows only
  ValueError and propagates every other probe
  exception) lives ONLY in the TypeScript core
  ``sidecar/src/avatar-id-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/avatar_state_adapters.py`` was deleted
  when this contract landed; that call site is now a
  thin adapter probing in the old order
  (is-None, isinstance str, strip, equality with
  "" / "custom" / "jarvis-family-00", the
  jarvis-family two-digit regex match, then
  whitelist membership, each only on the branch
  the old short-circuit reached) and extracting
  typed facts (outcome enums, equality/truthiness
  booleans and probe error stages only). The
  avatar_id value, the cleaned value and exception
  text never cross IPC and are refilled locally.
  This is a different contract from
  registry.fields (workbench store avatar_id with
  the allow_chief gate and str() coercion); the
  two are not merged.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no avatar-id verdict is fabricated.

Space: avatar-id judgement carries no Space
(the module does not touch account/Space), so it
travels under the global_legacy envelope. The
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``avatar_id_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``avatar_id.validate``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit
test transport only.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.mascot_value import (
    avatar_error_parts,
    judged_avatar_method,
    judged_avatar_params,
    judged_avatar_space,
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

METHODS = frozenset({"avatar_id_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "avatar-id-judgement.ts"
)


class AvatarIdContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class AvatarIdRefusalError(AvatarIdContractError):
    """The TS avatar-id core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_avatar_params(params) or {}
        super().__init__(message or reason)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    avatar-check 2026-12-27: unhashable method crashed,
    unknown method echoed, bare params crashed, secret
    params rode, 100k space accepted. All judged fail-closed.
    """
    judged_method = judged_avatar_method(method, METHODS)
    if judged_method is None:
        raise AvatarIdContractError("unknown avatar-id method")
    judged_space = judged_avatar_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_avatar_params(params)
    if judged_params is None:
        raise AvatarIdContractError("avatar-id params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise AvatarIdContractError("avatar-id core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = avatar_error_parts(response.get("error"), "avatar-id")
    if parts["name"] == "AvatarIdCoreError" and parts["reason"]:
        raise AvatarIdRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise AvatarIdContractError(f"{parts['name']}: {parts['message']}")


class AvatarIdClient:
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
                "avatar-id sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``avatar_id.validate`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # avatar-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "avatar-id op has no IPC envelope without a Space")
        space_id = judged_avatar_space(request.get("space_id"))
        method = judged_avatar_method(request.get("method"), METHODS)
        params = judged_avatar_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "avatar-id op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "avatar_id.validate",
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
                    "AvatarIdCoreError":
                return {"ok": False, "error": {
                    "name": "AvatarIdCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "avatar-id sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "avatar-id sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: AvatarIdClient | None = None


def default_client() -> AvatarIdClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = AvatarIdClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_AVATAR_ID_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> AvatarIdClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return AvatarIdClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: AvatarIdClient | None = None


def resident_test_client() -> AvatarIdClient:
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
        f'import {{ dispatchAvatarId }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchAvatarId(req);"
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
                    "avatar-id resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "avatar-id resident test driver closed")
            return json.loads(line)

    _resident_client = AvatarIdClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally. Avatar-id
    judgement carries no Space (the module does
    not touch account/Space), so it travels
    under the global_legacy bucket."""
    return default_client().call(method, GLOBAL_SPACE, params)
