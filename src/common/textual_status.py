"""textual status single exit (SBOM batch 40).

textual 8.2.8 (MIT verbatim wheel
licenses/LICENSE "Copyright (c) 2021 Will McGugan", wheel
sha256 pinned in the batch 40 POC) is proven whole in
the batch 40 Actions POC (headless App compose Label+Button,
run_test pilot click, count/label update). Division: shipped 定版 workbench stays sole shipped UI
authority and terminal_value stays sole terminal
judgement authority
-- queue class-2 pinned
preset only, not bundled, src zero import. This exit
only reports status; it never runs textual. Wiring
needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["textual_status"]


def textual_status() -> Dict[str, Any]:
    return cli_tool_status(
        'textual', 'MIT', '8.2.8',
        'textual',
        'status only; TUI preset, shipped workbench sole UI authority and terminal_value sole terminal judgement, wiring needs QG/Hughes ruling')
