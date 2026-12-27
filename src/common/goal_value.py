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


def goal_error_text(error: Any) -> str:
    """Owner-visible failure reason: real message, secret-redacted.

    Class-name-only errors ("DelegationRejected") hide why a task
    failed (cycle/depth/cap) from the owner; raw text may carry
    secrets. Redact via the redaction authority, bound length,
    fall back to the type name when no safe text remains.
    """
    name = type(error).__name__ if isinstance(error, BaseException) else "Error"
    try:
        text = str(error) if isinstance(error, BaseException) else ""
    except Exception:
        text = ""
    if not text.strip():
        return name
    from src.common.redaction import redact_text
    cleaned = redact_text(text[:4000]).strip()
    return cleaned[:2000] if cleaned else name


def goal_count(value: Any) -> int:
    """True non-negative count, else 0 (never bool/str/NaN)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return min(value, 10 ** 9)


# ── goal-check-b 20261227: goal-notify contract + adapter ──
# Residual faces: dual-engine goal-notify envelope/build/unwrap/
# transport echoed container reprs (secrets included), crashed on
# unhashable method / bare params / non-mapping response, sidecar
# outcome or adapter entry, and the adapter rode container goal
# text / verdict counts into the user notification body with
# unbounded task/artifact facts into IPC.  Judgement delegates to
# failure_value; no second copy.

MAX_FACT_ITEMS = 1000
MAX_FACT_TEXT_CHARS = 256


def goal_space_or_none(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def goal_method_or_none(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def goal_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def goal_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "goal notify core refused"
    return parts


def goal_count_text(value: Any) -> str:
    """Verdict failed-count as bounded decimal text, else "0".

    Container/secret/garbage counts never repr into the body;
    a real int or decimal string (optional minus) passes bounded.
    """
    if isinstance(value, bool):
        return "0"
    if isinstance(value, int):
        return str(max(-10 ** 12, min(10 ** 12, value)))
    if isinstance(value, str):
        text = value.strip()
        digits = text[1:] if text.startswith("-") else text
        if digits.isdigit() and len(digits) <= 18:
            return text
    return "0"


def goal_entry_or_empty(value: Any) -> Dict[str, Any]:
    """Adapter entry row: real mapping only, else empty (fail closed)."""
    return value if isinstance(value, dict) else {}


# ── goal-check-c 20261227: owner snapshot + a3m goal faces ──
# Residual faces: owner _goals_snapshot crashed whole-table on a
# non-iterable tasks field, rode container goal/task/state/title/
# assignee reprs (secrets included) to the owner page, character-
# split bare-string assignees and was unbounded; a3m goal faces
# str()-ified container bot/goal/state ids (repr fake-matching in
# _find_bot), crashed on non-dict goal/bot rows and garbage limit,
# and rode container result + exception text into records/replies.

MAX_SNAPSHOT_GOALS = 1000
MAX_SNAPSHOT_TASKS = 1000
MAX_ASSIGNEES = 100


def goal_label(value: Any, max_chars: int = MAX_ID_CHARS) -> str:
    """Bounded single-line label, else "" (never a container repr)."""
    return judge_single_line(value, max_chars) or ""


def goal_title(value: Any, max_chars: int = 200) -> str:
    """Bounded goal title text, else "" (container never reprs)."""
    text = goal_text_or_none(value, MAX_DESCRIPTION_CHARS)
    return text[:max_chars] if text else ""


def goal_rows(value: Any, cap: int = MAX_SNAPSHOT_TASKS) -> List[Dict[str, Any]]:
    """Dict rows only, capped; bare/dict/scalar shapes read empty."""
    if not isinstance(value, (list, tuple)):
        return []
    return [row for row in value[:cap] if isinstance(row, dict)]


def goal_assignees(task: Any) -> List[str]:
    """Judged assignee labels: bare string is ONE name, deduped."""
    if not isinstance(task, dict):
        return []
    names: List[str] = []
    single = goal_label(task.get("assigned_employee"))
    if single:
        names.append(single)
    raw = task.get("assigned_employees")
    items: List[Any] = [raw] if isinstance(raw, str) else (
        list(raw) if isinstance(raw, (list, tuple, set)) else [])
    for item in items[:MAX_ASSIGNEES]:
        judged = goal_label(item)
        if judged and judged not in names:
            names.append(judged)
    return sorted(names[:MAX_ASSIGNEES])


def goal_limit(value: Any, default: int = 5, cap: int = 100) -> int:
    """True-int limit clamped 0..cap; garbage reads the default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(0, min(cap, value))
