"""Paperclip status single exit (Hughes 2026-12-30 batch 18).

Paperclip (paperclipai/paperclip, MIT, 125720 stars and
719567 KB repo read 2026-12-30; whole-machine app to manage
agents at work) is a whole-machine opponent: learn design
and extract parts only, never take it whole, or it becomes
a second agent management authority beside Jarvis. Pinned
dev preset only: not bundled, installed or redistributed.
This exit only reports status: it never imports, installs
or runs Paperclip, never starts its server or manages any
agent, and never echoes credentials. Any run needs Hughes
approval first.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import opponent_status

__all__ = ["paperclip_status"]


def paperclip_status() -> Dict[str, Any]:
    return opponent_status('paperclip', 'MIT', 'paperclip', 'status only; whole-machine opponent preset, not bundled or installed (its agent management would be a second authority), learn design and extract parts only, any run needs Hughes approval')
