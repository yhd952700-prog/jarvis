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

import re as _re

import math
import unicodedata
from typing import Any, Optional

from src.common.audit_value import (
    _shadow_fields,
    _split_secret,
    _unsafe as _audit_unsafe,
    stats_principals,
)
from src.common.principal_names import shadow_fold_text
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
    # dashboard-check-c: noncharacters/invisible fillers too
    # (audit authority per char); ZWNJ/ZWJ keep for real text.
    return any(
        _audit_unsafe(ch)
        or unicodedata.category(ch) in ("Zl", "Zp")
        for ch in text)


def _shadow_spelling(text: str) -> bool:
    """Mixed-script homoglyph spelling; pure non-Latin keeps."""
    if not any(ch.isascii() and ch.isalpha() for ch in text):
        return False
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    return shadow_fold_text(text) != demarked


def _secret(text: str) -> bool:
    """Split-secret judgement: separator-inserted spellings
    (``s.k.-<token>`` / ``sk_-|<token>``) judge as the secret."""
    if _split_secret(text):
        return True
    compact = "".join(ch for ch in text if ch not in ".|:_/")
    return compact != text and _split_secret(compact)


def _squashed(text: str) -> str:
    return "".join(shadow_fold_text(text).split())


def _vocab(value: Any, vocab) -> Optional[str]:
    """Vocabulary word by exact or shadow spelling, else None.

    dashboard-check-c: a fullwidth/ZWSP/homoglyph ``real`` /
    ``subtree`` read unknown/self, hiding the true mode.
    """
    if type(value) is not str or len(value) > 64 or type(vocab) not in (
            tuple, list, set, frozenset, dict):
        return None
    folded = _squashed(value)
    for word in vocab:
        if type(word) is str and folded == _squashed(word):
            return word
    return None


def _fields(value: Any, known) -> Optional[dict]:
    """Known fields by exact/shadow spelling; conflict None."""
    if type(value) is not dict:
        return None
    return _shadow_fields(value, known)


def vocab_or_none(value: Any, vocab) -> Optional[str]:
    """Public vocabulary judgement for adapter method words."""
    return _vocab(value, vocab)


def fields_or_none(value: Any, known) -> Optional[dict]:
    """Public shadow-field judgement for adapter envelopes."""
    return _fields(value, known)


_RESERVED_PREFIXES = ("role:", "principal:", "human:")


def token_or_none(value: Any, cap: int = MAX_TOKEN) -> Optional[str]:
    """One exact bounded single token, else None.

    dashboard-check-b: a secret-shaped token (provider type,
    principal, session id, envelope Space, error name/reason)
    never rides verbatim.  dashboard-check-c: NFKC one identity;
    homoglyph/filler/noncharacter/pure-punctuation and
    separator-split secret spellings refuse, padded legitimate
    tokens within the raw bound pass); reserved identity
    spellings refuse.  ``global_legacy`` stays: it is the
    documented unbound envelope bucket, not an identity here.
    """
    if type(value) is not str or len(value) > 4096:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or len(text) > cap or _unsafe(text):
        return None
    if any(ch.isspace() for ch in text):
        return None
    if text != "*" and not any(
            ch.isalnum()
            or unicodedata.category(ch).startswith("S")
            for ch in text):
        return None
    if _shadow_spelling(text) or (
            text != "global_legacy" and _secret(text)):
        return None
    squashed = _squashed(text)
    if squashed == "__unassigned__" or squashed.startswith(
            _RESERVED_PREFIXES):
        return None
    return text


def secret_shaped(value: Any) -> bool:
    """Exact string carrying a secret shape, split spellings
    included (audit/session authority); fact strings keep
    their other quirks."""
    return type(value) is str and len(value) <= 8192 \
        and _secret(value)


def name_or_none(value: Any) -> Optional[str]:
    """Bounded dotted-identifier name (exception class names in
    transport errors), else None; secret shapes never echo.

    dashboard-check-c: fullwidth spellings are the canonical
    name, homoglyph spellings refuse.
    """
    if type(value) is not str or not value or len(value) > 128:
        return None
    text = unicodedata.normalize("NFKC", value)
    if _unsafe(text) or _shadow_spelling(text) \
            or _secret(text):
        return None
    # Segment cap: an underscore-mangled secret is one long
    # identifier segment and evades the secret-shape scan.
    if all(part.isidentifier() and len(part) <= 32
           for part in text.split(".")):
        return text
    return None


