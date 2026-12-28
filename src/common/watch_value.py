"""Watchdog/monitor shape judgement sole authority (watch-check).

MemoryWatchdog / DiskPressureMonitor residual surfaces took caller
and tampered-state shapes straight into arithmetic, status dicts
(frontend health) and degraded/restart decisions: container
probe_dir crashed construction, NaN/string interval rode into the
probe loop, string confirm crashed, non-callable probe_fn read as
probe failure and flipped degraded, _degraded="false" read
degraded, _restarted="false" blocked restart forever, string
streaks/counters crashed check_once, container last_probe_error /
last_action rode into status. Interval judgement delegates
interval_value; bytes judgement delegates memory_value.
"""

from __future__ import annotations
import math
from pathlib import Path
from typing import Any, Optional
from src.common.interval_value import interval_seconds_or_default
from src.common.memory_value import judged_bytes

__all__ = [
    "judged_action",
    "judged_confirm",
    "judged_count",
    "judged_error_text",
    "judged_flag_true",
    "WATCHDOG_LEASE_MAX_EPOCH",
    "judged_interval_s",
    "judged_parent_pid",
    "judged_min_free",
    "judged_threshold",
    "judged_ts_or_none",
    "judged_watch_dir",
    "judged_watch_space",
    "judged_watch_method",
    "judged_watch_params",
    "watch_error_parts",
]
_ACTIONS = {
    "ok",
    "warn",
    "flush",
    "flush-cooldown",
    "restart",
    "restart-confirming",
    "restart-pending",
}


def judged_flag_true(value: Any) -> bool:
    return value is True


def judged_confirm(value: Any, default: int) -> int:
    if type(value) is not int:
        return default
    return min(1000, max(1, value))


def judged_count(value: Any) -> int:
    if type(value) is not int:
        return 0
    return min(1000000, max(0, value))


def judged_min_free(value: Any) -> int:
    if type(value) not in (int, float):
        return 0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0
    return min(int(number), 1 << 62)


def judged_interval_s(value: Any, default: float) -> float:
    return interval_seconds_or_default(value, default, low=0.05)


def judged_threshold(value: Any, default: int) -> int:
    return judged_bytes(value, default)


def judged_watch_dir(value: Any, default: Path) -> Path:
    if type(value) is str:
        text = value.strip()
    elif type(value) is Path:
        text = str(value).strip()
    else:
        return default
    if not text or len(text) > 4096 or _unsafe_text(text):
        return default
    return Path(text)


def _unsafe_text(text: str) -> bool:
    import unicodedata
    if any(ord(ch) < 32 or unicodedata.category(ch) in ("Cf", "Cs")
           for ch in text):
        return True
    from src.common.audit_value import _split_secret
    from src.common.redaction import contains_secret
    return _split_secret(text) or contains_secret(text)


def judged_error_text(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 10000:
        return None
    text = value.strip()
    if not text or _unsafe_text(text):
        return None
    return text[:500]


def judged_ts_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    number = float(value)
    # 2100-01-01 cap: beyond is tampered, never a real probe ts.
    return number if math.isfinite(number) \
        and 0 <= number <= 4102444800.0 else None


def judged_action(value: Any) -> str:
    return value if type(value) is str and value in _ACTIONS else "ok"


# ── watchdog-check 20261227: residual watchdog surfaces ──
# Dispatch watchdog_scan tampered lease rows (text/inf/astronomical
# lease_expires_at) never matched ``lease_expires_at < now`` in
# SQLite type ordering, pinning a live claim slot forever; expired
# entries echoed tampered repr rows into the return/audit.
# parent_watch took garbage pid (bool=True watched pid 1, negative/
# string/container crashed the watch thread) and a non-callable
# on_exit crashed instead of stopping the server.

#: A real claim lease is heartbeat + at most one day; anything past
#: 2100-01-01 is a tampered row, never a live lease.
WATCHDOG_LEASE_MAX_EPOCH = 4102444800.0


def judged_parent_pid(value: Any) -> Optional[int]:
    """Parent pid: real int in [1, 2**31-1], else None (no watch)."""
    if type(value) is not int:
        return None
    return value if 1 <= value <= 2147483647 else None


# ── watch-check-b 20261227: dual watch/monitor contracts ──
# Competitor-watch + opinion-monitor judgement contracts took
# tampered shapes straight through: container space repr (secret
# included) into the IPC envelope, astronomical space accepted,
# unhashable method crashed build, unknown method echoed, bare
# params crashed, secret-named params rode into IPC, non-mapping
# response crashed unwrap, container error repr echoed, refusal
# params secret rode, transport/sidecar exception text echoed,
# garbage sidecar envelope crashed/rode, non-mapping outcome
# crashed. Judgement delegates failure_value (no second copy);
# boolean fact flags (has_password / refuse_credentials) are
# facts, not secrets, and survive params cleaning.

def judged_watch_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_watch_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_watch_params(value: Any) -> Optional[dict]:
    from collections.abc import Mapping

    from src.common.failure_value import failure_params_or_none
    cleaned = failure_params_or_none(value)
    if cleaned is None:
        return None
    if isinstance(value, Mapping):
        for key, item in value.items():
            if isinstance(key, str) and isinstance(item, bool) \
                    and key not in cleaned:
                cleaned[key] = item
    return cleaned


def watch_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    # refusal params get the same boolean-fact preservation
    if isinstance(error, dict):
        judged = judged_watch_params(error.get("params"))
        if judged is not None:
            parts["params"] = judged
    return parts
