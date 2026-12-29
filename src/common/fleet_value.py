"""Fleet/worktree admission judgement sole authority.

Learned from Orca (stablyai/orca, MIT, Copyright (c) 2026
Lovecast Inc.) audit 2026-12-29: one task, one isolated
worktree, fleet supervised as a whole. Jarvis had dispatch
claim judgement but no authority that two parallel tasks
never share a worktree, nor that the fleet cap is never
over-opened on an unknown running count. Garbage reads
refused/None, never admit.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

__all__ = ["fleet_admission", "judged_fleet_assignments"]

_MAX_ROWS = 10000


def judged_fleet_assignments(
        value: Any) -> Optional[List[Dict[str, str]]]:
    """Exact task/worktree rows, unique both ways, or None."""
    if type(value) is not list or len(value) > _MAX_ROWS:
        return None
    out: List[Dict[str, str]] = []
    tasks, worktrees = set(), set()
    for row in value:
        if type(row) is not dict:
            return None
        task_id, worktree = row.get("task_id"), row.get("worktree")
        if type(task_id) is not str or not task_id.strip():
            return None
        if len(task_id) > 512:
            return None
        if type(worktree) is not str or len(worktree) > 4096:
            return None
        if not worktree.startswith("/") or ".." in worktree.split("/"):
            return None
        if task_id in tasks or worktree in worktrees:
            return None
        tasks.add(task_id)
        worktrees.add(worktree)
        out.append({"task_id": task_id, "worktree": worktree})
    return out


def fleet_admission(running: Any, cap: Any) -> str:
    """admit only on exact counts below cap; unknown refused."""
    if type(running) is not int or type(cap) is not int:
        return "refused"
    if running < 0 or cap < 0:
        return "refused"
    return "admit" if running < cap else "full"
