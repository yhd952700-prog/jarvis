"""Monitor shape sole authority (monitor-check 20261226).

Covers residual monitor surfaces not judged by observability /
metrics / tracing / latency / sla checks: ``src.ai.opinion_monitor``
(space identity, stored watch rules, surge counts, entry evidence)
and the deleted mlops monitoring face (drift statistics, baseline samples,
drift/alert result shapes, anomaly/alert reads), plus (续批 b
20261227) ``src.health.health_check`` (check/result/aggregate/
registry/history shapes), plus (续批 d 20261228) shadow/evil/
garbage-default residual in this authority itself. Identity
delegates to ``usage_value``; secret text to audit/redaction;
detail/metadata maps
delegate to ``tracing_value.attributes`` (sensitive values redacted,
containers never repr). TS opinion judgement (space gate, rule
truncation counts, sentiment, surge verdict) is untouched: this
module only judges the Python probe/entry shapes feeding it.
Garbage is fail-closed or neutral, never str()-ified into a space
identity, a baseline, or an alert. Judgement only.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

from .tracing_value import attributes as _attributes

MAX_KEYWORD = 200
MAX_SAMPLES = 100000


def _exact_finite_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return 0.0 if number == 0 else number


def _judged_limit(limit: Any) -> int:
    if type(limit) is not int or limit <= 0:
        return 256
    return min(limit, 8192)


def clean_text_or_none(value: Any, limit: int = 256) -> Optional[str]:
    """Real bounded single-line text only; exact str, one NFKC
    spelling, invisible/bidi stripped, secret text refused,
    container/surrogate garbage is None, never repr."""
    if type(value) is not str:
        return None
    value = value[:8192]
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    folded = unicodedata.normalize("NFKC", value)
    cleaned = "".join(
        " " if unicodedata.category(ch) in (
            "Cc", "Cf", "Cs", "Zl", "Zp", "Zs") else ch
        for ch in folded)
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        return None
    from .audit_value import _split_secret
    from .redaction import contains_secret
    if contains_secret(cleaned) or _split_secret(cleaned):
        return None
    return cleaned[:_judged_limit(limit)] or None


def text(value: Any, default: str = "") -> str:
    judged = clean_text_or_none(value)
    if judged is not None:
        return judged
    return clean_text_or_none(default) or ""


def keyword(value: Any) -> Optional[str]:
    # Invisible glyphs inside a keyword are dropped, never
    # turned into a space that can match nothing
    # (opinion-check: g<ZWSP>ood read "g ood").
    if type(value) is str:
        value = _strip_invisible(
            unicodedata.normalize("NFKC", value[:8192]))
    return clean_text_or_none(value, MAX_KEYWORD)


def finite_or_none(value: Any) -> Optional[float]:
    return _exact_finite_or_none(value)


def finite_or(value: Any, default: float = 0.0) -> float:
    judged = _exact_finite_or_none(value)
    if judged is not None:
        return judged
    fallback = _exact_finite_or_none(default)
    return fallback if fallback is not None else 0.0


def count(value: Any) -> int:
    if type(value) is not int:
        return 0
    return min(max(value, 0), 10 ** 12)


def samples(value: Any) -> list:
    """Finite real samples only; bare string/container/bool/NaN
    entries are no observation, never char-split or poison."""
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _exact_finite_or_none(item)
        if judged is not None:
            out.append(judged)
    return out


def nonneg_samples(value: Any) -> Optional[list]:
    """Count samples: every entry must be a finite non-negative
    real number, else the whole input is garbage (None)."""
    if type(value) not in (list, tuple) or not value:
        return None
    out = []
    for item in list(value)[:MAX_SAMPLES]:
        judged = _exact_finite_or_none(item)
        if judged is None or judged < 0:
            return None
        out.append(judged)
    return out


def surge_count_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10 ** 12 else None


def surge_factor_or_none(value: Any) -> Optional[float]:
    # A surge factor below 1 read a decline as a surge, and
    # an astronomical factor crashed past judgement into the
    # core refusal (opinion-check).
    judged = _exact_finite_or_none(value)
    if judged is None or judged < 1 or judged > 10 ** 6:
        return None
    return judged


def details(value: Any) -> dict:
    return _attributes(value)


def enum_or(value: Any, enum_cls: Any, default: Any) -> Any:
    """Enum member or its exact value only; garbage reads default,
    a truthy string like "false" never poses as a severity."""
    from enum import EnumType
    if type(enum_cls) is not EnumType:
        return None
    if type(value) is enum_cls:
        return value
    judged = clean_text_or_none(value, 64)
    if judged is not None:
        for member in enum_cls:
            if type(member.value) is str and member.value == judged:
                return member
    return default if type(default) is enum_cls else None


def ratio_or_none(value: Any) -> Optional[float]:
    judged = _exact_finite_or_none(value)
    if judged is None:
        return None
    return min(max(judged, 0.0), 1.0)


def threshold_or(value: Any, default: float) -> float:
    judged = _exact_finite_or_none(value)
    if judged is not None and judged >= 0:
        return judged
    fallback = _exact_finite_or_none(default)
    return fallback if fallback is not None and fallback >= 0 else 0.0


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
    return value if type(value) is bool else (default if type(default) is bool else False)


def health_timeout(value: Any, default: float = 5.0) -> float:
    judged = _exact_finite_or_none(value)
    if judged is not None and judged > 0:
        return min(judged, 3600.0)
    fallback = _exact_finite_or_none(default)
    if fallback is None or fallback <= 0:
        return 5.0
    return min(fallback, 3600.0)


def nonneg_finite(value: Any) -> float:
    judged = _exact_finite_or_none(value)
    if judged is None or judged < 0:
        return 0.0
    return judged


def history_size(value: Any, default: int = 100) -> int:
    if type(value) is int and value >= 0:
        return min(value, MAX_HISTORY)
    if type(default) is int and default >= 0:
        return min(default, MAX_HISTORY)
    return 100


def limit_or(value: Any, default: int) -> int:
    if type(value) is int and value >= 0:
        return min(value, MAX_HISTORY)
    if type(default) is int and default >= 0:
        return min(default, MAX_HISTORY)
    return 100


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
    from .usage_value import usage_label_or_none
    return usage_label_or_none(value, 256) or ""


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
    judged = _exact_finite_or_none(value)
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
    judged = _exact_finite_or_none(value)
    if judged is None or judged < 0:
        raise ValueError("stall_seconds must be a finite duration")
    return min(judged, MAX_STALL_SECONDS)


def patrol_snapshot(value: Any) -> Optional[str]:
    return clean_text_or_none(value, 64)


def patrol_goals(value: Any) -> list:
    """Goal rows: list/tuple of dicts, or a dict ledger's dict
    values; a bare string is never char-split into goals."""
    if type(value) is dict:
        rows = list(dict.values(value))
    elif type(value) in (list, tuple):
        rows = list(value)
    else:
        return []
    return [row for row in rows[:MAX_SAMPLES] if type(row) is dict]


def clean_patrol_state(value: Any) -> dict:
    """Tampered patrol state read-cleaned: bots map of judged rows
    only (snapshot/snapshot_since/restarts/escalated_window);
    garbage rows read empty, secrets never ride, stock file is
    not rewritten here."""
    from .restart_value import (
        judged_escalated_window,
        judged_restart_times,
    )

    if type(value) is not dict:
        return {"bots": {}}
    bots = dict.get(value, "bots")
    if type(bots) is not dict:
        return {"bots": {}}
    out = {}
    for bot_id, row in list(dict.items(bots))[:MAX_SAMPLES]:
        judged_id = patrol_id(bot_id)
        if not judged_id or judged_id in out:
            continue
        if type(row) is not dict:
            out[judged_id] = {}
            continue
        clean = {}
        snapshot = patrol_snapshot(dict.get(row, "snapshot"))
        if snapshot is not None:
            clean["snapshot"] = snapshot
        since = patrol_epoch_or_none(dict.get(row, "snapshot_since"))
        if since is not None:
            clean["snapshot_since"] = since
        restarts = judged_restart_times(dict.get(row, "restarts"))
        if restarts:
            clean["restarts"] = restarts
        window = judged_escalated_window(dict.get(row, "escalated_window"))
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


# --- opinion residual shapes (opinion-check 20261228) ---
# src.ai.opinion_monitor residual surface: space/rule identity,
# keyword shadow matching, evidence link/time, surge bounds.
# Identity delegates to grant authority; no second copy.

_RESERVED_OPINION_SPACES = {"shared", "accounts"}


def opinion_identity_or_none(value: Any) -> Optional[str]:
    """One space/rule identity: namespace/ADS/encoded/device/
    traversal spellings refuse, human:/fullwidth fold to the
    one identity, reserved/edge/double-dot refuse."""
    from .grant_value import grant_id_or_none

    judged = grant_id_or_none(value)
    if judged is None:
        return None
    if judged.casefold() in _RESERVED_OPINION_SPACES:
        return None
    if judged.startswith(".") or judged.endswith(".") \
            or ".." in judged:
        return None
    return judged


def _strip_invisible(text: str) -> str:
    return "".join(
        ch for ch in text
        if unicodedata.category(ch) not in (
            "Cf", "Co", "Cn", "Zl", "Zp")
        and ch != "\u00ad")


def judged_keywords(values: Any) -> list:
    """Keyword list, shadow duplicates one keyword (first wins):
    Good/good/fullwidth GOOD stored three times was three
    watch words for one match (opinion-check)."""
    if type(values) not in (list, tuple, set, frozenset):
        return []
    out = []
    seen = set()
    for value in values:
        word = keyword(value)
        if not word:
            continue
        key = unicodedata.normalize("NFKC", word).casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(word)
    return out


def keyword_match_text(value: Any) -> str:
    """Match surface for keyword search: fullwidth/invisible
    spellings in feed text match the judged keyword, instead
    of the keyword folding while the text never did."""
    if type(value) is not str:
        return ""
    folded = unicodedata.normalize("NFKC", value)
    return _strip_invisible(folded).casefold()


def evidence_link_or_none(value: Any) -> Optional[str]:
    """Evidence link: http/https only, no credentials, no
    javascript:/data:/ftp:/protocol-relative riding into a
    report a reader may click."""
    judged = clean_text_or_none(value, 2048)
    if judged is None or " " in judged:
        return None
    from urllib.parse import urlsplit

    try:
        parts = urlsplit(judged)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host \
            or parts.username or parts.password:
        return None
    return judged


def evidence_fetched_or_none(value: Any) -> Any:
    """Fetched stamp: real epoch or ISO text only; numeric
    stamps (the RSS shape) were dropped while garbage text
    and year-9999 stamps rode."""
    if type(value) in (int, float):
        judged = _exact_finite_or_none(value)
        if judged is None or judged < 0 or judged > MAX_EPOCH:
            return None
        return value if type(value) is int else judged
    judged = clean_text_or_none(value, 64)
    if judged is None:
        return None
    from datetime import datetime, timezone

    try:
        parsed = datetime.fromisoformat(
            judged.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    epoch = parsed.timestamp()
    if epoch < 0 or epoch > MAX_EPOCH:
        return None
    return judged


# Uptime Kuma patrol audit (2026-12-29d): uptime monitor
# admission.  Uptime Kuma polls HTTP/TCP/ping/DNS/push/
# docker targets every >=20s, notifies 90+ external
# services, and publishes public status pages.  Jarvis is
# stricter -- a monitor binds one named Space, kind must
# be registered, target owner-approved, credentials never
# ride in the target, private/LAN targets and external
# notifications and public status pages each need their
# own owner approval (outbound/publish always asks), and
# interval/timeout/retries are bounded.  Garbage shapes
# read None and never monitor.  Admission only; not a
# second monitoring/status-page authority.
UPTIME_MONITOR_KINDS = frozenset({
    "http", "https", "tcp", "ping", "dns", "push",
    "websocket", "docker"})
MIN_MONITOR_INTERVAL_SECONDS = 20
MAX_MONITOR_INTERVAL_SECONDS = 86400
MAX_MONITOR_RETRIES = 10


def judged_uptime_monitor(
        *, space: Any, monitor_kind: Any,
        target_owner_approved: Any, interval_seconds: Any,
        timeout_seconds: Any, retries: Any,
        credentials_in_target: Any, private_target: Any,
        private_owner_approved: Any, notify_external: Any,
        notify_owner_approved: Any, public_status_page: Any,
        status_page_owner_approved: Any) -> Optional[str]:
    if type(space) is not str or type(monitor_kind) is not str:
        return None
    flags = (target_owner_approved, credentials_in_target,
             private_target, private_owner_approved,
             notify_external, notify_owner_approved,
             public_status_page, status_page_owner_approved)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(interval_seconds) is not int \
            or type(timeout_seconds) is not int \
            or type(retries) is not int:
        return None
    if not space.strip():
        return "refuse_unnamed_space"
    if monitor_kind not in UPTIME_MONITOR_KINDS:
        return "refuse_unregistered_kind"
    if not target_owner_approved:
        return "refuse_target_not_owner_approved"
    if credentials_in_target:
        return "refuse_credentials_in_target"
    if private_target and not private_owner_approved:
        return "refuse_private_unapproved"
    if not MIN_MONITOR_INTERVAL_SECONDS \
            <= interval_seconds \
            <= MAX_MONITOR_INTERVAL_SECONDS:
        return "refuse_unbounded_interval"
    if not 1 <= timeout_seconds < interval_seconds:
        return "refuse_timeout_not_below_interval"
    if not 0 <= retries <= MAX_MONITOR_RETRIES:
        return "refuse_unbounded_retries"
    if notify_external and not notify_owner_approved:
        return "refuse_notify_unapproved"
    if public_status_page and not status_page_owner_approved:
        return "refuse_status_page_unapproved"
    return "allow_monitor"


def uptime_monitor_may_run(**kwargs: Any) -> bool:
    return judged_uptime_monitor(**kwargs) == "allow_monitor"
