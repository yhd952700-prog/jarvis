"""home-assistant status single exit (SBOM batch 34).

homeassistant 2026.12.4 (home-assistant/core, Apache-2.0;
documentation CC BY-NC-SA and the Nabu Casa cloud
subscription never taken) is BLOCKED, not installed: its
exact-pinned closure carries orjson==3.13.0 Critical
CVE-2026-120506/GHSA-x24x-6cph-g679, no fixed release
(tools-verify run 53302275160 grype red). Hash lock
withdrawn per Langflow precedent, gate not lowered. Division: shipped automation_value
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
        'status only; BLOCKED orjson Critical no fix, not installed, automation_value stays '
        'sole home automation admission authority, no real '
        'device wiring, wiring needs QG/Hughes ruling')
