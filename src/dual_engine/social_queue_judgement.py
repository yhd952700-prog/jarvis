"""Python calling contract for the dual-engine
social queue judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The social queue verdicts (formerly in
  ``src/ai/social_queue.py``: the Space-required
  gate, platform allowlist and body non-empty
  gates, scheduled-time ISO/tz gates and the
  5000-char truncation length, ledger corruption
  classification, list/due row inclusion,
  request-publish status gate and cancel
  transition gate, all in the old check order)
  live ONLY in the TypeScript core
  ``sidecar/src/social-queue-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: stripped-text lengths, platform and
  status codes, parse/tz booleans, row match
  booleans, due delta microseconds and ledger
  shape codes. Space, platform, body, draft id,
  status and scheduled-time text never cross IPC
  and are refilled locally; file IO, uuid and
  clock stay Python executor work. Publishing
  itself is not judged here: request-publish only
  produces the approval payload, as before.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: drafts are bound to a Space, so calls
travel under that Space envelope
(``global_legacy`` only for the empty-Space
refusal and the unbound ledger-shape phase). The
TS core refuses a payload ``space_id`` /
``social_queue_space_id`` that disagrees with the
envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``social.queue``; the default client is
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

#: Envelope bucket for unbound/empty-Space calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"social_queue"})


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: judged bounded token, else global bucket.

    social-check-c: container space stringified its repr
    (secret fields included) into IPC and unbounded text
    rode through; garbage reads the global bucket.
    """
    from src.common.social_value import soc_contract_space

    return soc_contract_space(space_id) or GLOBAL_SPACE


CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "social-queue-judgement.ts"
)


class SocialQueueContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class SocialQueueRefusalError(SocialQueueContractError):
    """The TS social queue core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    social-check-c: unhashable method crashed, bare-string
    params crashed, secret-named params rode into IPC.
    Garbage fails closed without echoing the input.
    """
    from src.common.social_value import (
        soc_contract_method, soc_contract_params)

    judged_method = soc_contract_method(method, METHODS)
    if judged_method is None:
        raise SocialQueueContractError(
            "unknown social queue method")
    judged_params = soc_contract_params(params)
    if judged_params is None:
        raise SocialQueueContractError(
            "invalid social queue params")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    # social-check-c: non-mapping response/error crashed and
    # container name/message rode repr into the raised error.
    from src.common.social_value import soc_contract_error_parts

    if isinstance(response, Mapping) \
            and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") \
        if isinstance(response, Mapping) else None
    parts = soc_contract_error_parts(error)
    if parts["name"] == "SocialQueueCoreError" and parts["reason"]:
        raise SocialQueueRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise SocialQueueContractError(
        f"{parts['name']}: {parts['message']}")


class SocialQueueClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None):
        self._transport = transport
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        request = build_request(method, space_id, params)
        if not callable(self._transport):
            raise SidecarUnavailableError(
                "social queue sidecar unavailable: "
                "transport not callable")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # fail closed; raw text may
            # carry secrets, keep only the type name.
            raise SidecarUnavailableError(
                "social queue sidecar unavailable: "
                f"{type(exc).__name__}") from None
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``social.queue`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.social_value import (
            soc_contract_params, soc_contract_space)

        space_id = soc_contract_space(request.get("space_id")) or ""
        if not space_id:
            raise SidecarUnavailableError(
                "social queue op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "social.queue",
                {
                    "space_id": space_id,
                    "op": request["method"],
                    "payload": soc_contract_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "SocialQueueCoreError":
                return {"ok": False, "error": {
                    "name": "SocialQueueCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "social queue sidecar unavailable: "
                f"{type(exc).__name__}") from None
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "social queue sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: SocialQueueClient | None = None


def default_client() -> SocialQueueClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = SocialQueueClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_SOCIAL_QUEUE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> SocialQueueClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return SocialQueueClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: SocialQueueClient | None = None


def resident_test_client() -> SocialQueueClient:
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
        f'import {{ dispatchSocialQueue }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchSocialQueue(req);"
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
                    "social queue resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "social queue resident test driver closed")
            return json.loads(line)

    _resident_client = SocialQueueClient(transport)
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
        method, space_id, dict(params or {}))
