"""Python calling contract for the dual-engine
reminder settings judgement core.

Single-authority split (Hughes dual-engine ruling,
2026-12-19):
- Reminder settings judgement (the validation step
  order, quiet_enabled truthy word table,
  _setting_minutes range, _parse_hhmm format and
  valid-time range, _hhmm formatting,
  missed_threshold_hours range and Python
  round-to-minutes, unknown-key rejection,
  dual-source overwrite order, the settings shape
  and the noop/updated outcome) lives ONLY in the
  TypeScript core
  ``sidecar/src/reminder-settings-judgement.ts``,
  validator judgement form after Paperclip (MIT,
  commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
  packages/shared/src/validators/*; packages/shared
  package.json license=MIT, root LICENSE MIT, no
  enterprise/ee/AGPL/BSL/SSPL paths; upstream
  source not checked out or copied). This module
  deliberately does NOT reimplement any of those
  rules -- the former Python judgement in
  ``src/tasks/reminders.py`` was deleted when this
  contract landed; that call site is now a thin
  adapter executing the TS plan steps and
  extracting typed facts (conversion outcomes,
  numeric facts, normalized switch word, key
  allowed-index probes). The SQLite settings
  store, audit, scheduler and notification stay
  Python data plane; setting key names and raw
  values never cross and are refilled locally for
  error text, and a probe exception is re-raised
  locally from the source the TS core selects in
  the old evaluation order.
- If no transport is available the caller must
  fail closed: the call raises and no Python
  fallback decision path runs when the core is
  down -- no settings verdict is fabricated.

Space: reminder settings judgement travels under
the global_legacy envelope (reminder settings are
owner-global; no Space data crosses). The signed
envelope and params space must match, and the TS
core refuses a payload ``space_id`` /
``reminder_settings_space_id`` that disagrees.

Transport is injected like the other cores: the
persistent sidecar host supplies IPC method
``reminder.settings``; the default client is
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
    "settings_plan",
    "update_plan",
    "setting_minutes",
    "parse_hhmm",
    "hhmm",
    "truthy",
    "quiet_enabled",
    "unknown",
    "missed_hours",
    "shape",
    "outcome",
})

CORE_PATH = (
    Path(__file__).resolve().parents[2]
    / "sidecar"
    / "src"
    / "reminder-settings-judgement.ts"
)


class ReminderSettingsContractError(ComputerContractError):
    """Contract/transport failure. Fail closed on any of these."""


class ReminderSettingsRefusalError(ReminderSettingsContractError):
    """The TS reminder_settings core refused; ``reason`` is readable."""

    def __init__(self, reason: str, message: str,
                 params: Mapping[str, Any] | None = None):
        self.reason = reason
        self.params = dict(params or {})
        super().__init__(message or reason)


def envelope_space_id(space_id: Any) -> str:
    """Envelope Space for a call: explicit space, else global bucket.

    settings-check-b: only a bounded single-token Space is
    honoured; a container/unbounded value reads the global
    bucket instead of riding its repr into the envelope."""
    from src.common.settings_value import judged_reminder_space

    return judged_reminder_space(space_id) or GLOBAL_SPACE


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    from src.common.settings_value import (
        judged_reminder_method,
        judged_reminder_params,
        judged_reminder_space,
    )

    judged_method = judged_reminder_method(method, METHODS)
    if judged_method is None:
        raise ReminderSettingsContractError(
            "unknown reminder_settings method")
    judged_params = judged_reminder_params(params)
    if judged_params is None:
        raise ReminderSettingsContractError(
            "reminder_settings params malformed")
    return {
        "method": judged_method,
        "space_id": require_space_id(judged_reminder_space(space_id)),
        "params": judged_params,
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    from src.common.settings_value import reminder_error_parts

    if not isinstance(response, Mapping):
        raise ReminderSettingsContractError(
            "reminder_settings response malformed")
    if response.get("ok") is True:
        return response.get("result")
    parts = reminder_error_parts(response.get("error"))
    if parts["name"] == "ReminderSettingsCoreError" and parts["reason"]:
        raise ReminderSettingsRefusalError(
            parts["reason"], parts["message"], parts["params"])
    raise ReminderSettingsContractError(
        f"{parts['name']}: {parts['message']}")


class ReminderSettingsClient:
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
                "reminder_settings sidecar unavailable: "
                f"{type(exc).__name__}"
            ) from exc
        return unwrap_response(response)


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope:
    IPC ``reminder.settings`` with op = judgement method. A TS
    refusal is mapped back to the envelope; transport
    failure raises and the caller fails closed — never a
    local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        from src.common.settings_value import (
            judged_reminder_method,
            judged_reminder_params,
            judged_reminder_space,
        )

        if not isinstance(request, Mapping):
            raise SidecarUnavailableError(
                "reminder_settings envelope malformed")
        space_id = judged_reminder_space(request.get("space_id"))
        method = judged_reminder_method(request.get("method"), METHODS)
        params = judged_reminder_params(request.get("params"))
        if not space_id or method is None or params is None:
            raise SidecarUnavailableError(
                "reminder_settings envelope malformed")
        try:
            outcome = sidecar.call(
                "reminder.settings",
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
                    "ReminderSettingsCoreError":
                from src.common.settings_value import (
                    reminder_error_parts,
                )

                parts = reminder_error_parts({
                    "name": "ReminderSettingsCoreError",
                    "reason": match.group(2),
                    "message": match.group(3)})
                return {"ok": False, "error": {
                    "name": "ReminderSettingsCoreError",
                    "reason": parts["reason"],
                    "message": parts["message"]}}
            raise SidecarUnavailableError(
                "reminder_settings sidecar unavailable: "
                f"{type(exc).__name__}") from exc
        if not isinstance(outcome, Mapping) or "outcome" not in outcome:
            raise SidecarUnavailableError(
                "reminder_settings sidecar outcome malformed")
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.computer import ensure_default_supervisor

    return sidecar_transport(ensure_default_supervisor())(request)


_default_client: ReminderSettingsClient | None = None


def default_client() -> ReminderSettingsClient:
    """Default client on the one supervised sidecar (shared with the
    other dual-engine cores; no second supervisor, no one-shot
    default). Node missing / sidecar down raises and the
    call fails loudly -- never a fabricated verdict."""
    global _default_client
    if _default_client is None:
        from src.dual_engine.computer import default_supervisor

        _default_client = ReminderSettingsClient(
            _supervisor_transport, supervisor=default_supervisor())
    return _default_client


def default_ts_core_path() -> Path:
    override = (
        os.environ.get(
            "JARVIS_DUAL_ENGINE_REMINDER_SETTINGS_TS_CORE") or ""
    ).strip()
    if override:
        return Path(override)
    return CORE_PATH


def oneshot_client() -> ReminderSettingsClient:
    """Explicit one-shot test transport against the in-repo TS core."""
    return ReminderSettingsClient(
        node_oneshot_transport(default_ts_core_path()))


_resident_client: ReminderSettingsClient | None = None


def resident_test_client() -> ReminderSettingsClient:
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
        f'import {{ dispatchReminderSettings }} from "{core_uri}";'
        "const rl = createInterface({ input: process.stdin });"
        "for await (const line of rl) {"
        "  if (!line.trim()) continue;"
        "  const req = JSON.parse(line);"
        "  try {"
        "    const result = dispatchReminderSettings(req);"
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
                    "reminder_settings resident test driver exited")
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise SidecarUnavailableError(
                    "reminder_settings resident test driver closed")
            return json.loads(line)

    _resident_client = ReminderSettingsClient(transport)
    return _resident_client


def judge(
    method: str,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One judgement call to the TS core. Fail closed;
    no verdict is fabricated locally."""
    from src.common.settings_value import judged_reminder_params

    judged = judged_reminder_params(params)
    if judged is None:
        raise ReminderSettingsContractError(
            "reminder_settings params malformed")
    return default_client().call(method, GLOBAL_SPACE, judged)
