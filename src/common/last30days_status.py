"""last30days status single exit (SBOM batch 35).

last30days at pinned commit
0de4243f96007bffd973bafda4424f7a43fe607f
(mvanhorn/last30days-skill, MIT verbatim LICENSE
"Copyright (c) 2026 Matt Van Horn" read at the pin,
SKILL.md version 5.1.2 license MIT) is proven whole
in the batch 35 Actions POC (216 skill files, 147 lib
modules, 18 references, --mock research run offline
schema 1.4 window 30, no credentials, no browser
cookies read). Division: shipped research_value
judged_recent_signal_research stays sole
recent-signal research admission authority --
last30days is a queue class-2 pinned preset only, not
bundled, no bulk skill import, no source login
(connect-apps stays credential authority), src zero
last30days import. This exit only reports status; it
never fetches or runs last30days. Installing any of
it and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["last30days_status"]


def last30days_status() -> Dict[str, Any]:
    return cli_tool_status(
        'last30days', 'MIT', '0de4243f9600',
        'last30days',
        'status only; research preset, research_value '
        'stays sole recent-signal admission authority, '
        'no browser cookies, wiring needs QG/Hughes ruling')
