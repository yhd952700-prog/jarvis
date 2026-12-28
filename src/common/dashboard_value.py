"""Dashboard shape judgement sole authority (dashboard-check
2026-12-27).

Scope: the cockpit presentation faces in
``src/gateway/dashboard.py`` (provider info, read scope,
recent activity, session detail, timeseries facts) and the
verdict refill in ``src/dual_engine/dashboard_analytics.py``.
The aggregation judgement itself stays in the TS core
(``dashboard-analytics.ts``); audit-stats presentation stays
in ``audit_value``; scope principals delegate to
``audit_value.stats_principals``; epochs delegate to
``retention_value``.

Probes before this module: provider status containers and
secret keys rode verbatim into the summary; ``is_root="false"``
read as a root view; bare-string principals split into
characters, widening a member view to single-letter accounts;
garbage limits crashed or requested a 50-billion-row window;
non-dict activity rows crashed the feed and container fields
rode raw; a bare-string session list split into one-letter
sessions; garbage/NaN/inf event timestamps crashed the
timeseries and container outcomes were str()-ified toward
IPC; tampered TS verdicts (days 99999/-3, garbage buckets,
``truncated="false"``, negative excluded noise, astronomical
totals, container item types) were trusted verbatim; envelope
space, unwrap errors, typed facts and transport exceptions
echoed container/secret reprs.

Stored garbage is cleaned on read (fields read None/empty,
rows skipped), never str()-ified; garbage scope reads empty
(fail-closed, never "all"); a garbage verdict refuses with a
neutral ValueError so no chart is fabricated.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

from src.common.audit_value import stats_principals
from src.common.redaction import contains_secret
from src.common.retention_value import epoch_or_none

MAX_TOKEN = 256
MAX_TEXT = 512
MAX_ACTIVITY_LIMIT = 100
MAX_ACTIVITY_ROWS = 20_000
MAX_SESSIONS = 10_000
MAX_TURNS = 1_000_000
MAX_FACT_EVENTS = 100_000
MAX_COUNT = 10 ** 12
_PROVIDER_MODES = frozenset({"real", "mock", "invalid", "unknown"})
_SCOPE_MODES = frozenset({"all", "self", "subtree"})


def _unsafe(text: str) -> bool:
    # dashboard-check-b: surrogates (Cs) and line/paragraph
    # separators ride no further than control/format chars --
    # a surrogate token crashes strict JSON encoding downstream.
    return any(
        unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
        for ch in text)


def token_or_none(value: Any, cap: int = MAX_TOKEN) -> Optional[str]:
    """One exact bounded single token, else None.

    dashboard-check-b: a secret-shaped token (provider type,
    principal, session id, envelope Space, error name/reason)
    never rides verbatim.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > cap or _unsafe(text):
        return None
    if any(ch.isspace() for ch in text):
        return None
    if contains_secret(text):
        return None
    return text


def secret_shaped(value: Any) -> bool:
    """Exact string carrying a secret shape (redaction
    authority); fact strings keep their other quirks."""
    return type(value) is str and contains_secret(value)


def name_or_none(value: Any) -> Optional[str]:
    """Bounded dotted-identifier name (exception class names in
    transport errors), else None; secret shapes never echo."""
    if type(value) is not str or not value or len(value) > 128:
        return None
    if contains_secret(value):
        return None
    # Segment cap: an underscore-mangled secret is one long
    # identifier segment and evades the secret-shape scan.
    if all(part.isidentifier() and len(part) <= 32
           for part in value.split(".")):
        return value
    return None


