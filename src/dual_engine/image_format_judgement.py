"""Python calling contract for the dual-engine
image format judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The image format verdicts (formerly in
  ``src/common/image_format.py`` probe_image:
  allowed-formats unknown-name refusal,
  bytes-like/empty data refusal, Pillow
  structure/verify failure fail-closed,
  format/dimension gates, allowed membership
  gate, and media-type/extension/int picks)
  live ONLY in the TypeScript core
  ``sidecar/src/image-format-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement was deleted when this
  contract landed; the call site is now a thin
  adapter probing only (allowed-name
  normalisation, isinstance/truthiness/bytes
  conversion, Pillow open/size/verify, dict get
  and int coercion) and extracting typed facts
  only. Image bytes, format names and exception
  text never cross IPC; the adapter refills the
  exact old values locally per verdict.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: image format probing is not bound to a
Space, so calls travel under the ``global_legacy``
envelope; the TS core refuses a payload
``space_id`` / ``image_space_id`` that disagrees
with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``media.image_format``; the default client is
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
    "allowed", "data", "probe", "build",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "image-format-judgement.ts"
)


class ImageFormatContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ImageFormatRefusalError(ImageFormatContractError):
    """The TS image format core refused; ``reason`` is readable."""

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
        raise ImageFormatContractError("unknown image format method")
    judged_space = judged_image_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_image_params(params)
    if judged_params is None:
        raise ImageFormatContractError("image format params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ImageFormatContractError(
            "image format core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = image_error_parts(response.get("error"), "image format")
    if parts["name"] == "ImageFormatCoreError" and parts["reason"]:
        raise ImageFormatRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ImageFormatContractError(f"{parts['name']}: {parts['message']}")


class ImageFormatClient:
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
                "image format sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``media.image_format`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # image-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "image format op has no IPC envelope without a Space")
        space_id = judged_image_space(request.get("space_id"))
        method = judged_image_method(request.get("method"), METHODS)
        params = judged_image_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "image format op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "media.image_format",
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
                    "ImageFormatCoreError":
                return {"ok": False, "error": {
                    "name": "ImageFormatCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "image format sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "image format sidecar unavailable: malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ImageFormatClient | None = None


def default_client() -> ImageFormatClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ImageFormatClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_IMAGE_FORMAT_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ImageFormatClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ImageFormatClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ImageFormatClient | None = None


def resident_test_client() -> ImageFormatClient:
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
        f'import {{ dispatchImageFormat }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchImageFormat(req);"
        "    process.stdout.write("
        "JSON.stringify({ ok: true, result }) + '\\n');"
        "  } catch (error) {"
        "    process.stdout.write(JSON.stringify({ ok: false,"
        "      error: { name: error.name, message: error.message,"
        "               reason: error.reason, params: error.params } }) + '\\n');"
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
                    "image format resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "image format resident test driver closed")
            return json.loads(line)

    _resident_client = ImageFormatClient(transport)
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
        method, space_id, params)
