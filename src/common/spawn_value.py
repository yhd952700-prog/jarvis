"""Spawn-shape judgement: one authority for 派生 (spawn) surfaces.

Thread spawn, delegation spawn-pause, Go-engine process spawn and
team scale-out member spawn all accepted garbage shapes: a
non-callable thread target spawned a thread that died instantly
while start reported success (fake running), clear_stop="false"
cleared the stop event, container thread names rode through, a
tampered spawn_paused="false" read as paused, a tampered Go
process handle crashed call/status instead of failing closed, a
non-executable engine binary leaked its path in a raw
PermissionError, and garbage team roles/pool rows crashed
scale-out. Judgement is fail-closed: garbage never spawns, never
clears a stop, never reads as paused/running, and never rides
into errors.
"""
from __future__ import annotations

from typing import Any, Callable, Optional
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
judged_spawn_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_THREAD_NAME = 128


def judged_thread_name(value: Any) -> Optional[str]:
    """Bounded single-line text name, else None (never spawn)."""
    if not isinstance(value, str):
        return None
    name = value.strip()
    if not name or len(name) > MAX_THREAD_NAME:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        return None
    return name


def judged_spawn_target(value: Any) -> Optional[Callable[[], None]]:
    """Only a real callable spawns; garbage never fake-runs."""
    return value if callable(value) else None




def judged_spawn_seq(value: Any) -> int:
    """True non-negative int sequence, else 0 (tamper reset)."""
    return int_in_range_or_default(value, 0, 2**53, 0)
