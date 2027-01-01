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
from src.common.policy_value import JOINER_CHARS, strict_int
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import RAISE_VERDICT_KEYS
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
judged_health_space = _failure_space_or_none
judged_health_method = _failure_method_or_none
judged_health_params = _failure_params_judged
health_error_parts = _fallback_error_parts

__all__ = [
    "health_error_parts", "judged_cache_fresh", "judged_cache_moment",
    "judged_cache_status", "judged_disk_usage", "judged_gateway_port",
    "judged_health_counter", "judged_health_method",
    "judged_health_params", "judged_health_space",
    "judged_percent_or_unavailable", "judged_remind_verdict",
    "judged_uptime_seconds", "remind_clean_row", "remind_exact_text",
    "remind_identity_or_none",
]


# ── health-check-b: persistence counters + host measurements ──
# health-check-d: exact types only (subclass hooks never run),
# bounded magnitudes (huge ints crashed float() / pinned stale
# readiness), stored disk fields only (property hooks never run).

_MAX_COUNTER = 10 ** 18
_MAX_MOMENT = 4102444800.0  # 2100-01-01; beyond is garbage


def _exact_number(value: Any) -> Optional[float]:
    import math
    if type(value) is int:
        if abs(value) > _MAX_COUNTER:
            return None
        return float(value)
    if type(value) is float:
        return value if math.isfinite(value) else None
    return None


def judged_health_counter(value: Any) -> Optional[int]:
    """Exact bounded int counter (negative = documented rollback,
    clamped by caller) or None for garbage. Bool/str/float/
    container/subclass/huge are never coerced -- a str or evil-int
    HWM must not fake a verdict."""
    if type(value) is not int or abs(value) > _MAX_COUNTER:
        return None
    return value


def judged_percent_or_unavailable(value: Any) -> float:
    """0-100 finite percent rounded to 1dp, else -1.0 unavailable."""
    number = _exact_number(value)
    if number is None or not 0.0 <= number <= 100.0:
        return -1.0
    return round(number, 1) + 0.0  # -0.0 reads plain 0.0


def judged_disk_usage(usage: Any) -> tuple:
    """(used_percent, free_gb) from a disk_usage-shaped object, else
    (-1.0, -1.0). Only stored fields / namedtuple slots are read:
    property/descriptor hooks never run, garbage/negative/
    used>total never fabricate."""
    raw = None
    # shutil.disk_usage returns the namedtuple subclass shutil.usage,
    # never a bare tuple: exact-type judgement rejected every real
    # measurement and all four callers reported (-1.0, -1.0) forever.
    # Accept a tuple subclass whose declared fields are exactly
    # (total, used, free); slots are read via tuple.__getitem__ so
    # subclass hooks never run, and slot values are judged below.
    try:
        fields = getattr(type(usage), "_fields", None)
    except Exception:
        fields = None
    if isinstance(usage, tuple) and fields == ("total", "used", "free") \
            and tuple.__len__(usage) == 3:
        raw = tuple.__getitem__(usage, slice(3))
    else:
        stored = getattr(usage, "__dict__", None)
        if type(stored) is dict:
            raw = tuple(dict.get(stored, attr)
                        for attr in ("total", "used", "free"))
    if raw is None:
        return -1.0, -1.0
    parts = []
    for value in raw:
        # disk_usage fields are exact ints; a float/bool shape
        # fabricated a percent from garbage (disk-check-b).
        if type(value) is not int or value < 0 \
                or value > _MAX_COUNTER:
            return -1.0, -1.0
        parts.append(float(value))
    total, used, free = parts
    # free beyond the un-used remainder fabricates space that is
    # not there (health-check-h: free=1e12 on a 100-byte disk
    # read 931 GiB free); real disk_usage used+free <= total.
    if total <= 0 or used > total or used + free > total:
        return -1.0, -1.0
    return (round(100.0 * used / total, 1) + 0.0,
            round(free / (1024 ** 3), 2) + 0.0)