def text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Exact bounded single-line text (may contain spaces)."""
    if type(value) is not str or len(value) > cap:
        return None
    if _unsafe(value) or contains_secret(value):
        return None
    return value


def count_or_none(value: Any, cap: int = MAX_COUNT) -> Optional[int]:
    """Exact int in [0, cap]; decimal-string verdict counts too."""
    if type(value) is int:
        return value if 0 <= value <= cap else None
    if type(value) is str and value.isascii() and value.isdigit() \
            and len(value) <= 13:
        number = int(value)
        return number if number <= cap else None
    return None


def principals_or_none(value: Any):
    """Scope principals: None stays None (all); garbage reads
    empty fail-closed.  Delegates to the audit authority."""
    return stats_principals(value)


def provider_presentation(status: Any, model: Any,
                          name: Any) -> dict:
    """Allowlisted provider presentation; nothing else rides."""
    raw = status if type(status) is dict else {}
    mode = raw.get("mode")
    mode = mode if type(mode) is str and mode in _PROVIDER_MODES \
        else "unknown"
    info = {
        "type": token_or_none(raw.get("type"), 64) or "unknown",
        "mode": mode,
        "simulated": raw.get("simulated") is True,
        "source": token_or_none(raw.get("source"), 64) or "none",
        "real": mode == "real",
        "model": text_or_none(model, MAX_TOKEN),
        "name": text_or_none(name, MAX_TOKEN),
    }
    error = text_or_none(raw.get("error"))
    if error:
        info["error"] = error
    return info


def scope_presentation(is_root: Any, principals: Any,
                       mode: Any) -> dict:
    """Read-scope marker: root view only on exact True +
    subtree; garbage mode/principals fail closed to self/[].
    """
    judged_mode = mode if type(mode) is str \
        and mode in _SCOPE_MODES else "self"
    judged = principals_or_none(principals)
    if judged is None and judged_mode != "all":
        judged = []
    return {
        "mode": judged_mode,
        "principals": judged if judged is not None else "all",
        "root_view": is_root is True and judged_mode == "subtree",
    }


def activity_limit(value: Any) -> int:
    if type(value) is int:
        return min(max(value, 1), MAX_ACTIVITY_LIMIT)
    return 8


def activity_rows(events: Any, limit: int) -> list:
    """Judged recent-activity rows; noise filtered, garbage
    rows skipped, garbage fields read None."""
    if type(events) not in (list, tuple):
        return []
    # dashboard-check-b: the limit itself is judged (garbage
    # crashed the comparison, astronomical read unbounded) and
    # noise matching is exact-str only (an evil subclass
    # __eq__ hid real rows as state_change).
    limit = activity_limit(limit)
    out = []
    for row in list(events)[:MAX_ACTIVITY_ROWS]:
        if type(row) is not dict:
            continue
        if type(row.get("event_type")) is str \
                and row.get("event_type") == "state_change":
            continue
        out.append({
            "type": token_or_none(row.get("event_type")),
            "outcome": token_or_none(row.get("outcome")),
            "principal": token_or_none(row.get("principal_id")),
            "timestamp": epoch_or_none(row.get("timestamp")),
            "correlation_id": token_or_none(
                row.get("correlation_id")),
        })
        if len(out) >= limit:
            break
    return out


def session_ids(value: Any) -> list:
    """Exact session id list; a bare string is ONE id."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out, seen = [], set()
    for item in list(value)[:MAX_SESSIONS]:
        judged = token_or_none(item)
        if judged is None or judged in seen:
            continue
        seen.add(judged)
        out.append(judged)
    return out


def turns_or_zero(value: Any) -> int:
    if type(value) is int and 0 <= value <= MAX_TURNS:
        return value
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() and 0 <= value <= MAX_TURNS:
        return int(value)
    return 0


