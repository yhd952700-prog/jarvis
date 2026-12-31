"""Python calling contract for the dual-engine
intel recommend-intent judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The recommend-intent verdicts (formerly in
  ``src/intelligence/recommend_intent.py``:
  rule_recommend reason selection, ranking order
  and cold-start flags, intent_gate keyword
  intent selection with high-risk / approval
  flags (permission never granted),
  emotion_triage priority bands and queue order
  (auto-reply always False; owner profiling
  refused), and multimodal_manifest modality /
  engine-status acceptance, understood flags and
  completeness (fabricated always False)) live
  ONLY in the TypeScript core
  ``sidecar/src/intel-recommend-intent-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement in
  ``src/intelligence/recommend_intent.py`` was
  deleted when this contract landed; that call
  site is now a thin adapter probing in the old
  order and extracting typed facts only (outcome
  enums, numeric values, comparison/truthiness
  booleans, probe error stages, codepoints,
  indices). Space, item/message text, tags,
  refs and exception text never cross IPC;
  values and error text are rendered locally,
  and _common coercions, lower-casing, arithmetic
  and equality comparisons stay in Python as the
  data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  recommend-intent verdict is fabricated either
  way.

Space: calls travel under the caller's real Space
envelope (the judgement is Space-scoped; the
signed envelope and params space must match, and
the TS core refuses a payload ``space_id`` /
``intel_recommend_intent_space_id`` that
disagrees). An invalid Space claim travels under
the ``global_legacy`` bucket so the TS core, not
a local copy, refuses it with the legacy error.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``intel.recommend_intent``; the default client is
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

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({"rule_recommend", "intent_gate",
                     "emotion_triage", "multimodal_manifest"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "intel-recommend-intent-judgement.ts"
)


__all__ = ["GLOBAL_SPACE", "METHODS",
           "IntelRecommendIntentContractError",
           "IntelRecommendIntentRefusalError",
           "SidecarUnavailableError", "envelope_space_id",
           "build_request", "unwrap_response",
           "IntelRecommendIntentClient", "sidecar_transport",
           "default_client", "default_ts_core_path",
           "oneshot_client", "resident_test_client", "judge"]


class IntelRecommendIntentContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class IntelRecommendIntentRefusalError(IntelRecommendIntentContractError):
    """The TS intel recommend-intent core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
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
        raise IntelRecommendIntentContractError(
            f"unknown intel recommend-intent method: {method}")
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
    message = str(error.get("message") or "intel recommend-intent core refused")
    reason = error.get("reason")
    if name == "IntelRecommendIntentCoreError" \
            and isinstance(reason, str) and reason:
        raise IntelRecommendIntentRefusalError(reason, message, error.get("params"))
    raise IntelRecommendIntentContractError(f"{name}: {message}")


class IntelRecommendIntentClient:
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
                f"intel recommend-intent sidecar unavailable: {exc}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``intel.recommend_intent`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "intel recommend-intent op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "intel.recommend_intent",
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
                    "IntelRecommendIntentCoreError":
                return {"ok": False, "error": {
                    "name": "IntelRecommendIntentCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "intel recommend-intent sidecar unavailable: "
                f"{message}") from exc
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: IntelRecommendIntentClient | None = None


def default_client() -> IntelRecommendIntentClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = IntelRecommendIntentClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_INTEL_RECOMMEND_INTENT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> IntelRecommendIntentClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return IntelRecommendIntentClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: IntelRecommendIntentClient | None = None


def resident_test_client() -> IntelRecommendIntentClient:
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
        f'import {{ dispatchIntelRecommendIntent }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchIntelRecommendIntent(req);"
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
                    "intel recommend-intent resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "intel recommend-intent resident test driver closed")
            return json.loads(line)

    _resident_client = IntelRecommendIntentClient(transport)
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
    return default_client().call(
        method, space_id, dict(params or {}))