def text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Exact bounded single-line text (may contain spaces).

    dashboard-check-c: NFKC + Zs folding + whitespace collapse
    is one text identity (fullwidth/NBSP/multi-space spellings
    are not second rows); homoglyph/filler/noncharacter,
    pure-punctuation and split-secret text refuse.  Pure
    non-Latin text and café/★ keep.
    """
    if type(value) is not str or len(value) > 4096:
        return None
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value))
    text = " ".join(text.split())
    if not text or len(text) > cap or _unsafe(text) \
            or _shadow_spelling(text) or _secret(text):
        return None
    if not any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in text):
        return None
    return text


def count_or_none(value: Any, cap: int = MAX_COUNT) -> Optional[int]:
    """Exact int in [0, cap]; decimal-string verdict counts too."""
    if type(value) is int:
        return value if 0 <= value <= cap else None
    if type(value) is str and len(value) <= 64:
        # dashboard-check-c: fullwidth digit spelling is the
        # same count, never a garbage second spelling.
        text = unicodedata.normalize("NFKC", value).strip()
        if text.isascii() and text.isdigit() and len(text) <= 13:
            number = int(text)
            return number if number <= cap else None
    return None


def principals_or_none(value: Any):
    """Scope principals: None stays None (all); garbage reads
    empty fail-closed.  Delegates to the audit authority."""
    return stats_principals(value)


def provider_presentation(status: Any, model: Any,
                          name: Any) -> dict:
    """Allowlisted provider presentation; nothing else rides."""
    # dashboard-check-c: shadow field spellings read the true
    # fields; exact+shadow conflicts read empty (unknown).
    raw = _fields(status, ("mode", "type", "simulated",
                           "source", "error")) or {}
    mode = _vocab(raw.get("mode"), _PROVIDER_MODES) or "unknown"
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
    judged_mode = _vocab(mode, _SCOPE_MODES) or "self"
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
    # dashboard-check-c: scan past a garbage/noise prefix
    # (bounded) so real rows are not masked; shadow field
    # spellings read true values and shadow state_change is
    # still noise, never a business row.
    for row in list(events)[:100_000]:
        fields = _fields(row, ("event_type", "outcome",
                               "principal_id", "timestamp",
                               "correlation_id"))
        if fields is None:
            continue
        event_type = fields.get("event_type")
        if type(event_type) is str and len(event_type) <= 4096 \
                and _squashed(event_type) == "state_change":
            continue
        out.append({
            "type": token_or_none(event_type),
            "outcome": token_or_none(fields.get("outcome")),
            "principal": token_or_none(fields.get("principal_id")),
            "timestamp": epoch_or_none(fields.get("timestamp")),
            "correlation_id": token_or_none(
                fields.get("correlation_id")),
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
    # dashboard-check-c: bounded scan past garbage/duplicate
    # prefix rows; output cap unchanged.
    for item in list(value)[:100_000]:
        judged = token_or_none(item)
        if judged is None or judged in seen:
            continue
        seen.add(judged)
        out.append(judged)
        if len(out) >= MAX_SESSIONS:
            break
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
    # dashboard-check-c: canonical ids only, first owner wins
    # a shadow duplicate; bounded scan past garbage prefix.
    for key, owner in list(value.items())[:100_000]:
        if not isinstance(key, str):
            continue
        sid = token_or_none(str.__str__(key))
        judged = token_or_none(owner)
        if sid is not None and judged is not None \
                and sid not in out:
            out[sid] = judged
            if len(out) >= MAX_SESSIONS:
                break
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
        fields = _fields(row, ("timestamp", "event_type",
                               "outcome"))
        if fields is None:
            facts.append({"bucket": -1, "event_type": None,
                          "outcome": ""})
            continue
        epoch = epoch_or_none(fields.get("timestamp"))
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
            "event_type": token_or_none(fields.get("event_type")),
            "outcome": token_or_none(fields.get("outcome")) or "",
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
        fields = _fields(row, ("bucket", "event_type",
                               "outcome"))
        if fields is None:
            return None
        bucket = fields.get("bucket")
        if type(bucket) is not int \
                or not -1 <= bucket < bucket_count:
            bucket = -1
        out.append({
            "bucket": bucket,
            "event_type": token_or_none(fields.get("event_type")),
            "outcome": token_or_none(fields.get("outcome")) or "",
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
            # dashboard-check-c: -0.0 canonical, astronomical
            # floats refuse like every other judged number.
            if not math.isfinite(value) or abs(value) > 1e15:
                raise ValueError
            return 0.0 if value == 0 else value
        if type(value) is str:
            if (type(value) is str and value == ""):
                return value
            judged = text_or_none(value, MAX_TEXT)
            if judged is None:
                raise ValueError
            return judged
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
    # dashboard-check-c: shadow field spellings read the true
    # field; exact+shadow conflicts refuse.
    fields = _fields(verdict, ("days",))
    if fields is None:
        _refuse()
    days = fields.get("days")
    if type(days) is not int or not 1 <= days <= 90:
        _refuse()
    return days


def timeseries_verdict(verdict: Any, bucket_count: Any,
                       sampled: Any, actual: Any) -> dict:
    fields = _fields(verdict, ("buckets", "sampled_events",
                               "actual_events",
                               "sampled_lt_actual"))
    if type(bucket_count) is not int \
            or not 1 <= bucket_count <= 90 \
            or count_or_none(sampled) is None \
            or count_or_none(actual) is None \
            or fields is None:
        _refuse()
    buckets = fields.get("buckets")
    if type(buckets) is not list or len(buckets) != bucket_count:
        _refuse()
    judged = []
    for bucket in buckets:
        bucket_fields = _fields(
            bucket, ("total", "allowed", "denied", "noise"))
        if bucket_fields is None:
            _refuse()
        row = {}
        for key in ("total", "allowed", "denied", "noise"):
            number = count_or_none(bucket_fields.get(key))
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
    if count_or_none(fields.get("sampled_events")) != sampled \
            or count_or_none(fields.get("actual_events")) != actual \
            or fields.get("sampled_lt_actual") is not (sampled < actual):
        _refuse()
    return {"buckets": judged, "sampled_events": sampled,
            "actual_events": actual,
            "truncated": sampled < actual}


def breakdown_verdict(verdict: Any, row_count: Any) -> dict:
    fields = _fields(verdict, ("items", "excluded_noise_events",
                               "total_events"))
    if type(row_count) is not int or row_count < 0 \
            or fields is None:
        _refuse()
    items = fields.get("items")
    if type(items) is not list or len(items) > row_count:
        _refuse()
    judged, previous, seen = [], None, set()
    for item in items:
        item_fields = _fields(item, ("type", "outcome", "count"))
        if item_fields is None:
            _refuse()
        # Empty type/outcome is the TS core's no-colon quirk.
        # dashboard-check-b: secret-shaped type/outcome refuses
        # like every other presentation text.  dashboard-check-c:
        # canonical text only, and a shadow duplicate row is a
        # fabricated second row for one identity.
        judged_text = []
        for key in ("type", "outcome"):
            raw = item_fields.get(key)
            if raw == "":
                judged_text.append("")
                continue
            text = text_or_none(raw, MAX_TOKEN)
            if text is None:
                _refuse()
            judged_text.append(text)
        type_text, outcome_text = judged_text
        if (type_text, outcome_text) in seen:
            _refuse()
        seen.add((type_text, outcome_text))
        count = count_or_none(item_fields.get("count"))
        if count is None or (previous is not None
                             and count > previous):
            _refuse()
        previous = count
        judged.append({"type": type_text, "outcome": outcome_text,
                       "count": count})
    excluded = count_or_none(fields.get("excluded_noise_events"))
    total = count_or_none(fields.get("total_events"))
    if excluded is None or total is None:
        _refuse()
    # dashboard-check-b: items + excluded noise are part of
    # the total; a smaller total is a fabricated verdict.
    if total < excluded + sum(item["count"] for item in judged):
        _refuse()
    return {"items": judged, "excluded_noise_events": excluded,
            "total_events": total}


# --- Superset audit (queue 105, 2026-12-29): dashboard query
# judgement. Apache Superset (Apache-2.0 design) explores SQL
# data with no-code chart builder + SQL Lab, row-level security
# and many database connectors. Jarvis judgement for any data
# dashboard query is stricter: the owner explicitly selects the
# source (no default datasource), the query is read-only, rows
# and timeout are bounded, results are labelled with source
# and time, and data never mixes across Spaces. Garbage reads
# None, never runs.

_SOURCE_RE = _re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
MAX_QUERY_ROWS = 10_000
MAX_QUERY_TIMEOUT_SECONDS = 60


def judged_dashboard_query(source=None, owner_selected=None,
                           read_only=None, row_limit=None,
                           timeout_seconds=None,
                           space_isolated=None, labelled=None):
    """Named verdict for running one dashboard query.

    Exact source token, exact bools, exact int bounds.
    Anything else -> None.
    """
    if type(source) is not str or not _SOURCE_RE.fullmatch(source):
        return None
    flags = (owner_selected, read_only, space_isolated, labelled)
    if any(type(v) is not bool for v in flags):
        return None
    if type(row_limit) is not int \
            or type(timeout_seconds) is not int:
        return None
    if not owner_selected:
        return "refuse_no_owner_selected_source"
    if not read_only:
        return "refuse_write_query"
    if not 1 <= row_limit <= MAX_QUERY_ROWS:
        return "refuse_unbounded_rows"
    if not 1 <= timeout_seconds <= MAX_QUERY_TIMEOUT_SECONDS:
        return "refuse_unbounded_timeout"
    if not space_isolated:
        return "refuse_cross_space_mix"
    if not labelled:
        return "refuse_unlabelled_result"
    return "allow_query"


def dashboard_query_may_run(**kwargs):
    return judged_dashboard_query(**kwargs) == "allow_query"
