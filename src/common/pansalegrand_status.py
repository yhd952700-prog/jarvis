"""pansalegrand status single exit (SBOM batch 38).

PansaLegrand/open-source-skydive 0.7.3-dev.14 at
pinned commit 13652944c9f6f952f48d8b3a8271e5cabafc69a3
(Apache-2.0 verbatim LICENSE "Apache License, Version
2.0, January 2004" plus NOTICE read at the pin) is
proven whole in the batch 38 Actions POC (462 files
fetched whole, 220 Rust files, official Node
gate/align tests 17 pass, no desktop action run).
Division: shipped approval gate stays sole execution
authority and screen_value/interrupt judgement stays
sole frame/interrupt authority -- unapproved routine
action execution and unsigned developer-preview
distribution never taken; queue class-2 pinned preset
only, not bundled, src zero import. This exit only
reports status; it never runs pansalegrand. Wiring
needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["pansalegrand_status"]


def pansalegrand_status() -> Dict[str, Any]:
    return cli_tool_status(
        'pansalegrand', 'Apache-2.0', '0.7.3-dev.14',
        'pansalegrand',
        'status only; desktop-copilot preset, approval '
        'gate stays sole execution authority, '
        'screen_value/interrupt sole frame/interrupt '
        'judgement, wiring needs QG/Hughes ruling')
