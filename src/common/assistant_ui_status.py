"""assistant-ui status single exit (SBOM batch 30).

@assistant-ui/react 0.16.4 (assistant-ui/assistant-ui, MIT
verbatim npm tarball LICENSE Copyright (c) 2026
AgentbaseAI Inc.; sha512 integrity pinned in
scripts/assistant_ui_anarlog_poc.py; Assistant Cloud
optional hosted persistence/analytics not taken) is proven
whole in the batch 30 Actions POC (useLocalRuntime local
ChatModelAdapter, Thread/Message/Composer primitives
rendered in jsdom, append run, message repository
roundtrip). Division: locked workbench stays sole shipped
UI authority and chat_value.judged_message_branch stays
sole shipped message-branch judgement -- assistant-ui is a
queue class-2 pinned preset only, not a frontend
dependency, not bundled, src zero assistant-ui import.
This exit only reports status; it never installs or runs
assistant-ui. Installing it and any wiring needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["assistant_ui_status"]


def assistant_ui_status() -> Dict[str, Any]:
    return cli_tool_status(
        'assistant-ui', 'MIT', '0.16.4', 'assistant-ui',
        'status only; chat primitives preset, locked '
        'workbench stays sole UI authority and chat_value '
        'stays sole branch judgement, Assistant Cloud not '
        'taken, wiring needs QG/Hughes ruling')