def owners_or_empty(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    out = {}
    for key, owner in list(value.items())[:MAX_SESSIONS]:
        sid, judged = token_or_none(key), token_or_none(owner)
        if sid is not None and judged is not None:
            out[sid] = judged
    return out


def event_facts(events: Any, bucket_index: dict,
                day_key) -> list:
    """Typed facts for the TS core; garbage rows/timestamps
    read bucket -1 (outside axis), never crash, never echo."""
    if type(events) not in (list, tuple):
        return []
    # dashboard-check-b: only an exact dict index is read (an
    # evil get() fabricated buckets) and only in-axis buckets
    # ride (9999 fabricated a day outside the axis).
    index = bucket_index if type(bucket_index) is dict else {}
    facts = []
    for row in list(events)[:MAX_FACT_EVENTS]:
        if type(row) is not dict:
            facts.append({"bucket": -1, "event_type": None,
                          "outcome": ""})
            continue
        epoch = epoch_or_none(row.get("timestamp"))
        bucket = -1
        if epoch is not None:
            try:
                key = day_key(epoch)
            except Exception:
                key = None
            if type(key) is str:
                candidate = index.get(key, -1)
                if type(candidate) is int \
                        and 0 <= candidate < len(index):
                    bucket = candidate
        facts.append({
            "bucket": bucket,
            "event_type": token_or_none(row.get("event_type")),
            "outcome": token_or_none(row.get("outcome")) or "",
        })
    return facts


def fact_events_or_none(events: Any, bucket_count: Any):
    """Judged typed-fact rows for the TS core, else None.

    dashboard-check-b: judge inputs rode unjudged to IPC --
    out-of-axis buckets, secret event types and container
    outcomes crossed verbatim.  Garbage fields read the same
    neutral shapes event_facts emits.
    """
    if type(bucket_count) is not int \
            or not 1 <= bucket_count <= 90 \
            or type(events) not in (list, tuple) \
            or len(events) > MAX_FACT_EVENTS:
        return None
    out = []
    for row in events:
        if type(row) is not dict:
            return None
        bucket = row.get("bucket")
        if type(bucket) is not int \
                or not -1 <= bucket < bucket_count:
            bucket = -1
        out.append({
            "bucket": bucket,
            "event_type": token_or_none(row.get("event_type")),
            "outcome": token_or_none(row.get("outcome")) or "",
        })
    return out


_MAX_PARAMS_NODES = 600_000
_MAX_PARAMS_DEPTH = 8


def params_or_none(params: Any):
    """Bounded judged copy of contract params, else None.

    dashboard-check-b: build_request shallow-copied params, so
    nested secret/unbounded/evil shapes rode raw to transport.
    Exact containers/scalars only, secret/unsafe strings and
    overlong text refuse, node/depth budgets bound the walk.
    """
    if type(params) is not dict:
        return None
    budget = [_MAX_PARAMS_NODES]

    def clean(value, depth):
        budget[0] -= 1
        if budget[0] < 0 or depth > _MAX_PARAMS_DEPTH:
            raise ValueError
        if value is None or type(value) is bool:
            return value
        if type(value) is int:
            if abs(value) > MAX_COUNT:
                raise ValueError
            return value
        if type(value) is float:
            if not math.isfinite(value):
                raise ValueError
            return value
        if type(value) is str:
            if len(value) > MAX_TEXT or _unsafe(value) \
                    or contains_secret(value):
                raise ValueError
            return value
        if type(value) in (list, tuple):
            if len(value) > MAX_FACT_EVENTS:
                raise ValueError
            return [clean(item, depth + 1) for item in value]
        if type(value) is dict:
            out = {}
            for key, item in value.items():
                judged = token_or_none(key, 64)
                if judged is None or judged in out:
                    raise ValueError
                out[judged] = clean(item, depth + 1)
            return out
        raise ValueError

    try:
        return clean(params, 0)
    except (ValueError, RecursionError):
        return None


def uptime_or_zero(start: Any, now: Any) -> float:
    start_epoch, now_epoch = epoch_or_none(start), epoch_or_none(now)
    if start_epoch is None or now_epoch is None:
        return 0.0
    return round(max(now_epoch - start_epoch, 0.0), 1)


# ---------------------------------------------------------------------------
# TS verdict refill: exact shapes, staged-fact reconciliation,
# neutral refusal.  The aggregation rules stay in the TS core.
# ---------------------------------------------------------------------------

def _refuse() -> None:
    raise ValueError("dashboard analytics verdict refused")


def clamp_days_verdict(verdict: Any) -> int:
    if type(verdict) is not dict:
        _refuse()
    days = verdict.get("days")
    if type(days) is not int or not 1 <= days <= 90:
        _refuse()
    return days


def timeseries_verdict(verdict: Any, bucket_count: Any,
                       sampled: Any, actual: Any) -> dict:
    if type(bucket_count) is not int \
            or not 1 <= bucket_count <= 90 \
            or count_or_none(sampled) is None \
            or count_or_none(actual) is None \
            or type(verdict) is not dict:
        _refuse()
    buckets = verdict.get("buckets")
    if type(buckets) is not list or len(buckets) != bucket_count:
        _refuse()
    judged = []
    for bucket in buckets:
        if type(bucket) is not dict:
            _refuse()
        row = {}
        for key in ("total", "allowed", "denied", "noise"):
            number = count_or_none(bucket.get(key))
            if number is None:
                _refuse()
            row[key] = number
        if row["allowed"] + row["denied"] > row["total"]:
            _refuse()
        judged.append(row)
    if sum(b["total"] + b["noise"] for b in judged) > sampled:
        _refuse()
    # dashboard-check-b: actual below sampled is fabricated --
    # the sampled rows are a subset of the actual window.
    if actual < sampled:
        _refuse()
    if verdict.get("sampled_events") != sampled \
            or verdict.get("actual_events") != actual \
            or verdict.get("sampled_lt_actual") is not (sampled < actual):
        _refuse()
    return {"buckets": judged, "sampled_events": sampled,
            "actual_events": actual,
            "truncated": sampled < actual}


def breakdown_verdict(verdict: Any, row_count: Any) -> dict:
    if type(row_count) is not int or row_count < 0 \
            or type(verdict) is not dict:
        _refuse()
    items = verdict.get("items")
    if type(items) is not list or len(items) > row_count:
        _refuse()
    judged, previous = [], None
    for item in items:
        if type(item) is not dict:
            _refuse()
        type_text = item.get("type")
        outcome_text = item.get("outcome")
        # Empty type/outcome is the TS core's no-colon quirk.
        # dashboard-check-b: secret-shaped type/outcome refuses
        # like every other presentation text.
        if type(type_text) is not str or len(type_text) > MAX_TOKEN \
                or _unsafe(type_text) or contains_secret(type_text) \
                or type(outcome_text) is not str \
                or len(outcome_text) > MAX_TOKEN \
                or _unsafe(outcome_text) \
                or contains_secret(outcome_text):
            _refuse()
        count = count_or_none(item.get("count"))
        if count is None or (previous is not None
                             and count > previous):
            _refuse()
        previous = count
        judged.append({"type": type_text, "outcome": outcome_text,
                       "count": count})
    excluded = count_or_none(verdict.get("excluded_noise_events"))
    total = count_or_none(verdict.get("total_events"))
    if excluded is None or total is None:
        _refuse()
    # dashboard-check-b: items + excluded noise are part of
    # the total; a smaller total is a fabricated verdict.
    if total < excluded + sum(item["count"] for item in judged):
        _refuse()
    return {"items": judged, "excluded_noise_events": excluded,
            "total_events": total}
