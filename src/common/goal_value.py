"""Goal/task-graph shape judgement sole authority (goal-check).

Goal definitions, decomposed task rows, persisted planner state and
agent-goal entry shapes read caller/LLM/stock shapes: a container goal
id/description rode verbatim (secret repr included), a bare-string
``depends_on`` character-split on load, ``enable_observability=
"false"`` enabled observability, decomposition accepted unbounded
duplicate/garbage task rows, provider exception text rode into the
raised error, save_state persisted secret metadata and NaN, and one
bogus stock status crashed the whole load.  Single-line text
delegates to ``profile_value``, nested metadata/result cleaning to
``log_value.judged_jsonable``, flags to ``restart_value``; this
module only judges goal shapes.  Write faces refuse garbage ids/
descriptions (``None`` -> caller raises), read faces fail closed --
never str()-ified, never character-split.
"""
from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional

from src.common.log_value import judged_jsonable
from src.common.profile_value import judge_single_line
from src.common.restart_value import judged_flag

MAX_ID_CHARS = 256
MAX_DESCRIPTION_CHARS = 20000
MAX_TYPE_CHARS = 128
MAX_DEPS = 200
GOAL_PRIORITIES = ("low", "medium", "high", "critical")
GOAL_STATUSES = ("pending", "decomposing", "decomposed", "executing",
                 "completed", "partial", "failed")
TASK_STATUSES = ("pending", "ready", "running", "completed",
                 "failed", "skipped")


def goal_id_or_none(value: Any) -> Optional[str]:
    """Judged goal/task id: bounded single-line text, or None."""
    judged = judge_single_line(value, MAX_ID_CHARS)
    return judged or None


def goal_text_or_none(value: Any,
                      max_chars: int = MAX_DESCRIPTION_CHARS) -> Optional[str]:
    """Judged bounded text (multiline allowed, controls refused)."""
    if not isinstance(value, str) or len(value) > max_chars:
        return None
    if any(ord(c) < 0x20 and c not in "\n\t" or ord(c) == 0x7F
           for c in value):
        return None
    return value


def goal_priority(value: Any) -> str:
    """Exact priority word, else the safe default."""
    return value if value in GOAL_PRIORITIES else "medium"


def goal_status_name(value: Any) -> str:
    """Exact goal status word (enum value or text), else pending."""
    name = getattr(value, "value", value)
    return name if name in GOAL_STATUSES else "pending"


def task_status_name(value: Any) -> str:
    """Exact task status word (enum value or text), else pending."""
    name = getattr(value, "value", value)
    return name if name in TASK_STATUSES else "pending"


def task_type_name(value: Any) -> str:
    judged = judge_single_line(value, MAX_TYPE_CHARS)
    return judged or "general"


def depends_on_list(value: Any) -> List[str]:
    """Dependency ids: valid entries only, deduped, bounded.

    A bare string is ONE dependency, never its characters.
    """
    if value is None:
        return []
    if isinstance(value, str):
        items: List[Any] = [value]
    elif isinstance(value, (list, tuple, set)):
        items = list(value)
    else:
        return []
    out: List[str] = []
    for item in items[:MAX_DEPS]:
        judged = goal_id_or_none(item)
        if judged and judged not in out:
            out.append(judged)
    return out


def task_priority(value: Any) -> int:
    """True int priority clamped to the documented 0..10."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(10, value))


def goal_metadata(value: Any) -> Dict[str, Any]:
    """Metadata dict cleaned of secret keys / NaN / containers."""
    if not isinstance(value, dict):
        return {}
    cleaned = judged_jsonable(value)
    return cleaned if isinstance(cleaned, dict) else {}


def goal_result(value: Any) -> Any:
    """Persistable result: bounded JSON-safe copy, secrets dropped."""
    return judged_jsonable(value)


def goal_epoch(value: Any, *, default_now: bool = True) -> Optional[float]:
    """Finite epoch seconds, else now (or None when optional)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return time.time() if default_now else None
    epoch = float(value)
    if not math.isfinite(epoch) or epoch < 0 or epoch > 4102444800:
        return time.time() if default_now else None
    return epoch


def goal_flag(value: Any) -> bool:
    """Only a real True enables (``"false"`` never does)."""
    return judged_flag(value)


def goal_count(value: Any) -> int:
    """True non-negative count, else 0 (never bool/str/NaN)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(value, 10 ** 9)
