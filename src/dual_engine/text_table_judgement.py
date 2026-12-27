"""Python calling contract for the dual-engine
text table judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The text table verdicts (formerly
  ``src/common/text_table.py``: empty-header / rule /
  column-cap / separator / ragged-row gates,
  per-character sanitize actions, column width
  max+cap arithmetic, rule-line mode, and record
  key-union selection) live ONLY in the TypeScript
  core ``sidecar/src/text-table-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; no
  enterprise/ee/AGPL/BSL/SSPL paths, upstream not
  checked out or copied). This module deliberately
  does NOT reimplement those rules -- the former
  Python judgement was deleted when this contract
  landed; that call site is now a thin adapter
  probing in the old order and extracting typed
  facts only: truthiness/membership/comparison
  booleans, per-character class codes (never the
  characters), row lengths, rich cell_len numbers
  and the column cap as decimal text. Cell text,
  header text, record keys/values, separator text
  and exception text never cross IPC and are
  refilled locally. rich cell width / truncation /
  padding and string assembly stay Python
  probe/executor work; only their typed facts
  enter IPC.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: table rendering claims no Space, so calls
travel under the ``global_legacy`` envelope. The
TS core refuses a payload ``space_id`` /
``text_table_space_id`` that disagrees with the
envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``text.table``; the default client is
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

from src.common.table_value import (
    judged_table_method,
    judged_table_params,
    judged_table_space,
    table_error_parts,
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

METHODS = frozenset({"text_table"})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "text-table-judgement.ts"
)


class TextTableContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class TextTableRefusalError(TextTableContractError):
    """The TS text table core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = judged_table_params(params) or {}
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space: explicit space, else global bucket.

    table-check 2026-12-27: container space stringified
    (secret included); garbage reads global.
    """
    return judged_table_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's.

    table-check 2026-12-27: unhashable method crashed,
    unknown echoed, bare params crashed, secret params rode,
    100k space accepted. All judged.
    """
    judged_method = judged_table_method(method, METHODS)
    if judged_method is None:
        raise TextTableContractError(
            "unknown text table method")
    judged_space = judged_table_space(space_id)
    if judged_space is None:
        raise MissingSpaceError("space_id is required")
    judged_params = judged_table_params(params)
    if judged_params is None:
        raise TextTableContractError(
            "text table params must be a mapping")
    return {"method": judged_method, "space_id": judged_space,
            "params": judged_params}


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if not isinstance(response, Mapping):
        raise TextTableContractError(
            "text table core refused: malformed response")
    if response.get("ok") is True:
        return response.get("result")
    parts = table_error_parts(response.get("error"))
    if parts["name"] == "TextTableCoreError" and parts["reason"]:
        raise TextTableRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise TextTableContractError(
        f"{parts['name']}: {parts['message']}")


class TextTableClient:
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
                "text table sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``text.table`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        # table-check 2026-12-27: garbage envelope rode IPC
        # and touched the sidecar; judge first.
        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "text table op has no IPC envelope without a Space")
        space_id = judged_table_space(request.get("space_id"))
        method = judged_table_method(request.get("method"), METHODS)
        params = judged_table_params(request.get("params"))
        if space_id is None or method is None or params is None:
            raise SidecarUnavailableError(
                "text table op has no IPC envelope without a Space")
        try:
            outcome = sidecar.call(
                "text.table",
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
            if match and match.group(1) == "TextTableCoreError":
                return {"ok": False, "error": {
                    "name": "TextTableCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)}}
            raise SidecarUnavailableError(
                "text table sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) \
                or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "text table sidecar unavailable: "
                "malformed outcome")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: TextTableClient | None = None


def default_client() -> TextTableClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = TextTableClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_TEXT_TABLE_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> TextTableClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return TextTableClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: TextTableClient | None = None


def resident_test_client() -> TextTableClient:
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
        f'import {{ dispatchTextTable }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchTextTable(req);"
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
                    "text table resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "text table resident test driver closed")
            return json.loads(line)

    _resident_client = TextTableClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    judged_params = judged_table_params(params)
    if judged_params is None:
        raise TextTableContractError(
            "text table params must be a mapping")
    return default_client().call(
        method, GLOBAL_SPACE, judged_params)
