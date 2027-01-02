"""loguru status single exit (SBOM batch 36).

loguru 0.8.0 (Delgan/loguru, MIT verbatim wheel LICENSE
"MIT License, Copyright (c) 2017", wheel sha256 pinned
in scripts/loguru_mermaid_poc.py) is proven whole in
the batch 36 Actions POC (serialize JSON sink with bind
extra, level filtering, file rotation + retention,
exception capture). Division: shipped structlog stays
sole structured-logging authority and log_value stays
sole residual log-shape judgement authority -- loguru
is a queue class-2 pinned preset only, not bundled, no
second logging facade, src zero loguru import. This
exit only reports status; it never runs loguru.
Installing it and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["loguru_status"]


def loguru_status() -> Dict[str, Any]:
    return cli_tool_status(
        'loguru', 'MIT', '0.8.0', 'loguru',
        'status only; logging preset, structlog stays '
        'sole structured-logging authority, log_value '
        'sole log-shape judgement, wiring needs '
        'QG/Hughes ruling')
