"""Python calling contract for the dual-engine
market intel judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The market intel digest verdicts (formerly
  ``src/data_ops/market_intel.py``: space/entries/
  topics/limit gates, foreign-Space drop, blank
  title skip, normalized-title dedupe, topic
  matching, summary truncation, limit slice and
  digest markdown line plan) live ONLY in the
  TypeScript core
  ``sidecar/src/market-intel-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement in
  ``src/data_ops/market_intel.py`` was deleted when
  this contract landed; that call site is now a thin
  adapter probing in the old order and extracting
  typed facts only: truthiness/equality/substring
  booleans, counts, limit decimal text, and opaque
  identity indices for normalized titles. Entry
  titles, urls, sources, summaries, topic names,
  keywords, Space text and exception text never
  cross IPC and are refilled locally by index.
  Title normalization (regex) and keyword substring
  probing stay Python probes; only their equality/
  match facts enter IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  digest verdict is fabricated.

Space: the digest is Space-scoped and travels
under the caller true Space envelope; an invalid
(blank) Space claim travels under ``global_legacy``
so the TS core decides the legacy refusal. The TS
core refuses a payload ``space_id`` /
``market_intel_space_id`` that disagrees with the
envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``data.market_intel``; the default client is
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
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"market_intel"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "market-intel-judgement.ts"
)


class MarketIntelContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MarketIntelRefusalError(MarketIntelContractError):
    """The TS market intel core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: judged space, else global bucket."""
    from src.common.feed_value import feed_envelope_space

    return feed_envelope_space(space_id)


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.feed_value import (
        feed_method_or_none, feed_params_or_none,
        feed_space_or_none)

    judged_method = feed_method_or_none(method, METHODS)
    if judged_method is None:
        raise MarketIntelContractError(
            "unknown market intel method")
    judged_space = feed_space_or_none(space_id)
    if judged_space is None:
        raise MarketIntelContractError("space_id is required")
    judged_params = feed_params_or_none(params)
    if judged_params is None:
        raise MarketIntelContractError(
            "market intel params shape is invalid")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.feed_value import feed_error_parts

    if type(response) is not dict:
        raise MarketIntelContractError(
            "market intel core response shape is invalid")
    ok = dict.get(response, "ok")
    if ok is True:
        result = dict.get(response, "result")
        if type(result) is not dict:
            raise MarketIntelContractError(
                "market intel core result shape is invalid")
        return result
    if ok is not False:
        raise MarketIntelContractError(
            "market intel core response shape is invalid")
    parts = feed_error_parts(dict.get(response, "error"))
    if parts["name"] == "MarketIntelCoreError" and parts["reason"]:
        raise MarketIntelRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MarketIntelContractError(
        f"{parts['name']}: {parts['message']}")


class MarketIntelClient:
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
                "market intel sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``data.market_intel`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "market intel op envelope shape is invalid")
        judged = build_request(
            dict.get(request, "method"),
            dict.get(request, "space_id"),
            dict.get(request, "params"))
        space_id = judged["space_id"]
        try:
            outcome = sidecar.call(
                "data.market_intel",
                {
                    "space_id": space_id,
                    "op": judged["method"],
                    "payload": judged["params"],
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", None)
            message = raw if type(raw) is str else ""
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: ",
                             message)
            if match and match.group(1) == \
                    "MarketIntelCoreError":
                return {"ok": False, "error": {
                    "name": "MarketIntelCoreError",
                    "reason": match.group(2),
                    "message": "market intel core refused"}}
            raise SidecarUnavailableError(
                "market intel sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if type(outcome) is not dict \
                or type(dict.get(outcome, "outcome")) is not dict:
            raise SidecarUnavailableError(
                "market intel sidecar outcome shape is invalid")
        return {"ok": True,
                "result": dict.get(outcome, "outcome")}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MarketIntelClient | None = None


def default_client() -> MarketIntelClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MarketIntelClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MARKET_INTEL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MarketIntelClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MarketIntelClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MarketIntelClient | None = None


def resident_test_client() -> MarketIntelClient:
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
        f'import {{ dispatchMarketIntel }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMarketIntel(req);"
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
                    "market intel resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "market intel resident test driver closed")
            return json.loads(line)

    _resident_client = MarketIntelClient(transport)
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
