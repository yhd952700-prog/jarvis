"""home-assistant status single exit (SBOM batch 34).

homeassistant 2026.12.4 (home-assistant/core, Apache-2.0
verbatim wheel licenses/LICENSE.md "Apache License
Version 2.0, January 2004", METADATA License-Expression
Apache-2.0, wheel sha256 6ae7df2b... hash-pinned closure
in packaging/ci-skills-home-poc-requirements.txt;
documentation CC BY-NC-SA and the Nabu Casa cloud
subscription never taken) is proven whole offline in the
batch 34 Actions POC (isolated Python 3.14.2 venv, core
HomeAssistant object, state machine, event bus, service
registry, 1600 component manifests, oversize state
fail-closed). Division: shipped automation_value
judged_home_automation/home_automation_may_run stays
sole home automation admission authority -- home-assistant
is a queue class-2 pinned preset only, not bundled, no
second home console, no real device/account wiring, real
home NOT_VERIFIED, src zero homeassistant import. This
exit only reports status; it never runs home-assistant.
Installing it and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["home_assistant_status"]


def home_assistant_status() -> Dict[str, Any]:
    return cli_tool_status(
        'home-assistant', 'Apache-2.0', '2026.12.4',
        'homeassistant',
        'status only; home preset, automation_value stays '
        'sole home automation admission authority, no real '
        'device wiring, wiring needs QG/Hughes ruling')
