"""Python calling contract for the dual-engine
image batch judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The batch image conversion verdicts (formerly
  ``src/ai/image_batch.py``: space/format/batch/
  bound gates, per-item pixel cap, thumbnail and
  JPEG mode-conversion plan, quality clamp, error
  truncation and ok/failed counting) live ONLY in
  the TypeScript core
  ``sidecar/src/image-batch-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: truthiness/equality booleans, counts,
  dimension/bound/quality decimal text and a public
  format index. Image bytes, file names, Space text
  (beyond the envelope), target-format text and
  exception text never cross IPC and are refilled
  locally. Pillow decode/encode stays a Python
  probe/executor (Pillow is the image authority);
  only its dimension/mode facts enter IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: calls are Space-scoped under the caller
true Space envelope; a blank Space claim travels
under ``global_legacy`` so the TS core decides the
legacy refusal. The TS core refuses a payload
``space_id`` / ``image_batch_space_id`` that
disagrees with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``media.image_batch``; the default client is
supervisor-backed (the one supervised sidecar).
``node_oneshot_transport`` remains an explicit test
transport only."""


from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from src.common.batch_result import (
    batch_error_parts,
    judged_batch_method,
    judged_batch_params,
    judged_batch_space,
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

METHODS = frozenset({"image_batch"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "image-batch-judgement.ts"
)


class ImageBatchContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ImageBatchRefusalError(ImageBatchContractError):
    """The TS image batch core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_batch_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    batch-check 2026-12-27: container space stringified
    (secret included) into the envelope and huge space
    rode; garbage reads the global bucket, never repr.
    """
    return judged_batch_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    batch-check 2026-12-27: unhashable method crashed,
    unknown method echoed, bare params crashed, secret
    params and huge space rode. All judged fail-closed.
    """
    judged_method = judged_batch_method(method, METHODS)
    if judged_method is None:
        raise ImageBatchContractError(
            "unknown image batch method")
    judged_space = judged_batch_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_batch_params(params)
    if judged_params is None:
        raise ImageBatchContractError(
            "image batch params must be a mapping")
    return {
        "method": judged_method,
        "space_id": judged_space,
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise ImageBatchContractError(
            "image batch core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = batch_error_parts(
        response.get("error"), "image batch")
    if parts["name"] == "ImageBatchCoreError" and parts["reason"]:
        raise ImageBatchRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ImageBatchContractError(
        f"{parts['name']}: {parts['message']}")


class ImageBatchClient:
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
                "image batch sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``media.image_batch`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # batch-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first, zero touch.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "image batch op has no IPC envelope "
                "without a Space")
        space_id = judged_batch_space(request.get("space_id"))
        method = judged_batch_method(
            request.get("method"), METHODS)
        params = judged_batch_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "image batch op has no IPC envelope "
                "without a Space")
        try:
            outcome = sidecar.call(
                "media.image_batch",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back
            message = str(getattr(exc, "message", exc))
            match = re.match(r"^(\w+)(?:\[([^\]]+)\])?: (.*)$",
                             message, re.S)
            if match and match.group(1) == \
                    "ImageBatchCoreError":
                return {"ok": False, "error": {
                    "name": "ImageBatchCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "image batch sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "image batch sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ImageBatchClient | None = None


def default_client() -> ImageBatchClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ImageBatchClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_IMAGE_BATCH_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ImageBatchClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ImageBatchClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ImageBatchClient | None = None


def resident_test_client() -> ImageBatchClient:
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
        f'import {{ dispatchImageBatch }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchImageBatch(req);"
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
                    "image batch resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "image batch resident test driver closed")
            return json.loads(line)

    _resident_client = ImageBatchClient(transport)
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
        method, envelope_space_id(space_id), params)
