"""Resource-pressure shape judgement sole authority (pressure-check-c).

Residual pressure consumers read tampered/shadow shapes fail-open:
a future cache stamp pinned a fabricated ``normal`` forever,
garbage activity/cache stamps crashed pressure()'s never-throw
contract, shadow spellings of ``strained`` (case/fullwidth/
invisible) read ``normal`` in the resident pump so heavy work ran
full-speed under strain, a raising/non-callable steward read
``normal``, evil str/dict hooks forged levels/decisions, an
out-of-range sample with a secret/bidi source echoed into the
status reason, and a garbage/secret activity-file path crashed
or rode.  Judgement here only; text safety delegates watch_value,
the level/decision verdicts stay canonical exact strings.
Garbage fails closed (strained/defer), matching the resource
core-unavailable contract; a *missing* steward module remains
the caller's documented normal, judged shapes never fabricate it.
"""

from __future__ import annotations

import math
import unicodedata
from pathlib import Path
from typing import Any, Optional

__all__ = [
    "PRESSURE_LEVELS",
    "judged_steward_space",
    "judged_steward_method",
    "judged_steward_params",
    "steward_error_parts",
    "judged_activity_path",
    "judged_cache_fresh",
    "judged_heavy",
    "judged_pressure_decision",
    "judged_pressure_level",
    "judged_pressure_result",
    "judged_sample_pct",
    "judged_stamp_or_none",
]

PRESSURE_LEVELS = ("normal", "busy", "strained")
_DECISIONS = ("run", "slow", "defer")


def _fold_word(value: Any) -> Optional[str]:
    """Canonical shadow-folded word, or None when not a short word."""
    if type(value) is not str or len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value).strip().casefold()
    text = "".join(ch for ch in text
                   if unicodedata.category(ch) not in ("Cf", "Cc"))
    return text or None


def judged_pressure_level(value: Any, default: str = "strained") -> str:
    """Exact level; shadow spellings fold, garbage fails closed."""
    word = _fold_word(value)
    return word if word in PRESSURE_LEVELS else default


def judged_pressure_decision(value: Any,
                             default: str = "defer") -> str:
    word = _fold_word(value)
    return word if word in _DECISIONS else default


def judged_sample_pct(value: Any) -> Optional[float]:
    """CPU/memory percent: exact finite number in [0, 100]."""
    if type(value) not in (int, float):
        return None
    # steward-check: a giant int crashed float() (tampered cache
    # broke pressure()'s never-throw); range-check before convert.
    if type(value) is int and not 0 <= value <= 100:
        return None
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 100.0:
        return None
    return number + 0.0  # -0.0 reads 0.0


def judged_stamp_or_none(value: Any) -> Optional[float]:
    """Epoch/monotonic stamp: exact finite non-negative number."""
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= 10**15:
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def judged_cache_fresh(cache_at: Any, now: Any, ttl: Any) -> bool:
    """Cache is fresh only inside [now-ttl, now]; a future or
    garbage stamp (tampered state) is never fresh, and a tampered
    huge TTL cannot pin a result."""
    at = judged_stamp_or_none(cache_at)
    moment = judged_stamp_or_none(now)
    window = judged_stamp_or_none(ttl)
    if at is None or moment is None:
        return False
    if window is None:
        window = 3.0
    elif window <= 0:
        # steward-check: TTL 0 disables the cache (tests/ops);
        # reading it as 3s pinned a stale owner/level verdict.
        return False
    window = min(window, 60.0)
    return 0.0 <= moment - at < window


def judged_pressure_result(value: Any) -> dict:
    """Canonical pressure dict; extra/secret keys never ride."""
    from src.common.watch_value import judged_error_text

    if type(value) is not dict:
        return {"level": "strained", "cpu_pct": None, "mem_pct": None,
                "owner_active": False,
                "reason": "pressure result unavailable; failing closed"}
    reason = judged_error_text(value.get("reason"))
    return {
        "level": judged_pressure_level(value.get("level")),
        "cpu_pct": judged_sample_pct(value.get("cpu_pct")),
        "mem_pct": judged_sample_pct(value.get("mem_pct")),
        "owner_active": value.get("owner_active") is True,
        "reason": reason or "pressure result judged",
    }


def judged_activity_path(value: Any) -> Optional[Path]:
    """Owner-activity file: judged path text or None (never crash,
    secret/bidi/Windows-alias segments refused via watch_value)."""
    if value is None:
        return None
    from src.common.watch_value import judged_marker_path

    text = judged_marker_path(value)
    return Path(text) if text else None


def judged_heavy(value: Any) -> bool:
    """Heavy-work flag: exact True or the weight word ``heavy``
    (shadow spellings fold); ``"false"``/``1`` never defer light
    work and a shadow heavy never runs under busy pressure."""
    return value is True or _fold_word(value) == "heavy"


def judged_steward_space(value: Any) -> Optional[str]:
    """Envelope Space; evil/secret/shadow shapes read None
    (steward-check: they rode IPC verbatim)."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_steward_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_steward_params(value: Any) -> Optional[dict]:
    """Exact bounded mapping params; evil hooks/secret keys and
    unbounded tables never cross IPC."""
    from src.common.failure_value import failure_params_or_none
    # Steward facts are small typed numbers/words: strict, so an
    # oversize/secret fact fails closed instead of truncating.
    return failure_params_or_none(value, max_items=64, strict=True)


def steward_error_parts(error: Any) -> dict:
    """Judged error envelope; secret/garbage text never echoes."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts = {**parts, "message": "resource steward core refused"}
    return parts
