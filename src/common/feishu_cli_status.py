"""Feishu/Lark official CLI status single exit (逐面换开源飞书CLI面).

选一: larksuite/cli (official Lark/飞书 CLI, MIT, npm
@larksuite/cli pinned 1.0.102, Node >=16, Go binary fetched by
official postinstall) as the Feishu channel-tooling winner:
200+ commands over Messenger/Docs/Base/Sheets/Calendar/Mail/
Tasks/Meetings plus raw Open Platform api access and official
Agent Skills. Whole official usage = npm install -g
@larksuite/cli, then lark-cli config init / auth login,
proven account-free by scripts/feishu_cli_poc.py on the
feishu-cli-verify Actions runner (postinstall binary download
never on this 1.5-core host).

Boundary (honest, no fake green): no real Feishu account is
connected; upstream itself warns the CLI acts under the
authorized user identity and carries prompt-injection /
data-leak risk, so any wiring stays behind Jarvis approval
gates + Space isolation and Hughes connecting his own
account. Existing shipped surface is only the chat_adapters
registry entry (feishu, Lark OpenAPI SDK label); there is no
self-built Feishu adapter code to delete, zero lines deleted.
Real-account send/read NOT_VERIFIED. This exit only reports
status; the tool is never executed here.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["feishu_cli_status"]


def feishu_cli_status() -> dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'lark-cli', 'MIT', ('lark-cli',),
        'runs_feishu_cli',
        'status only; MIT whole official set 1.0.102 '
        '(@larksuite/cli, Node >=16) Feishu channel-tooling '
        'winner, Actions account-free POC only, no real '
        'account connected, acts-under-user-identity risk '
        'keeps wiring behind approval + Space gates, zero '
        'self-built deleted, real-account send/read '
        'NOT_VERIFIED',
        pinned_version='1.0.102')
