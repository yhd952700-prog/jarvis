"""健康形状判定唯一权威（health-check 2026-12-27）。

探针实证的残留缺陷：双引擎健康契约（health judgement /
life health remind）envelope/build/unwrap/transport/sidecar
把容器 space/method/params 的 repr（含 secret）写进 IPC
信封，天文长度照收；unhashable method、裸串 params、
非映射 response/sidecar outcome 直接崩；容器 error
name/message repr 与 transport/sidecar 异常原文回吐；
secret 键 params 原样进请求与拒绝记录。

本模块只判形状，委托 failure_value 既有唯一权威，不另立
副本：垃圾 fail-closed 读 global_legacy/中性文案，绝不把
容器 repr 写进 IPC/审计/前端。健康判定语义仍归 TS 核心。
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "health_error_parts", "judged_cache_moment", "judged_cache_status",
    "judged_disk_usage", "judged_gateway_port", "judged_health_counter",
    "judged_health_method", "judged_health_params", "judged_health_space",
    "judged_percent_or_unavailable", "judged_uptime_seconds",
]


def judged_health_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_health_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_health_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def health_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


# ── health-check-b: persistence counters + host measurements ──

def judged_health_counter(value: Any) -> Optional[int]:
    """True int counter (negative = documented rollback, clamped by
    caller) or None for garbage. Bool/str/float/container/None are
    never coerced -- a str HWM must not fake a verdict."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def judged_percent_or_unavailable(value: Any) -> float:
    """0-100 finite percent rounded to 1dp, else -1.0 unavailable."""
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return -1.0
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 100.0:
        return -1.0
    return round(number, 1)


def judged_disk_usage(usage: Any) -> tuple:
    """(used_percent, free_gb) from a disk_usage-shaped object, else
    (-1.0, -1.0). Garbage/negative/used>total never fabricate."""
    import math
    parts = []
    for attr in ("total", "used", "free"):
        value = getattr(usage, attr, None)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return -1.0, -1.0
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return -1.0, -1.0
        parts.append(number)
    total, used, free = parts
    if total <= 0 or used > total:
        return -1.0, -1.0
    return round(100.0 * used / total, 1), round(free / (1024 ** 3), 2)


