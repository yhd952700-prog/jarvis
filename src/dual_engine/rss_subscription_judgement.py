"""Python calling contract for the dual-engine
RSS subscription judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The RSS subscription verdicts (formerly in
  ``src/ai/rss_monitor.py``: the Space-required
  gate, add name/interval/enabled gates with the
  80-character name truncation, the per-Space
  200-subscription cap, id collision, list
  per-Space selection, find first-match, update
  field gates with validator clearing on URL
  change, and delete cascade selection) live
  ONLY in the TypeScript core
  ``sidecar/src/rss-subscription-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: equality/truthiness booleans, text
  lengths and the clamped interval value. Space,
  name, URL and id text never cross IPC and are
  refilled locally; the SSRF literal-address
  check, feed parsing, ledger IO, locks, clocks,
  uuid and audit stay Python executor work.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: subscriptions are bound to a Space, so
calls travel under that Space envelope
(``global_legacy`` only for the empty-Space
refusal and unbound probes). The TS core refuses
a payload ``space_id`` /
``rss_subscription_space_id`` that disagrees
with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``rss.subscription``; the default client is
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

from src.common.failure_value import failure_space_or_none
from src.common.rss_value import (
    rss_envelope_space,
    rss_error_parts,
    rss_method_or_none,
    rss_params_or_none,
)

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

METHODS = frozenset({"rss_subscription"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "rss-subscription-judgement.ts"
)


class RssSubscriptionContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class RssSubscriptionRefusalError(RssSubscriptionContractError):
    """The TS rss subscription core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        parts = rss_error_parts(
            {"reason": reason, "message": message,
             "params": params}, status=False)
        self.reason = parts["reason"] or "unknown_method"
        self.params = parts["params"]
        super().__init__(parts["message"])


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    return rss_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    judged_method = rss_method_or_none(method, METHODS)
    if judged_method is None:
        raise RssSubscriptionContractError(
            "unknown rss subscription method")
    judged_params = rss_params_or_none(params)
    if judged_params is None:
        raise RssSubscriptionContractError(
            "rss subscription params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(failure_space_or_none(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise RssSubscriptionContractError(
            "rss subscription core returned a malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = rss_error_parts(response.get("error"), status=False)
    if parts["name"] == "RssSubscriptionCoreError" and parts["reason"]:
        raise RssSubscriptionRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise RssSubscriptionContractError(
        f"{parts['name']}: {parts['message']}")


class RssSubscriptionClient:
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
                "rss subscription sidecar unavailable: no transport")
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(
                "rss subscription sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``rss.subscription`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "rss subscription op has no IPC envelope "
                "without a Space"
            )
        space_id = failure_space_or_none(request.get("space_id"))
        if not space_id:
            raise SidecarUnavailableError(
                "rss subscription op has no IPC envelope "
                "without a Space"
            )
        judged_method = rss_method_or_none(
            request.get("method"), METHODS)
        judged_params = rss_params_or_none(request.get("params"))
        if judged_method is None or judged_params is None:
            raise SidecarUnavailableError(
                "rss subscription op is malformed")
        try:
            outcome = sidecar.call(
                "rss.subscription",
                {
                    "space_id": space_id,
                    "op": judged_method,
                    "payload": judged_params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw_message = getattr(exc, "message", exc)
            message = raw_message if isinstance(raw_message, str) \
                else type(exc).__name__
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "RssSubscriptionCoreError":
                return {"ok": False, "error": {
                    "name": "RssSubscriptionCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "rss subscription sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "rss subscription sidecar returned a malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: RssSubscriptionClient | None = None


def default_client() -> RssSubscriptionClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = RssSubscriptionClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_RSS_SUBSCRIPTION_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> RssSubscriptionClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return RssSubscriptionClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: RssSubscriptionClient | None = None


def resident_test_client() -> RssSubscriptionClient:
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
        f'import {{ dispatchRssSubscription }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchRssSubscription(req);"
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
                    "rss subscription resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "rss subscription resident test driver closed")
            return json.loads(line)

    _resident_client = RssSubscriptionClient(transport)
    return _resident_client


def judge(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core under the
    given envelope Space. Fail closed; no verdict
    is fabricated locally."""
    return default_client().call(method, space_id, params)
