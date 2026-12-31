"""Python calling contract for the dual-engine
media-tool judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Media-tool judgement (image_generate prompt/size/
  explicit-out/seed/engine/fallback gates and
  video_generate duration/range/source gates) lives
  ONLY in the TypeScript core
  ``sidecar/src/media-tool-judgement.ts``, validator
  judgement form after Paperclip (MIT, commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module deliberately
  does NOT reimplement any of those rules -- the former
  Python judgement in ``src/ai/tools/media_tools.py``
  was deleted when this contract landed; that call
  site is now a thin adapter probing in the old order
  (staged, so a failing gate never probes later
  operands) and extracting typed facts (probe
  booleans, numeric decimal strings, probe error
  kind/source). Prompt, paths and engine name never
  cross and error text is refilled locally, and a
  probe exception is re-raised locally from the
  source the TS core selects in the old evaluation
  order. Path containment and image/video generation
  stay Python data plane.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  media-tool verdict is fabricated.

Space: media-tool judgement travels under the
global_legacy envelope (tool operation rules are
owner-global; no Space data crosses). The signed
envelope and params space must match, and the TS core
refuses a payload ``space_id`` /
``media_tool_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``media.tool``; the default client is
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

METHODS = frozenset({"media_tool_judgement"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "media-tool-judgement.ts"
)


class MediaToolContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MediaToolRefusalError(MediaToolContractError):
    """The TS media tool core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        from src.common.tool_value import judged_tool_params
        self.params = judged_tool_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket."""
    from src.common.tool_value import judged_tool_space
    return judged_tool_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.tool_value import (
        judged_tool_method, judged_tool_params)
    judged_method = judged_tool_method(method, METHODS)
    if judged_method is None:
        raise MediaToolContractError(
            "unknown media tool method")
    judged_params = judged_tool_params(params)
    if judged_params is None:
        raise MediaToolContractError(
            "media tool params must be a mapping")
    return {
        "method": judged_method,
        "space_id": require_space_id(space_id),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.tool_value import tool_error_parts
    if isinstance(response, Mapping) and response.get("ok") is True:
        return response.get("result")
    error = response.get("error") if isinstance(response, Mapping) else None
    parts = tool_error_parts(error, "media tool core refused")
    if parts["name"] == "MediaToolCoreError" and parts["reason"]:
        raise MediaToolRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MediaToolContractError(
        f"{parts['name']}: {parts['message']}")


class MediaToolClient:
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
                "media tool sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``media.tool`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.tool_value import (
            judged_tool_method, judged_tool_params,
            judged_tool_space, tool_error_parts)
        space_id = judged_tool_space(
            request.get("space_id")) if isinstance(request, Mapping) else None
        space_id = space_id or ""
        if not space_id:
            raise SidecarUnavailableError(
                "media tool op has no IPC envelope "
                "without a Space"
            )
        try:
            outcome = sidecar.call(
                "media.tool",
                {
                    "space_id": space_id,
                    "op": judged_tool_method(
                        request.get("method"), METHODS) or "",
                    "payload": judged_tool_params(
                        request.get("params")) or {},
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "MediaToolCoreError":
                return {"ok": False, "error": tool_error_parts({
                    "name": "MediaToolCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}, "media tool core refused")}
            raise SidecarUnavailableError(
                "media tool sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "media tool sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MediaToolClient | None = None


def default_client() -> MediaToolClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MediaToolClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MEDIA_TOOL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MediaToolClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MediaToolClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MediaToolClient | None = None


def resident_test_client() -> MediaToolClient:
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
        f'import {{ dispatchMediaTool }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMediaTool(req);"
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
                    "media tool resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "media tool resident test driver closed")
            return json.loads(line)

    _resident_client = MediaToolClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    from src.common.tool_value import judged_tool_params
    judged = judged_tool_params(params)
    if judged is None:
        raise MediaToolContractError(
            "media tool params must be a mapping")
    return default_client().call(method, GLOBAL_SPACE, judged)