def judged_gateway_port(raw: Any) -> Optional[int]:
    """ASCII-digit port 1-65535 from bounded exact text, else None.
    Unicode digits int() would accept are not a port file; raw
    length first so giant padding is never strip-scanned."""
    if type(raw) is not str or len(raw) > 64:
        return None
    text = raw.strip()
    if not text or len(text) > 5 or not text.isascii() \
            or not text.isdigit() \
            or (len(text) > 1 and text.startswith("0")):
        return None  # 08080 is a second spelling of 8080
    port = int(text)
    return port if 1 <= port <= 65535 else None


def judged_cache_status(value: Any) -> str:
    # Exact str only: an evil-eq object read "ok" and was returned
    # itself as gateway_status (health-check-d).
    return value if type(value) is str \
        and value in ("ok", "degraded") else "degraded"


def judged_cache_moment(value: Any) -> Optional[float]:
    number = _exact_number(value)
    if number is None or not 0.0 <= number <= _MAX_MOMENT:
        return None
    return number + 0.0  # -0.0 reads plain 0.0


def judged_cache_fresh(cached_at: Any, now: Any, ttl: Any) -> bool:
    """Cache stamp fresh only inside [now-ttl, now].

    A tampered future stamp (year-2100 epoch beside a monotonic
    clock) made ``now - cached_at < ttl`` true forever, pinning
    a stale ``ok`` readiness verdict (health-check-h)."""
    cached = judged_cache_moment(cached_at)
    moment = judged_cache_moment(now)
    span = _exact_number(ttl)
    if cached is None or moment is None or span is None \
            or not 0.0 < span <= 86400.0:
        return False
    return cached <= moment and moment - cached < span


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
    ("delete", "ok"): {
        "action", "keep_schedules", "keep_acks", "removed"},
}


def _remind_invisible(text: str) -> bool:
    import unicodedata
    for ch in text:
        code = ord(ch)
        if ch in JOINER_CHARS:
            continue  # ZWNJ/ZWJ legitimate in names/labels
        if unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES \
                or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF:
            return True
    return False


def remind_exact_text(value: Any, limit: int = 256) -> Optional[str]:
    """Exact bounded single-line text or None; subclasses/containers
    never stringified (repr/secret/hook riding). Secret-shaped and
    invisible-format text refused (health-check-d); garbage limit
    refused, never crashes or widens the bound."""
    if type(limit) is not int or not 1 <= limit <= 100000:
        return None
    if type(value) is not str or len(value) > limit:
        return None
    if _remind_invisible(value):
        return None
    # A leading combining mark has no base letter: mark+label is
    # a second visual identity beside the bare label.
    import unicodedata
    if value and unicodedata.category(value[0]).startswith("M"):
        return None
    from src.common.grant_value import _split_secret
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(value) or _split_secret(value):
        return None
    return value


def remind_identity_or_none(value: Any,
                            limit: int = 256) -> Optional[str]:
    """Canonical health-remind Space/id identity, or None.

    Delegates the grant identity authority: fullwidth/human:/
    padded spellings fold to the one identity, namespace/ADS/
    encoded/Windows-device/traversal/reserved spellings refuse
    (health-check-h: ``agent:alice`` and fullwidth alice were
    second Spaces beside alice, unreachable by list/delete/ack
    for the bare name). ``*`` is a grant wildcard, never a
    Space or schedule id."""
    if type(limit) is not int or not 1 <= limit <= 256:
        return None
    from src.common.grant_value import grant_id_or_none
    judged = grant_id_or_none(value)
    if judged is None or judged == "*" or len(judged) > limit:
        return None
    # Edge punctuation / double dot is a second spelling beside
    # the bare name (``.alice`` / ``a..b`` grant face kept).
    if not judged[0].isalnum() or not judged[-1].isalnum() \
            or ".." in judged:
        return None
    return judged


