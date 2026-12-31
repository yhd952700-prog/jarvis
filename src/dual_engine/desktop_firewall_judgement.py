"""Python calling contract for the dual-engine
desktop firewall inspection judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- The firewall verdicts (formerly in
  ``src/desktop/firewall.py`` inspect_firewall and
  its helpers: PowerShell run-result pick, JSON
  list-parse acceptance and dict-item keep
  selection, allow-rule answer pick, PowerShell
  truthy and network-category picks, and the
  final risk/reason/error/guidance ordering) live
  ONLY in the TypeScript core
  ``sidecar/src/desktop-firewall-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream source
  not checked out or copied). This module
  deliberately does NOT reimplement those rules --
  the former Python judgement was deleted when this
  contract landed; the desktop call sites are now
  thin adapters probing only (os.name, subprocess
  read-only PowerShell queries, json) and
  extracting typed facts only. Profile/network
  names, addresses, ports and error message text
  never cross IPC; the adapter refills the exact
  old values locally per verdict.
- If no transport is available the caller must fail
  closed: the call raises and no Python fallback
  decision path runs when the core is down -- no
  verdict is fabricated.

Space: the firewall inspection is not bound to a
Space, so calls travel under the ``global_legacy``
envelope; the TS core refuses a payload
``space_id`` / ``firewall_space_id`` that disagrees
with the envelope.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``desktop.firewall``; the default client is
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

METHODS = frozenset({
    "run_result", "parse_list", "allow_rule",
    "truthy", "network_category", "inspect",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "desktop-firewall-judgement.ts"
)


class DesktopFirewallContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class DesktopFirewallRefusalError(DesktopFirewallContractError):
    """The TS desktop firewall core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason if type(reason) is str and re.fullmatch(
            r"[a-z][a-z0-9_]{0,63}", reason) else "refused"
        self.params = {}
        super().__init__("desktop firewall core refused")


def _clean_space(space_id: Any) -> str | None:
    if type(space_id) is not str:
        return None
    space = space_id.strip()
    if not space or len(space) > 128 or any(
            ord(ch) < 0x20 or ord(ch) == 0x7F for ch in space):
        return None
    return space


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    Garbage/container shapes read the global bucket, never
    their repr."""
    return _clean_space(space_id) or GLOBAL_SPACE


def _clean_params(params: Any) -> dict[str, Any]:
    """Typed facts only: exact keys, bool/None/bounded enum
    text/bool-list values. Secret-shaped keys and container
    values never cross IPC."""
    if params is None:
        return {}
    if type(params) is not dict or len(params) > 32:
        raise DesktopFirewallContractError(
            "desktop firewall params invalid")
    clean: dict[str, Any] = {}
    for key, value in params.items():
        if type(key) is not str or not re.fullmatch(
                r"[a-z][a-z0-9_]{0,63}", key) or any(
                part in key for part in (
                    "secret", "token", "password", "api_key",
                    "credential")):
            raise DesktopFirewallContractError(
                "desktop firewall params invalid")
        if value is None or type(value) is bool:
            clean[key] = value
        elif type(value) is str and len(value) <= 64 and all(
                0x20 <= ord(ch) != 0x7F for ch in value):
            clean[key] = value
        elif type(value) is list and len(value) <= 1000 and all(
                type(item) is bool for item in value):
            clean[key] = list(value)
        else:
            raise DesktopFirewallContractError(
                "desktop firewall params invalid")
    return clean


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if type(method) is not str or method not in METHODS:
        raise DesktopFirewallContractError(
            "unknown desktop firewall method")
    space = _clean_space(space_id)
    if space is None:
        raise DesktopFirewallContractError(
            "desktop firewall space invalid")
    return {
        "method": method,
        "space_id": require_space_id(space),
        "params": _clean_params(params),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if type(response) is not dict:
        raise DesktopFirewallContractError(
            "desktop firewall response invalid")
    if response.get("ok") is True:
        return response.get("result")
    if response.get("ok") is not False:
        raise DesktopFirewallContractError(
            "desktop firewall response invalid")
    error = response.get("error")
    if type(error) is not dict:
        error = {}
    name = error.get("name")
    reason = error.get("reason")
    if name == "DesktopFirewallCoreError" \
            and type(reason) is str and re.fullmatch(
                r"[a-z][a-z0-9_]{0,63}", reason):
        # Message/params from the wire never echo.
        raise DesktopFirewallRefusalError(
            reason, "desktop firewall core refused", {})
    raise DesktopFirewallContractError(
        "desktop firewall core refused")


class DesktopFirewallClient:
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
                "desktop firewall sidecar unavailable "
                f"({type(exc).__name__})"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``desktop.firewall`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        if type(request) is not dict:
            raise SidecarUnavailableError(
                "desktop firewall request invalid")
        space_id = _clean_space(request.get("space_id"))
        method = request.get("method")
        if space_id is None or type(method) is not str \
                or method not in METHODS:
            raise SidecarUnavailableError(
                "desktop firewall op has no IPC envelope "
                "without a Space"
            )
        try:
            params = _clean_params(request.get("params"))
        except DesktopFirewallContractError as exc:
            raise SidecarUnavailableError(
                "desktop firewall request invalid") from exc
        try:
            outcome = sidecar.call(
                "desktop.firewall",
                {
                    "space_id": space_id,
                    "op": method,
                    "payload": params,
                },
                space_id=space_id,
            )
        except Exception as exc:  # map typed refusal back to envelope
            raw = getattr(exc, "message", None)
            message = raw if type(raw) is str else ""
            match = re.match(
                r"^(DesktopFirewallCoreError)"
                r"(?:\[([a-z][a-z0-9_]{0,63})\])?: ",
                message)
            if match:
                return {"ok": False, "error": {
                    "name": "DesktopFirewallCoreError",
                    "reason": match.group(2),
                    "message": "desktop firewall core refused"}}
            raise SidecarUnavailableError(
                "desktop firewall sidecar unavailable "
                f"({type(exc).__name__})") from exc
        if type(outcome) is not dict \
                or type(outcome.get("outcome")) is not dict:
            raise SidecarUnavailableError(
                "desktop firewall sidecar response invalid")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: DesktopFirewallClient | None = None


def default_client() -> DesktopFirewallClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = DesktopFirewallClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_DESKTOP_FIREWALL_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> DesktopFirewallClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return DesktopFirewallClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: DesktopFirewallClient | None = None


def resident_test_client() -> DesktopFirewallClient:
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
        f'import {{ dispatchDesktopFirewall }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchDesktopFirewall(req);"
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
                    "desktop firewall resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "desktop firewall resident test driver closed")
            return json.loads(line)

    _resident_client = DesktopFirewallClient(transport)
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
