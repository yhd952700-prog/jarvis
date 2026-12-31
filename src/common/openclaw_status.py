"""OpenClaw status single exit (Hughes 2026-12-30 batch 11).

OpenClaw (openclaw/openclaw, MIT, about 397,071 stars read
2026-12-30; whole-machine personal AI assistant with its own
gateway, 20+ chat channels and native apps, binary about
200MB and over 1GB RAM) is a whole-machine opponent: learn
design and extract parts only, never take it whole, or it
becomes a second gateway/agent authority beside Jarvis.
Pinned dev preset only: not bundled, installed or
redistributed. This exit only reports status: it never
imports, installs or runs OpenClaw, never starts its
gateway, and never echoes credentials. Any run needs
Hughes approval first.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import opponent_status

__all__ = ["openclaw_status"]


def openclaw_status() -> Dict[str, Any]:
    return opponent_status('openclaw', 'MIT', 'openclaw', 'status only; whole-machine opponent preset, not bundled or installed (own gateway would be a second authority, about 200MB binary and over 1GB RAM), learn design and extract parts only, any run needs Hughes approval', runs_key='runs_gateway')