_remind_int = strict_int  # sole authority (ci-other-cluster-a18)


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
    if type(verdict) is not dict or type(staged) is not dict:
        return None
    action = dict.get(verdict, "action")
    if type(action) is not str:
        return None
    if action == "raise":
        source = verdict.get("source")
        sources = staged.get("error_sources", ())
        if set(verdict) != RAISE_VERDICT_KEYS \
                or type(source) is not str \
                or type(sources) not in (list, tuple) \
                or any(type(item) is not str for item in sources) \
                or source not in sources:
            return None
        return {"action": "raise", "source": source}
    if action not in _REMIND_ACTIONS[phase]:
        return None
    if set(verdict) != _REMIND_KEYS.get((phase, action),
                                        {"action"}):
        return None
    # Staged facts are exact shapes too: garbage staged facts
    # crashed comparisons (health-check-d), never fabricate.
    for key in ("eq", "valid", "matches"):
        flags = staged.get(key)
        if key == "valid" and type(flags) is bool:
            continue  # time_one stages a single bool fact
        if flags is not None and (
                type(flags) not in (list, tuple)
                or len(flags) > 100000
                or any(type(flag) is not bool for flag in flags)):
            return None
    for key in ("blank", "present", "empty", "ok", "exists"):
        if key in staged and type(staged[key]) is not bool:
            return None
    values = staged.get("values")
    if values is not None and (
            type(values) not in (list, tuple)
            or len(values) > 100000
            or any(type(item) is not int for item in values)):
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
        if type(texts) not in (list, tuple) or len(texts) > 64 \
                or any(_remind_hhmm(text) is None for text in texts):
            return None
        texts = list(texts)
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
        length = staged.get("length", 0)
        if type(length) is not int or not 0 <= length <= 100000 \
                or type(verdict["limit"]) is not int \
                or verdict["limit"] != 200 or keep is None \
                or keep != min(length, 200):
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
        if type(eligible) is not dict or len(eligible) > 100000 \
                or any(type(k) is not tuple or len(k) != 2
                       or any(type(i) is not int
                              or not 0 <= i <= 100000 for i in k)
                       or type(v) is not tuple or len(v) != 2
                       or type(v[0]) is not int
                       or not 0 <= v[0] <= 23
                       or type(v[1]) is not int
                       or not 0 <= v[1] <= 59
                       for k, v in eligible.items()):
            return None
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
                or type(verdict["count"]) is not int \
                or verdict["count"] != len(indices):
            return None
        return {"action": action, "indices": indices,
                "count": len(indices)}
    if phase == "delete":
        for flags_key in ("schedules", "acks"):
            flags = staged.get(flags_key, [])
            if type(flags) not in (list, tuple) \
                    or len(flags) > 100000 \
                    or any(type(flag) is not bool for flag in flags):
                return None
        out = {"action": action}
        for key, flags_key in (("keep_schedules", "schedules"),
                               ("keep_acks", "acks")):
            flags = staged.get(flags_key, [])
            keep = _remind_indices(verdict[key], len(flags))
            if keep != [i for i, m in enumerate(flags) if not m]:
                return None
            out[key] = keep
        removed = sum(1 for m in staged.get("schedules", []) if m)
        if type(verdict["removed"]) is not int \
                or verdict["removed"] != removed:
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
    fields neutral, non-dict row None. Stock never rewritten.
    Times/weekdays bounded and deduped, kind exact against an
    exact kinds container (evil-eq/evil-contains never ride)."""
    if type(row) is not dict:
        return None
    judged_kinds = ()
    if type(kinds) in (list, tuple) and len(kinds) <= 64:
        judged_kinds = tuple(
            kind for kind in kinds
            if remind_exact_text(kind, 64) is not None)
    kind = dict.get(row, "kind")
    times = dict.get(row, "times")
    weekdays = dict.get(row, "weekdays")
    clean_times = []
    if type(times) is list:
        for item in times[:64]:
            slot = _remind_hhmm(item)
            if slot is not None and slot not in clean_times:
                clean_times.append(slot)
    clean_days = []
    if type(weekdays) is list:
        for item in weekdays[:64]:
            if type(item) is int and 0 <= item <= 6 \
                    and item not in clean_days:
                clean_days.append(item)
    return {
        "id": remind_identity_or_none(dict.get(row, "id"), 128) or "",
        "space_id": remind_identity_or_none(
            dict.get(row, "space_id")) or "",
        "label": remind_exact_text(dict.get(row, "label"), 1000) or "",
        "kind": kind if type(kind) is str
        and kind in judged_kinds else "",
        "times": clean_times,
        "weekdays": clean_days,
        "active": dict.get(row, "active") is True,
    }
