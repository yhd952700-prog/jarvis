"""anarlog status single exit (SBOM batch 30).

anarlog desktop_v2.0.22 (fastrepl/anarlog, MIT verbatim
LICENSE Copyright (c) 2023-present Fastrepl, Inc. for the
community layer; LICENSING.md path boundary read first --
enterprise/** is commercially licensed and never taken,
bundled or run; official linux x86_64 .deb sha256 pinned
in scripts/assistant_ui_anarlog_poc.py) is proven whole in
the batch 30 Actions POC (bundled anarlog-cli version /
help / auth status / meetings capabilities, doctor on an
empty base fail-closed, MCP initialize + tools/list).
Division: note_value.judged_meeting_capture stays sole
shipped meeting-capture judgement and Jarvis notes stay
the shipped notes authority -- anarlog is a queue class-2
pinned preset only, not bundled, no second meeting/notes
authority, real capture/transcription NOT_VERIFIED. This
exit only reports status; it never runs anarlog.
Installing it and any real meeting use needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["anarlog_status"]


def anarlog_status() -> Dict[str, Any]:
    return cli_tool_status(
        'anarlog', 'MIT (community); enterprise/** '
        'commercial excluded', '2.0.22', 'anarlog',
        'status only; meeting notepad preset, note_value '
        'stays sole capture judgement, enterprise excluded, '
        'real capture needs Hughes approval')
