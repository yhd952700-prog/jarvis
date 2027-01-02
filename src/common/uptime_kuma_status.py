"""uptime-kuma status single exit (SBOM batch 42).

uptime-kuma 2.5.14 at pinned commit
5cd15a390ba4d13e40f6d12a24ac7cc04fbaced0
(louislam/uptime-kuma, MIT verbatim LICENSE "MIT
License" + "Copyright (c) 2021 Louis Lam" read at the
pin) is proven whole in the batch 42 Actions POC (805
files fetched whole, 109 notification-provider modules,
official monitor-conditions tests 21 pass). No server
started, no monitor created, no notification sent.
Division: shipped monitor_value/health_value stay sole
monitor/health judgement authorities and the approval
gate stays sole outbound authority -- queue class-2
pinned preset only, not bundled, no second monitoring
authority, src zero import. This exit only reports
status; it never runs uptime-kuma. Wiring needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["uptime_kuma_status"]


def uptime_kuma_status() -> Dict[str, Any]:
    return cli_tool_status(
        'uptime-kuma', 'MIT', '2.5.14',
        'uptime-kuma',
        'status only; uptime-monitor preset, '
        'monitor_value/health_value sole shipped '
        'monitor/health judgement authorities, approval '
        'gate sole outbound authority, wiring needs '
        'QG/Hughes ruling')
