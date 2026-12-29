"""Suspend/resume judgement: sole authority.

Design learned from mastra-ai/mastra (Apache-2.0 outside any ee/
directory, Copyright (c) 2025 Kepler Software, Inc.; ee/ under the
Mastra Enterprise License, not used; design only, no code copied):
a workflow step suspends for human input/approval, execution state
is persisted as a snapshot, and resume reruns the paused step with
schema-validated data. Jarvis hardens two edges Mastra leaves soft:
a rejected approval is its own terminal verdict, never a success,
and a step that already committed side effects may only rerun when
it is idempotent, so resume never double-executes. Garbage input
reads None, never defaults to resuming.
"""

_STATES = ("pending", "running", "suspended", "completed",
           "failed", "cancelled")
_DECISIONS = ("approved", "rejected", "not_required")


def _exact_bool(value):
    return value if type(value) is bool else None


def judged_suspend_resume(state=None, snapshot_persisted=None,
                          resume_data_valid=None, decision=None,
                          step_idempotent=None):
    """Return resume / bail_rejected / refuse, or None on garbage."""
    flags = [_exact_bool(v) for v in
             (snapshot_persisted, resume_data_valid, step_idempotent)]
    if any(v is None for v in flags):
        return None
    if state not in _STATES or decision not in _DECISIONS:
        return None
    if state != "suspended":
        return "refuse"
    if decision == "rejected":
        return "bail_rejected"
    snapshot_persisted, resume_data_valid, step_idempotent = flags
    if not (snapshot_persisted and resume_data_valid
            and step_idempotent):
        return "refuse"
    return "resume"


def resume_may_run(verdict):
    """Only an exact resume verdict may rerun the paused step."""
    return verdict == "resume"
