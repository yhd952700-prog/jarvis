"""排程残留面形状判定唯一权威（scheduler-check 2026-12-27）。

工作流调度器 / 托管宿主 / 租约预检共用：拍间隔与停机超时
有限有界、启用旗标只认真 True（存量 1 同 workflow 口径）、
根路径真路径、事件过滤只认标量。垃圾读默认/空/不匹配，
绝不让 "false" 启动线程或触发已停用流程、Inf 间隔睡死、
容器 repr 冒充过滤值。原语委托 supervisor/workflow/worker
判定，不另立一套。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from src.common.supervisor_value import clean_path, clean_seconds
from src.common.workflow_value import (
    workflow_bool_or_none,
    workflow_label_or_none,
    workflow_text_or_none,
)

MAX_TICK_INTERVAL = 3600.0
MAX_STOP_TIMEOUT = 3600.0
MAX_SUBSCRIPTIONS = 1000


# --- schedule-check-f: residual exact/secret/bounded shapes ---
# Garbage defaults/caps/bounds crashed or rode verbatim, giant
# ints crashed float(), secret/invisible text rode presentation.

def _finite_number(value: Any) -> Optional[float]:
    if type(value) is int:
        if value.bit_length() > 63:
            return None
        return float(value)
    if type(value) is float and value == value \
            and value not in (float("inf"), float("-inf")):
        return value
    return None


def _judged_cap(value: Any, fallback: int, maximum: int) -> int:
    if type(value) is not int:
        return fallback
    return min(maximum, value) if value > 0 else 0


def _secret_shaped(text: str) -> bool:
    from src.common.session_value import secret_shaped_text

    return secret_shaped_text(text)


def _is_invisible(ch: str) -> bool:
    import unicodedata

    if ch in ("\u200c", "\u200d"):  # ZWNJ/ZWJ legitimate in names
        return False
    return unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp") \
        or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0d" \
        or "\U000e0100" <= ch <= "\U000e01ef" \
        or "\U000e0000" <= ch <= "\U000e007f"


def _clean_display(text: str, limit: int) -> str:
    """Bounded display text: secret-shaped reads empty,
    invisible format chars stripped, window before scan."""
    window = text[:limit + 1024]
    if _secret_shaped(window):
        return ""
    cleaned = "".join(ch for ch in window if not _is_invisible(ch))
    return cleaned.strip()[:limit]


def _judged_default_seconds(default: Any, maximum: float) -> float:
    judged = clean_seconds(
        default, minimum=0.0, exclusive_minimum=True,
        maximum=maximum)
    return 5.0 if judged is None else judged


def tick_interval(value: Any, default: float = 5.0) -> float:
    """调度拍间隔：有限正数封顶、最小 1 秒；垃圾回判定默认。"""
    judged = clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_TICK_INTERVAL)
    if judged is None:
        return max(1.0, _judged_default_seconds(
            default, MAX_TICK_INTERVAL))
    return max(1.0, judged)


def stop_timeout(value: Any, default: float = 5.0) -> float:
    """停机等待上限：有限正数封顶；Inf/垃圾回判定默认。"""
    judged = clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_STOP_TIMEOUT)
    if judged is None:
        return _judged_default_seconds(default, MAX_STOP_TIMEOUT)
    return judged


def root_path(value: Any) -> Optional[Path]:
    """实例根：None 读 None（调用方走默认）；垃圾读 None 供拒绝。"""
    if value is None:
        return None
    return clean_path(value)


def enabled_flag(value: Any) -> bool:
    """启用只认真 True/1；"false" 绝不读成开。"""
    return workflow_bool_or_none(value) is True


def label_or_empty(value: Any) -> str:
    """身份/键/事件名：有界单行真文本，垃圾读空。"""
    return workflow_label_or_none(value) or ""


def filter_matches(config: Any, payload: Any) -> bool:
    """事件过滤：config/payload/filters 必须 exact dict；
    过滤值只认 exact 标量，secret 形期望/实际不匹配。

    无 filters 照旧全匹配；evil 子类钩子永不跑，容器/secret
    repr 冒充不了过滤值。
    """
    if type(config) is not dict or type(payload) is not dict:
        return False
    filters = dict.get(config, "filters")
    if type(filters) is not dict or not filters:
        return True
    if len(filters) > 64:
        return False
    from src.common.redaction import contains_secret

    for key, expected in dict.items(filters):
        if type(key) is not str or not key or len(key) > 256 \
                or contains_secret(key) or _secret_shaped(key) \
                or any(_is_invisible(ch) for ch in key):
            return False
        actual = dict.get(payload, key)
        for value in (expected, actual):
            if type(value) not in (str, int, float, bool):
                return False
            if type(value) is int and value.bit_length() > 63:
                return False
            if type(value) is float and _finite_number(value) is None:
                return False
            if type(value) is str and (
                    len(value) > 4096 or contains_secret(value)
                    or _secret_shaped(value)):
                return False
        if str(actual) != str(expected):
            return False
    return True


# --- scheduler-check-b: job row / list / gateway presentation ---

MAX_JOB_ATTEMPTS = 1_000_000
MAX_JOB_LIMIT = 500
MAX_JOB_TIMEOUT = 366 * 86400.0


def count_or_zero(value: Any, cap: int = MAX_JOB_ATTEMPTS) -> int:
    """True bounded count; bool/text/container/negative read 0,
    garbage cap reads the judged fallback cap, never crashes."""
    if type(value) is not int:
        return 0
    judged_cap = _judged_cap(cap, MAX_JOB_ATTEMPTS, 10 ** 12)
    return min(judged_cap, value) if value > 0 else 0


def job_limit(value: Any, default: int = 100) -> int:
    """List limit: garbage/negative read judged default (never
    sqlite LIMIT -1 = all rows), huge capped."""
    judged_default = min(MAX_JOB_LIMIT, default) \
        if type(default) is int and default >= 1 else 100
    if type(value) is not int or value <= 0:
        return judged_default
    return min(MAX_JOB_LIMIT, value)


def job_status_or_none(value: Any, statuses: Any) -> Optional[str]:
    if value is None:
        return None
    if type(value) is str and type(statuses) in (list, tuple) \
            and any(type(item) is str and item == value
                    for item in statuses[:64]):
        return value
    return None


MAX_JOB_JSON_CHARS = 1024 * 1024


def _strict_json(value: Any) -> Any:
    """Stored JSON text: exact str, bounded, duplicate-key /
    NaN rejected (strict authority); garbage reads None."""
    if type(value) is not str or len(value) > MAX_JOB_JSON_CHARS:
        return None
    from src.common.atomic_value import strict_json_loads

    ok, parsed = strict_json_loads(value)
    return parsed if ok else None


def _json_obj_or_empty(value: Any) -> dict:
    from src.common.export_value import clean_export_value

    parsed = _strict_json(value) if type(value) is str else value
    if type(parsed) is not dict:
        return {}
    judged = clean_export_value(parsed)
    return judged if type(judged) is dict else {}


def _json_value_or_none(value: Any) -> Any:
    from src.common.export_value import clean_export_value

    if value is None or (type(value) is str and value == ""):
        return None
    parsed = _strict_json(value) if type(value) is str else value
    if parsed is None:
        return None
    return clean_export_value(parsed)


def _text_or_none(value: Any) -> Optional[str]:
    judged = label_or_empty(value)
    return judged or None


def _audit_text_or_none(value: Any) -> Optional[str]:
    text = workflow_text_or_none(value)
    if not text or _secret_shaped(text[:8192]):
        return None
    cleaned = "".join(
        ch for ch in text if ch in ("\n", "\t")
        or not _is_invisible(ch))
    return cleaned or None


def job_fields_or_none(row: Any) -> Optional[dict]:
    """Stored local_jobs row -> judged presentation dict (no
    priority keys; caller adds them). Bad id/short row reads
    None so list skips it instead of one bad row poisoning
    the whole table; payload/result bad JSON read empty/None,
    secret-named keys never ride to the gateway."""
    from src.common.cancel_value import job_id_or_none

    if type(row) not in (list, tuple) or len(row) < 18:
        return None
    job_id = job_id_or_none(row[0])
    if job_id is None:
        return None
    timeout = clean_seconds(
        row[14], minimum=0.0, exclusive_minimum=True,
        maximum=MAX_JOB_TIMEOUT) if row[14] is not None else None
    return {
        "id": job_id,
        "job_key": label_or_empty(row[1]),
        "job_name": label_or_empty(row[2]),
        "payload": _json_obj_or_empty(row[3]),
        "status": label_or_empty(row[4]),
        "run_at": label_or_empty(row[5]),
        "attempts": count_or_zero(row[6]),
        "max_attempts": count_or_zero(row[7]),
        "last_error": _audit_text_or_none(row[8]),
        "result": _json_value_or_none(row[9]),
        "created_at": label_or_empty(row[10]),
        "completed_at": _text_or_none(row[11]),
        "dead_lettered_at": _text_or_none(row[12]),
        "concurrency_key": _text_or_none(row[13]),
        "timeout_seconds": timeout,
        "reentrant": enabled_flag(row[15]),
        "space_id": _text_or_none(row[16]),
    }


def stats_dict(value: Any) -> dict:
    """by_status presentation: exact dict, label keys,
    bounded counts; evil hooks never run, huge dicts isliced."""
    if type(value) is not dict:
        return {}
    from itertools import islice

    from src.common.redaction import _is_secret_key

    out = {}
    for key, count in islice(dict.items(value), 64):
        label = label_or_empty(key)
        if label and label not in out and not _is_secret_key(label):
            out[label] = count_or_zero(count, cap=10 ** 9)
    return out


def name_list(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    out = []
    seen = set()
    for item in value[:1000]:
        label = label_or_empty(item)
        if label and label not in seen:
            seen.add(label)
            out.append(label)
    return out


def payload_text_or_empty(value: Any) -> str:
    """Stored payload text for redrive copy: judged dict,
    secret keys dropped, re-serialized; garbage reads {}."""
    import json

    return json.dumps(_json_obj_or_empty(value),
                      ensure_ascii=False, sort_keys=True)


# --- schedule-check-b: dual-engine schedule contract shapes ---
# Envelope/build/unwrap judgement delegates to failure_value
# (existing sole authority); no second copy here. Garbage
# fails closed neutral, container repr never rides IPC.

def judged_schedule_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_schedule_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_schedule_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def schedule_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        judged = _clean_display(fallback, 200) \
            if type(fallback) is str else ""
        parts["message"] = judged or "schedule core refused"
    return parts


# --- schedule-check-c: office/intel/natural caller shapes ---
# Garbage numeric/event/label/datetime shapes fail closed
# neutral; container repr never rides results or errors.

MAX_BUFFER_MINUTES = 10080.0
MAX_DURATION_MINUTES = 525600.0
MAX_SLOT_LIMIT = 1000
MAX_EVENTS = 10000


def minutes_or_none(value: Any, *, maximum: float,
                    allow_zero: bool) -> Optional[float]:
    """Minutes: real finite int/float in bounds; bool/str/
    NaN/Inf/container/huge and garbage maximum read None."""
    judged = _finite_number(value)
    judged_max = _finite_number(maximum)
    if judged is None or judged_max is None or judged_max <= 0 \
            or judged_max > MAX_DURATION_MINUTES:
        return None
    if judged < 0 or judged > judged_max:
        return None
    if judged == 0 and not allow_zero:
        return None
    return judged


def slot_limit_or_none(value: Any) -> Optional[int]:
    if type(value) is not int or not 1 <= value <= MAX_SLOT_LIMIT:
        return None
    return value


def events_or_none(value: Any) -> Optional[list]:
    """Events: list/tuple only (bare str/dict never iterates
    into phantom events), bounded."""
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > MAX_EVENTS:
        return None
    return list(value)


def event_title_or_empty(value: Any) -> str:
    if type(value) is not str:
        return ""
    return _clean_display(value, 500)


def event_id_or_none(value: Any) -> Any:
    if type(value) is str:
        label = label_or_empty(value)
        return label[:200] if label else None
    if type(value) is int and 0 < value <= 10 ** 18:
        return value
    return None


def datetime_or_none(value: Any) -> Any:
    from datetime import datetime

    return value if type(value) is datetime else None


def job_id_or_none(value: Any) -> Any:
    return event_id_or_none(value)


def callable_attr_or_none(obj: Any, name: str) -> Any:
    try:
        attr = getattr(obj, name, None)
    except Exception:  # noqa: BLE001 - judged shape
        return None
    return attr if callable(attr) else None


# --- schedule-check-d: gateway presentation / followup due / retry ---
# Fake-alive flags, container repr, secret keys, garbage due
# epochs and unbounded retry params fail closed neutral.

MAX_PRESENTATION_TEXT = 500
MAX_DUE_EPOCH = 4102444800.0  # 2100-01-01 UTC
MAX_RETRY_BUDGET = 3600.0
MAX_RETRY_PAUSE = 300.0


def presentation_text(value: Any, limit: int = MAX_PRESENTATION_TEXT) -> str:
    """Exact bounded display text; secret-shaped reads empty,
    invisible stripped, garbage limit reads the judged cap."""
    if type(value) is not str:
        return ""
    judged_limit = limit if type(limit) is int \
        and 1 <= limit <= 5000 else MAX_PRESENTATION_TEXT
    return _clean_display(value, judged_limit)


def queue_dict(value: Any) -> dict:
    """Queue presentation: judged counts/priorities, no secret keys."""
    if type(value) is not dict:
        return {}
    return {
        "by_priority": stats_dict(dict.get(value, "by_priority")),
        "active": count_or_zero(dict.get(value, "active"), cap=10 ** 9),
        "max_queue": count_or_zero(
            dict.get(value, "max_queue"), cap=10 ** 9),
        "critical_reserve": count_or_zero(
            dict.get(value, "critical_reserve"), cap=10 ** 9),
    }


def due_epoch_or_none(value: Any) -> Optional[float]:
    """Followup due: real finite epoch in sane range only;
    bool/str/container/negative/astronomical read None."""
    judged = _finite_number(value)
    if judged is None or not 0 < judged <= MAX_DUE_EPOCH:
        return None
    return judged


def retry_seconds(value: Any, default: float, maximum: float) -> float:
    """Retry budget/pause: finite non-negative capped; garbage
    value/default/maximum read judged bounds, never ride."""
    judged_max = _finite_number(maximum)
    if judged_max is None or judged_max <= 0:
        judged_max = MAX_RETRY_BUDGET
    judged_max = min(MAX_RETRY_BUDGET, judged_max)
    judged_default = _finite_number(default)
    if judged_default is None or judged_default < 0:
        judged_default = 5.0
    judged_default = min(judged_max, judged_default)
    judged = _finite_number(value)
    if judged is None or judged < 0:
        return judged_default
    return min(judged_max, judged)


# --- tick-check: LocalScheduler._tick residual shapes ---
# Shed signal false-string, container deferred count, garbage
# claim rows iterated as jobs, tampered counters/cap/active
# crashed the tick (on_error then stops the scheduler).

MAX_TICK_COUNTER = 10 ** 9
MAX_CLAIMED_JOBS = 1000


def tick_flag(value: Any) -> bool:
    """Shed/transition flag: only true True sheds."""
    return value is True


def tick_counter(value: Any) -> int:
    """Exact bounded counter; bool/text/container/negative read 0."""
    if type(value) is not int or value < 0:
        return 0
    return min(MAX_TICK_COUNTER, value)


def tick_slots(cap: Any, active: Any) -> int:
    """Free claim slots from judged cap/active shapes.

    Garbage cap reads 0 (claim nothing this tick, never crash
    or over-claim); garbage active set reads full.
    """
    judged_cap = tick_counter(cap)
    if judged_cap <= 0:
        return 0
    if type(active) not in (set, frozenset):
        return 0
    return max(0, judged_cap - min(len(active), judged_cap))


def claimed_job_rows(value: Any, slots: Any) -> list:
    """Claimed rows: exact list/tuple of exact dicts, capped
    at judged slots; a bare string/dict never iterates as jobs."""
    if type(value) not in (list, tuple):
        return []
    limit = min(tick_counter(slots), MAX_CLAIMED_JOBS)
    if limit <= 0:
        return []
    rows = []
    for row in value[:MAX_CLAIMED_JOBS * 10]:
        if type(row) is dict:
            rows.append(row)
            if len(rows) >= limit:
                break
    return rows


# --- scheduler-check-c: workflow trigger table / payload shapes ---
# Tampered store rows, evil containers and secret config/payload
# fail closed; one bad trigger never crashes the whole tick.

MAX_TRIGGER_ROWS = 1000


def trigger_rows(value: Any) -> list:
    """Trigger table: exact list/tuple of exact dicts, capped;
    a bare string/dict/evil list never iterates as triggers."""
    if type(value) not in (list, tuple):
        return []
    return [row for row in value[:MAX_TRIGGER_ROWS]
            if type(row) is dict]


def judged_payload_dict(value: Any) -> dict:
    """Trigger config / event payload: exact dict cleaned by
    the export authority (secret keys/values dropped, bounded);
    garbage reads empty, evil hooks never run."""
    if type(value) is not dict:
        return {}
    from src.common.export_value import clean_export_value

    judged = clean_export_value(value)
    return judged if type(judged) is dict else {}


def expired_run_ids(value: Any) -> list:
    """expire_overdue presentation: bounded judged id labels;
    container/secret garbage reads empty."""
    if type(value) not in (list, tuple):
        return []
    return [label for label in
            (label_or_empty(item) for item in value[:MAX_TRIGGER_ROWS])
            if label]


# --- schedule-check-e: system-job payload / natural outcome ---
# Tampered stored payload must not crash the self-renewing
# chain or ride container/secret repr into job_key; natural
# outcome exact shapes only, secret/bidi/newline never rides.

MAX_INTERVAL_SECONDS = 366 * 86400
MAX_SLOT = 10 ** 12


def judged_interval_seconds(value: Any, *, minimum: int) -> Optional[int]:
    """Exact int (or integral float) interval in bounds;
    bool/str/NaN/Inf/container/huge/garbage minimum read None."""
    if type(minimum) is not int \
            or not 1 <= minimum <= MAX_INTERVAL_SECONDS:
        return None
    if type(value) is int:
        judged = value
    elif type(value) is float and value == value \
            and value not in (float("inf"), float("-inf")) \
            and float(value).is_integer():
        judged = int(value)
    else:
        return None
    if not minimum <= judged <= MAX_INTERVAL_SECONDS:
        return None
    return judged


def judged_slot(value: Any) -> Optional[int]:
    """Exact bounded slot; bool/str/container/huge read None."""
    if type(value) is not int or not 0 <= value <= MAX_SLOT:
        return None
    return value


def judged_target_date(value: Any) -> Optional[str]:
    """Exact real ISO date/datetime text; garbage/fake dates
    read None so the daily chain falls back to now-derivation."""
    if type(value) is not str or not value or len(value) > 64 \
            or value != value.strip():
        return None
    from src.common.redaction import contains_secret

    if contains_secret(value) or _secret_shaped(value):
        return None
    if any(_is_invisible(ch) or ch.isspace() for ch in value):
        return None
    from datetime import date, datetime

    try:
        if len(value) == 10:
            parsed_date = date.fromisoformat(value)
            if not 2000 <= parsed_date.year <= 2100:
                return None
            return parsed_date.isoformat()
        parsed = datetime.fromisoformat(
            value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    if parsed.year < 2000 or parsed.year > 2100:
        return None
    return parsed.date().isoformat()


def judged_cron_outcome(value: Any) -> Optional[dict]:
    """Natural-schedule outcome: exact dict, exact cron /
    description text, no secret/bidi/newline riding."""
    if type(value) is not dict:
        return None
    cron = dict.get(value, "cron")
    description = dict.get(value, "description")
    if type(cron) is not str or not cron or len(cron) > 100:
        return None
    if type(description) is not str or len(description) > 500:
        return None
    from src.common.redaction import contains_secret

    for text in (cron, description):
        if contains_secret(text) or _secret_shaped(text):
            return None
        if any(_is_invisible(ch) for ch in text):
            return None
    aliases = {"@hourly", "@daily", "@midnight", "@weekly",
               "@monthly", "@yearly", "@annually"}
    if cron not in aliases:
        fields = cron.split(" ")
        if len(fields) not in (5, 6) or any(not field for field in fields):
            return None
        allowed = set(
            "0123456789*/,-ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
        if any(ch not in allowed for field in fields for ch in field):
            return None
    return {"cron": cron, "description": description}
