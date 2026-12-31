"""Hermes Agent status single exit (Hughes 2026-12-30 batch 12).

Hermes Agent (NousResearch/hermes-agent, MIT Copyright (c)
2025 Nous Research, about 277k stars read 2026-12-30;
whole-machine self-improving assistant with its own gateway
across Telegram/Discord/Slack/WhatsApp/Signal/CLI, and an
installer script that pulls uv, Python, Node.js, ripgrep,
ffmpeg and MinGit) is a whole-machine opponent: learn design
and extract parts only, never take it whole, or it becomes a
second gateway/agent authority beside Jarvis. Its LICENSE
also bars forks reusing Nous Research Google OAuth
credentials. Pinned dev preset only: not bundled, installed
or redistributed. This exit only reports status: it never
imports, installs or runs Hermes, never starts its gateway,
and never echoes credentials. Any run needs Hughes approval
first and its own OAuth client.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import opponent_status

__all__ = ["hermes_status"]


def hermes_status() -> Dict[str, Any]:
    return opponent_status('hermes-agent', 'MIT', 'hermes', 'status only; whole-machine opponent preset, not bundled or installed (own gateway would be a second authority, installer pulls uv/Python/Node/ripgrep/ffmpeg/MinGit), learn design and extract parts only, forks must use their own Google OAuth client, any run needs Hughes approval', runs_key='runs_gateway')
