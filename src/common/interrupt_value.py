"""Interrupt judgement sole authority (interrupt-check 2026-12-27).

Cancel mode / cancelled flag delegate to failover_value; this module
adds closer/reason judgement for turn interruption surfaces.
"""
from typing import Any

from src.common.failover_value import cancel_mode, is_cancelled

MAX_CLOSERS = 64
MAX_REASON = 500


def is_interrupted(token: Any) -> bool:
    return is_cancelled(token)


def interrupt_mode(value: Any) -> str:
    return cancel_mode(value)


def closer_or_none(value: Any):
    return value if callable(value) else None


def interrupt_reason(value: Any, default: str = "") -> str:
    if isinstance(value, str):
        text = " ".join(value.split())[:MAX_REASON].strip()
        if text:
            return text
    return default if isinstance(default, str) else ""
