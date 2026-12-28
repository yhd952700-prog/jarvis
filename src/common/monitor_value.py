"""Monitor shape sole authority (monitor-check 20261226).

Covers residual monitor surfaces not judged by observability /
metrics / tracing / latency / sla checks: ``src.ai.opinion_monitor``
(space identity, stored watch rules, surge counts, entry evidence)
and ``src.mlops.monitoring`` (drift statistics, baseline samples,
drift/alert result shapes, anomaly/alert reads), plus (续批 b
20261227) ``src.health.health_check`` (check/result/aggregate/
registry/history shapes). Text/finite/count
judgements delegate to ``latency_value``; detail/metadata maps
delegate to ``tracing_value.attributes`` (sensitive values redacted,
containers never repr). TS opinion judgement (space gate, rule
truncation counts, sentiment, surge verdict) is untouched: this
module only judges the Python probe/entry shapes feeding it.
Garbage is fail-closed or neutral, never str()-ified into a space
identity, a baseline, or an alert. Judgement only.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from . import latency_value as _lv
from .tracing_value import attributes as _attributes

MAX_KEYWORD = 200
MAX_SAMPLES = 100000


def clean_text_or_none(value: Any, limit: int = 256) -> Optional[str]:
    """Real bounded single-line text only; container/surrogate/
    control garbage is None, never repr."""
    if not isinstance(value, str):
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    cleaned = "".join(
        ch if ch.isprintable() else " " for ch in value).strip()
    return cleaned[:limit] or None


def text(value: Any, default: str = "") -> str:
    return clean_text_or_none(value) or default


def keyword(value: Any) -> Optional[str]:
    return clean_text_or_none(value, MAX_KEYWORD)


def finite_or_none(value: Any) -> Optional[float]:
    return _lv.finite_or_none(value)


def finite_or(value: Any, default: float = 0.0) -> float:
    return _lv.finite_or(value, default)


def count(value: Any) -> int:
    return _lv.count(value)


def samples(value: Any) -> list:
    """Finite real samples only; bare string/container/bool/NaN
    entries are no observation, never char-split or poison."""
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _lv.finite_or_none(item)
        if judged is not None:
            out.append(judged)
    return out


def nonneg_samples(value: Any) -> Optional[list]:
    """Count samples: every entry must be a finite non-negative
    real number, else the whole input is garbage (None)."""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _lv.finite_or_none(item)
        if judged is None or judged < 0:
            return None
        out.append(judged)
    return out


def surge_count_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 10 ** 12 else None


def surge_factor_or_none(value: Any) -> Optional[float]:
    judged = _lv.finite_or_none(value)
    if judged is None or judged <= 0:
        return None
    return judged


def details(value: Any) -> dict:
    return _attributes(value)


def enum_or(value: Any, enum_cls: Any, default: Any) -> Any:
    """Enum member or its exact value only; garbage reads default,
    a truthy string like "false" never poses as a severity."""
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        for member in enum_cls:
            if member.value == value:
                return member
    return default


def ratio_or_none(value: Any) -> Optional[float]:
    judged = _lv.finite_or_none(value)
    if judged is None:
        return None
    return min(max(judged, 0.0), 1.0)


def threshold_or(value: Any, default: float) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0 or not math.isfinite(judged):
        return default
    return judged


# --- health monitoring shapes (monitor-check 续批 b 20261227) ---
# src.health.health_check residual surface: check/result/aggregate/
# registry shapes. Same sole authority; garbage is fail-closed or
# neutral, never str()-ified into a name/message, never a crash.

MAX_HISTORY = 10000


def health_name(value: Any) -> str:
    return clean_text_or_none(value) or "unknown"


def health_message(value: Any) -> str:
    return clean_text_or_none(value, 2048) or ""


def judged_bool(value: Any, default: bool) -> bool:
    """Real bool only; garbage (incl. "false") reads the default."""
    return value if isinstance(value, bool) else default


def health_timeout(value: Any, default: float = 5.0) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged <= 0:
        return default
    return min(judged, 3600.0)


def nonneg_finite(value: Any) -> float:
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0:
        return 0.0
    return judged


def history_size(value: Any, default: int = 100) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if value < 0:
        return default
    return min(value, MAX_HISTORY)


def limit_or(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if value < 0:
        return default
    return min(value, MAX_HISTORY)


# --- bot-patrol monitoring shapes (monitor-check 续批 c 20261227) ---
# src.ai.bot_patrol residual surface: assess/goal verdicts, goal
# watch counts, tampered patrol state, run report. TS judgement
# core untouched; only Python entry/outcome shapes judged here.

MAX_EPOCH = 4102444800.0  # 2100-01-01
MAX_STALL_SECONDS = 31 * 86400.0
PUMP_VERDICTS = ("protected", "terminal", "ok", "stalled")
GOAL_VERDICTS = ("terminal", "overdue", "stalled", "ok")


def patrol_id(value: Any) -> str:
    """One identity: fullwidth/shadow spellings fold (NFKC) to the
    same bot/goal id, never a second patrol subject."""
    import unicodedata

    if type(value) is not str:
        return ""
    return clean_text_or_none(
        unicodedata.normalize("NFKC", value), 256) or ""


MAX_TRIED_REPORTS = 100


def judged_tried_reports(value: Any) -> list:
    """Bounded stuck-report rows: exact list of exact dicts, capped;
    each row's tried list capped and text-bounded so one pump can
    never flood a patrol round with anomaly notifications."""
    if type(value) is not list:
        return []
    out = []
    for note in value[:MAX_TRIED_REPORTS]:
        if type(note) is not dict:
            continue
        tried = note.get("tried")
        rows = []
        if type(tried) is list:
            for item in tried[:20]:
                judged = clean_text_or_none(item, 256)
                if judged:
                    rows.append(judged)
        out.append({"item_id": patrol_id(note.get("item_id")),
                    "tried": rows})
    return out


def judged_pump_items(value: Any) -> list:
    """Pump registry rows without running subclass hooks: exact dict
    only, shadow-duplicate bot ids deduped to one subject (first
    wins), empty ids dropped, sorted by judged id."""
    if type(value) is not dict:
        return []
    seen = set()
    out = []
    for bot_id, pump in list(dict.items(value))[:MAX_SAMPLES]:
        judged = patrol_id(bot_id)
        if not judged or judged in seen:
            continue
        seen.add(judged)
        out.append((judged, pump))
    return sorted(out, key=lambda kv: kv[0])


def patrol_reason(value: Any) -> str:
    return clean_text_or_none(value, 512) or ""


def patrol_verdict(value: Any, allowed: tuple) -> str:
    """Whitelisted verdict text only; garbage reads "" (never a
    fabricated ok/stalled, never a container repr)."""
    judged = clean_text_or_none(value, 64)
    return judged if judged in allowed else ""


def patrol_epoch_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0 or judged > MAX_EPOCH:
        return None
    return judged


def patrol_now_or_raise(value: Any) -> float:
    judged = patrol_epoch_or_none(value)
    if judged is None:
        raise ValueError("patrol clock must be a finite epoch")
    return judged


def patrol_stall_seconds(value: Any, default: float) -> float:
    if isinstance(value, bool):
        raise ValueError("stall_seconds must be a finite duration")
    judged = _lv.finite_or_none(value)
    if judged is None or judged < 0:
        raise ValueError("stall_seconds must be a finite duration")
    return min(judged, MAX_STALL_SECONDS)


def patrol_snapshot(value: Any) -> Optional[str]:
    return clean_text_or_none(value, 64)


def patrol_goals(value: Any) -> list:
    """Goal rows: list/tuple of dicts, or a dict ledger's dict
    values; a bare string is never char-split into goals."""
    if isinstance(value, dict):
        rows = list(value.values())
    elif isinstance(value, (list, tuple)):
        rows = list(value)
    else:
        return []
    return [row for row in rows[:MAX_SAMPLES] if isinstance(row, dict)]


def clean_patrol_state(value: Any) -> dict:
    """Tampered patrol state read-cleaned: bots map of judged rows
    only (snapshot/snapshot_since/restarts/escalated_window);
    garbage rows read empty, secrets never ride, stock file is
    not rewritten here."""
    from .restart_value import (
        judged_escalated_window,
        judged_restart_times,
    )

    if not isinstance(value, dict):
        return {"bots": {}}
    bots = value.get("bots")
    if not isinstance(bots, dict):
        return {"bots": {}}
    out = {}
    for bot_id, row in list(bots.items())[:MAX_SAMPLES]:
        judged_id = patrol_id(bot_id)
        if not judged_id:
            continue
        if not isinstance(row, dict):
            out[judged_id] = {}
            continue
        clean = {}
        snapshot = patrol_snapshot(row.get("snapshot"))
        if snapshot is not None:
            clean["snapshot"] = snapshot
        since = patrol_epoch_or_none(row.get("snapshot_since"))
        if since is not None:
            clean["snapshot_since"] = since
        restarts = judged_restart_times(row.get("restarts"))
        if restarts:
            clean["restarts"] = restarts
        window = judged_escalated_window(row.get("escalated_window"))
        if window is not None:
            clean["escalated_window"] = window
        out[judged_id] = clean
    return {"bots": out}


# --- content-patrol contract shapes (patrol-check 20261227) ---
# src.dual_engine.content_patrol residual surface: envelope/build/
# unwrap/client/sidecar/judge. Same sole patrol authority; shape
# judgement delegates to failure_value, no second copy.

def judged_patrol_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_patrol_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_patrol_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def patrol_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "content patrol core refused"
    return parts