def judged_gateway_port(raw: Any) -> Optional[int]:
    """ASCII-digit port 1-65535 from bounded text, else None.
    Unicode digits int() would accept are not a port file."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text or len(text) > 5 or not text.isascii() \
            or not text.isdigit():
        return None
    port = int(text)
    return port if 1 <= port <= 65535 else None


def judged_cache_status(value: Any) -> str:
    return value if value in ("ok", "degraded") else "degraded"


def judged_cache_moment(value: Any) -> Optional[float]:
    import math
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def judged_uptime_seconds(start: Any, now: Any) -> float:
    start_j = judged_cache_moment(start)
    now_j = judged_cache_moment(now)
    if start_j is None or now_j is None or now_j < start_j:
        return 0.0
    return round(now_j - start_j, 1)


# ── health-check-c: health_remind caller verdict backfill ──

_REMIND_ACTIONS = {
    "space": ("ok", "refuse_space"),
    "kind": ("ok", "refuse_kind"),
    "times": ("ok", "refuse_times"),
    "time_one": ("ok", "refuse_time"),
    "weekdays": ("ok", "refuse_weekdays"),
    "label": ("ok", "refuse_label"),
    "day": ("ok", "refuse_day"),
    "due": ("ok",),
    "find": ("found", "refuse_missing"),
    "ack_dedupe": ("skip", "append"),
    "select": ("ok",),
    "delete": ("ok",),
}
_REMIND_KEYS = {
    ("times", "ok"): {"action", "order"},
    ("weekdays", "ok"): {"action", "days"},
    ("label", "ok"): {"action", "limit", "keep"},
    ("day", "ok"): {"action", "weekday"},
    ("due", "ok"): {"action", "due"},
    ("find", "found"): {"action", "index"},
    ("select", "ok"): {"action", "indices", "count"},
    ("delete", "ok"): {"action", "keep_schedules", "keep_acks",
                        "removed"},
}


def remind_exact_text(value: Any, limit: int = 256) -> Optional[str]:
    """Exact bounded single-line text or None; subclasses/containers
    never stringified (repr/secret/hook riding)."""
    if type(value) is not str or len(value) > limit:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def _remind_int(value: Any) -> Optional[int]:
    return value if type(value) is int else None


def _remind_indices(value: Any, length: int) -> Optional[list]:
    if type(value) is not list or len(value) > length:
        return None
    out = []
    for item in value:
        index = _remind_int(item)
        if index is None or not 0 <= index < length:
            return None
        out.append(index)
    return out


def judged_remind_verdict(phase: Any, verdict: Any,
                          staged: dict) -> Optional[dict]:
    """Exact TS verdict shape consistent with staged facts, else
    None. Tampered indices (-1 wrap cross-Space), bogus actions,
    lying counts and extra secret keys never reach the caller."""
    if type(phase) is not str or phase not in _REMIND_ACTIONS:
        return None
    if type(verdict) is not dict:
        return None
    action = verdict.get("action")
    if action == "raise":
        source = verdict.get("source")
        if set(verdict) != {"action", "source"} \
                or type(source) is not str \
                or source not in staged.get("error_sources", ()):
            return None
        return {"action": "raise", "source": source}
    if action not in _REMIND_ACTIONS[phase]:
        return None
    if set(verdict) != _REMIND_KEYS.get((phase, action),
                                        {"action"}):
        return None
    # Refusal/accept must agree with staged facts.
    refuse_when = {
        "space": staged.get("blank"),
        "kind": not any(staged.get("eq", ())),
        "times": not staged.get("present")
        or not all(staged.get("valid", ())),
        "time_one": not staged.get("valid"),
        "weekdays": any(not 0 <= d <= 6
                        for d in staged.get("values", ())),
        "label": staged.get("empty"),
        "day": not staged.get("ok"),
        "find": not any(staged.get("matches", ())),
    }
    if phase in refuse_when:
        refused = action.startswith("refuse")
        if refused != bool(refuse_when[phase]):
            return None
        if refused:
            return {"action": action}
    if phase in ("space", "kind", "time_one"):
        return {"action": action}
    if phase == "times":
        texts = staged.get("texts", [])
        order = _remind_indices(verdict["order"], len(texts))
        if order is None or len(set(order)) != len(order):
            return None
        picked = [texts[i] for i in order]
        if picked != sorted(set(texts)):
            return None
        return {"action": action, "order": order}
    if phase == "weekdays":
        days = verdict["days"]
        if type(days) is not list or any(
                _remind_int(d) is None or not 0 <= d <= 6
                for d in days):
            return None
        if days != sorted(set(staged.get("values", ()))):
            return None
        return {"action": action, "days": list(days)}
    if phase == "label":
        keep = _remind_int(verdict["keep"])
        if verdict["limit"] != 200 or keep is None \
                or keep != min(staged.get("length", 0), 200):
            return None
        return {"action": action, "limit": 200, "keep": keep}
    if phase == "day":
        weekday = _remind_int(verdict["weekday"])
        if weekday is None or not 0 <= weekday <= 6 \
                or weekday != staged.get("weekday"):
            return None
        return {"action": action, "weekday": weekday}
    if phase == "due":
        eligible = staged.get("eligible", {})
        entries = verdict["due"]
        if type(entries) is not list:
            return None
        got = []
        for entry in entries:
            if type(entry) is not dict \
                    or set(entry) != {"row", "time"}:
                return None
            row = _remind_int(entry["row"])
            slot = _remind_int(entry["time"])
            if row is None or slot is None \
                    or (row, slot) not in eligible:
                return None
            got.append((row, slot))
        want = sorted(eligible,
                      key=lambda k: (eligible[k][0],
                                     eligible[k][1], k[0], k[1]))
        if got != want:
            return None
        return {"action": action,
                "due": [{"row": r, "time": t} for r, t in got]}
    if phase == "find":
        index = _remind_int(verdict["index"])
        matches = staged.get("matches", [])
        if index is None or index != next(
                (i for i, m in enumerate(matches) if m), None):
            return None
        return {"action": action, "index": index}
    if phase == "ack_dedupe":
        want = "skip" if staged.get("exists") else "append"
        return {"action": action} if action == want else None
    if phase == "select":
        matches = staged.get("matches", [])
        indices = _remind_indices(verdict["indices"], len(matches))
        if indices != [i for i, m in enumerate(matches) if m] \
                or verdict["count"] != len(indices):
            return None
        return {"action": action, "indices": indices,
                "count": len(indices)}
    if phase == "delete":
        out = {"action": action}
        for key, flags_key in (("keep_schedules", "schedules"),
                               ("keep_acks", "acks")):
            flags = staged.get(flags_key, [])
            keep = _remind_indices(verdict[key], len(flags))
            if keep != [i for i, m in enumerate(flags) if not m]:
                return None
            out[key] = keep
        removed = sum(1 for m in staged.get("schedules", []) if m)
        if verdict["removed"] != removed:
            return None
        out["removed"] = removed
        return out
    return None


def _remind_hhmm(value: Any) -> Optional[str]:
    text = remind_exact_text(value, 5)
    if text is None or len(text) != 5 or text[2] != ":" \
            or not text[:2].isascii() or not text[:2].isdigit() \
            or not text[3:].isascii() or not text[3:].isdigit():
        return None
    if int(text[:2]) > 23 or int(text[3:]) > 59:
        return None
    return text


def remind_clean_row(row: Any, kinds: Any) -> Optional[dict]:
    """Judged schedule row copy; extra/secret keys dropped, garbage
    fields neutral, non-dict row None. Stock never rewritten."""
    if type(row) is not dict:
        return None
    times = row.get("times")
    weekdays = row.get("weekdays")
    return {
        "id": remind_exact_text(row.get("id"), 128) or "",
        "space_id": remind_exact_text(row.get("space_id")) or "",
        "label": remind_exact_text(row.get("label"), 1000) or "",
        "kind": row.get("kind") if row.get("kind") in kinds else "",
        "times": [t for t in times if _remind_hhmm(t)]
        if type(times) is list else [],
        "weekdays": [d for d in weekdays
                     if type(d) is int and 0 <= d <= 6]
        if type(weekdays) is list else [],
        "active": row.get("active") is True,
    }
