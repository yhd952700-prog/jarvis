"""pendulum status single exit (SBOM batch 39).

pendulum 3.3.0 (sdispater/pendulum, MIT verbatim wheel
LICENSE "Copyright (c) 2015 Sebastien Eustace", wheel
sha256 pinned in the batch 39 POC) is proven whole in
the batch 39 Actions POC (timezone-aware construct,
UTC convert, ISO parse, duration/diff arithmetic,
invalid parse rejects). Division: shipped
date_parse/iso_time (python-dateutil) stays sole
date/ISO parsing authority -- queue class-2 pinned
preset only, not bundled, src zero import. This exit
only reports status; it never runs pendulum. Wiring
needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["pendulum_status"]


def pendulum_status() -> Dict[str, Any]:
    return cli_tool_status(
        'pendulum', 'MIT', '3.3.0',
        'pendulum',
        'status only; datetime preset, date_parse/iso_time '
        'stays sole date/ISO parsing authority, wiring '
        'needs QG/Hughes ruling')
