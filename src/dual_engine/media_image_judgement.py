"""Python calling contract for the dual-engine
media image judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Media image judgement (generate prompt strip /
  empty gate, width/height int-conversion outcome
  and 256..1024 clamp, engine normalise outcome
  and unknown-engine gate, procedural /
  pollinations / auto dispatch with auto fallback
  marking and note truncation, pollinations seed
  inclusion and int conversion, request params
  shape, response content-type / size / image
  gates and format refill selection, palette
  keyword-order selection with rng fallback bound,
  night detection, provider registry rows, and
  output-name digest length) lives ONLY in the
  TypeScript core
  ``sidecar/src/media-image-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/media/providers.py`` was deleted when this
  contract landed; that call site is now a thin
  adapter extracting typed facts (probe outcomes,
  counts, equality/containment tokens). The
  httpx/PIL/hash/rng/clock/filesystem probes and
  rendering stay Python data plane; the prompt and
  error originals never cross IPC and are refilled
  locally, and a probe exception is re-raised
  locally from the source the TS core selects.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no media image verdict is fabricated.

Space: media image judgement travels under the
global_legacy envelope (the media surface is
owner-global at this seam). The signed envelope
and params space must match, and the TS core
refuses a payload ``space_id`` /
``media_image_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``media.image``; the default client is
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

from src.common.image_value import (
    image_error_parts,
    judged_image_method,
    judged_image_params,
    judged_image_space,
)

from .computer import (
    ComputerContractError,
    SidecarUnavailableError,
    Transport,
    node_oneshot_transport,
    MissingSpaceError,
)

#: Envelope bucket for explicitly unbound calls; mirrors
#: src.ai.runtime_scope.GLOBAL_SPACE without importing the AI layer.
GLOBAL_SPACE = "global_legacy"

METHODS = frozenset({
    "generate_gate",
    "engine_gate",
    "auto_outcome",
    "pollinations_plan",
    "pollinations_response",
    "palette_plan",
    "night",
    "providers",
    "out_name",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "media-image-judgement.ts"
)


class MediaImageContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class MediaImageRefusalError(MediaImageContractError):
    """The TS media-image core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_image_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    image-check 2026-12-27: container space stringified
    (secret included) into the envelope; garbage reads
    the global bucket, never repr.
    """
    return judged_image_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    image-check 2026-12-27: unhashable method crashed,
    unknown method echoed, bare params crashed, secret
    params rode. All judged fail-closed.
    """
    judged_method = judged_image_method(method, METHODS)
    if judged_method is None:
        raise MediaImageContractError("unknown media-image method")
    judged_space = judged_image_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_image_params(params)
    if judged_params is None:
        raise MediaImageContractError("media-image params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise MediaImageContractError(
            "media-image core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = image_error_parts(response.get("error"), "media-image")
    if parts["name"] == "MediaImageCoreError" and parts["reason"]:
        raise MediaImageRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise MediaImageContractError(f"{parts['name']}: {parts['message']}")


class MediaImageClient:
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
                "media-image sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``media.image`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # image-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "media-image op has no IPC envelope without a Space")
        space_id = judged_image_space(request.get("space_id"))
        method = judged_image_method(request.get("method"), METHODS)
        params = judged_image_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "media-image op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "media.image",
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
                    "MediaImageCoreError":
                return {"ok": False, "error": {
                    "name": "MediaImageCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "media-image sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "media-image sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: MediaImageClient | None = None


def default_client() -> MediaImageClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = MediaImageClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_MEDIA_IMAGE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> MediaImageClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return MediaImageClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: MediaImageClient | None = None


def resident_test_client() -> MediaImageClient:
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
        f'import {{ dispatchMediaImage }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchMediaImage(req);"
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
                    "media-image resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "media-image resident test driver closed")
            return json.loads(line)

    _resident_client = MediaImageClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    return default_client().call(
        method, GLOBAL_SPACE, params)
