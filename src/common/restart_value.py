"""Restart-shape judgement: one authority for restart surfaces.

Patrol restart guard, desktop repair/app restart and the sidecar
restart clean-fence all read caller/state shapes that may be
garbage (tampered state files, injected fakes, stock bad rows).
Before this, a bare-string restart history split into single
characters, ``restart="false"`` stopped and started the gateway,
a start() returning ``"false"`` read as a successful restart,
``_closing="false"`` blocked restart forever, and a string pid
passed the sidecar restart clean-fence. Judgement here is
fail-closed: garbage never restarts, never reads as success,
and never rides repr/secret into results or errors.
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.duration_value import judged_duration_number
from src.common.timeout_value import timeout_seconds_clamped
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_default
judged_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

_PROBATION_STATES = ("probation", "supervised", "promoted")




def judged_restart_times(value: Any, *, cap: int = 1000) -> list:
    """Restart timestamps: list/tuple of finite non-negative numbers."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value:
        if type(item) not in (int, float):
            continue
        stamp = judged_duration_number(item)
        if stamp is not None and stamp >= 0:
            out.append(stamp)
    return out[-cap:] if cap > 0 else []


def judged_probation_state(value: Any) -> str:
    """Known probation state, else the strictest (fail-closed)."""
    return value if type(value) is str and value in _PROBATION_STATES else "probation"


def judged_escalated_window(value: Any) -> Any:
    """Escalation window bucket: non-negative int or bounded text."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value >= 0:
        return value
    if isinstance(value, str) and value.strip() and len(value) <= 64:
        return value
    return None


def judged_window_seconds(value: Any, default: float) -> float:
    return timeout_seconds_clamped(value, default, high=7 * 86400.0)


def judged_max_restarts(value: Any, default: int) -> int:
    if type(value) is not int:
        return max(0, min(default, 100)) \
            if type(default) is int else 0
    return max(0, min(value, 100))


def judged_backoff_seconds(value: Any, default: float) -> float:
    # 0 is a shipped backoff; negative clamps to 0, garbage
    # reads the judged default (timeout-check-c).
    if type(value) in (int, float):
        backoff = judged_duration_number(value)
        if backoff is not None:
            return max(0.0, min(backoff, 86400.0))
    judged_default = judged_duration_number(default) \
        if type(default) in (int, float) else None
    if judged_default is None:
        return 0.0
    return max(0.0, min(judged_default, 86400.0))


def judged_port(value: Any) -> int:
    """Real TCP port or 0 (unknown). True is not port 1."""
    return int_in_range_or_default(value, 1, 65535, 0)


def judged_timeout(value: Any, default: float) -> float:
    return timeout_seconds_clamped(
        value, default, high=3600.0, low=0.1)


def judged_error_text(value: Any) -> Optional[str]:
    """Bounded plain error text; containers never repr-ride."""
    if isinstance(value, str) and value.strip():
        return value.strip()[:300]
    return None


def judged_address(value: Any) -> str:
    if isinstance(value, str) and value.strip() and len(value) <= 300:
        return value.strip()
    return ""


def judged_cancelled(event: Any) -> bool:
    """Cancel shape: None is not cancelled; a real is_set() bool
    decides; any other shape abandons the restart result
    (fail-closed, the respawned child stays up)."""
    if event is None:
        return False
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        is_set = getattr(event, "is_set", None)
    except Exception:  # noqa: BLE001 - property hook abandons
        return True
    if not callable(is_set):
        return True
    # True here means "treat as cancelled/abandon restart"
    # (fail-closed), not a success sentinel.
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        return is_set() is not False
    except Exception:  # noqa: BLE001 - unknown cancel state abandons
        return True


def clean_restart_status(status: Any) -> Optional[dict]:
    """Well-formed sidecar status snapshot or None.

    Every field the clean-fence reads must be its real shape;
    a string pid, ``emergency_stopped="false"`` or a container
    orphan row is not clean evidence.
    """
    if not type(status) is dict:
        return None
    state = status.get("state")
    pid = status.get("pid")
    stopped = status.get("emergency_stopped")
    orphans = status.get("orphaned_pids")
    failures = status.get("health_probe_failures")
    if not (isinstance(state, str) and state.strip() and len(state) <= 64):
        return None
    if pid is not None and (type(pid) is not int or pid <= 0):
        return None
    if not isinstance(stopped, bool):
        return None
    if type(orphans) not in (list, tuple) or any(
            type(p) is not int or p <= 0
            for p in orphans):
        return None
    if type(failures) is not int \
            or failures < 0:
        return None
    return status


_FAILED_STATES = ("failed", "stopped", "down", "error", "dead_letter")


def judged_state_label(value: Any) -> str:
    """Bounded single-token state label, else "unknown" (no repr)."""
    if isinstance(value, str):
        label = value.strip().lower()
        if label and len(label) <= 64 and all(
                ch.isalnum() or ch in "_-" for ch in label):
            return label
    return "unknown"


def judged_restart_count(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, 1000000)


def restart_outcome_ok(value: Any) -> bool:
    """Restart callable outcome: a real status dict without an
    explicit failure marker. "false"/None/garbage, ok=False,
    restarted=False or a failed/stopped/down state is NOT a
    successful restart (never fake restarted/ok)."""
    if not type(value) is dict:
        return False
    if value.get("ok") is False or value.get("restarted") is False:
        return False
    if judged_state_label(value.get("state")) in _FAILED_STATES:
        return False
    return True
