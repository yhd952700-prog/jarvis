"""Cron / routine timing shape judgement (cron-check 2026-12-26).

croniter remains the sole authority for cron expression validity,
matching and next-fire computation (see ``src/tasks/routines.py``).
This module only judges the *shape* around it, the surfaces that
previously had no judgement at all:

* expression length -- the gateway create model caps ``schedule``
  at 100 chars, but update/import/store paths accepted unbounded
  expressions (a 4000-char list expression was stored and re-parsed
  on every tick) and error messages echoed the whole field back;
* stored epoch moments -- ``next_run_at='garbage'`` crashed the
  whole ``run_due`` tick (one bad row starved every routine),
  ``inf`` never fired and never surfaced, garbage occurrence /
  ``after`` values crashed ``fire_scheduled_routine`` /
  ``next_routine_fire`` instead of failing closed;
* stored flags -- ``enabled='false'`` / ``auto_run='false'`` read
  back through ``bool()`` as True, so a stored "off" routine ran;
* timezone names -- unbounded, untrimmed, non-string values reached
  ``ZoneInfo`` and error text verbatim.

Canonical stored shape only (same口径 as ``tray_value``): flags are
real bools or int 0/1, epochs are finite int/float seconds in a
sane range, names are bounded single tokens. Anything else reads
as invalid/unknown -- never coerced, never truncated into validity.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional
from src.common.policy_value import stored_flag_or_none as _stored_flag_or_none, DOT_SEGMENTS, CONTROL_FORMAT_SURROGATE_CATEGORIES
from src.common.policy_value import LINE_PARAGRAPH_SEPARATOR_CATEGORIES
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_cron_method = _failure_method_or_none

#: Raw input cap before any split/strip: canonical stored forms
#: are <=100 chars, so a megabyte of padding is garbage, not a
#: schedule -- refuse before materialising token lists.
MAX_RAW_TEXT_CHARS = 1000


def _clean_text(value: Any) -> Optional[str]:
    """Exact bounded text without secret/bidi/surrogate shapes."""
    if type(value) is not str or len(value) > MAX_RAW_TEXT_CHARS:
        return None
    # cron-check-e: Zl/Zp line/paragraph separators, CGJ and
    # variation selectors are invisible shadow spellings of the
    # same visual name/expression -- refuse, never canonicalise
    # them away into a stored identity.
    if any((unicodedata.category(char) in CONTROL_FORMAT_SURROGATE_CATEGORIES
            and not char.isspace())
           or unicodedata.category(char) in LINE_PARAGRAPH_SEPARATOR_CATEGORIES
           or char == "\u034f"
           or "\ufe00" <= char <= "\ufe0f"
           or "\U000e0100" <= char <= "\U000e01ef"
           # cron-check-f: noncharacters are invisible shadow
           # spellings too, never a stored identity.
           or "\ufdd0" <= char <= "\ufdef"
           or ord(char) & 0xFFFE == 0xFFFE
           # cron-check-h: private-use / unassigned codepoints and
           # invisible fillers are shadow spellings too.
           or unicodedata.category(char) in UNASSIGNED_PRIVATE_CATEGORIES
           or char in ("\u115f", "\u1160", "\u2800",
                       "\u3164", "\uffa0")
           for char in value):
        return None
    # cron-check-f: combining marks are never part of a cron
    # expression or IANA name; on a base they are a shadow
    # spelling, alone a pure-invisible field.
    if any(unicodedata.category(char) in NONSPACING_ENCLOSING_MARK_CATEGORIES
           for char in value):
        return None
    # cron-check-h: encoded / punctuation-split secret shapes
    # delegate the distill sole authority; the local redaction
    # check missed them.
    from src.common.distill_value import secret_shaped
    if secret_shaped(value):
        return None
    # cron-check-f: whitespace-split secret ("sk- <token>")
    # reassembles verbatim in stored/error text; judge the
    # compact spelling too.
    compact = "".join(value.split())
    if compact != value and secret_shaped(compact):
        return None
    return value


#: Gateway create contract (RoutineCreateRequest.schedule).
MAX_CRON_EXPR_CHARS = 100
MAX_TIMEZONE_CHARS = 100
#: 1970-01-01 .. 2100-01-01 UTC. Leap-day routines reach ~4 years
#: out; anything beyond is malformed by construction, and
#: ``datetime.fromtimestamp`` on inf/huge values crashes the tick.
MIN_EPOCH_SECONDS = 0.0
MAX_EPOCH_SECONDS = 4102444800.0


_MONTH_NAMES = {name: i + 1 for i, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun",
     "jul", "aug", "sep", "oct", "nov", "dec"))}
_DOW_NAMES = {name: i for i, name in enumerate(
    ("sun", "mon", "tue", "wed", "thu", "fri", "sat"))}
_FIELD_BOUNDS = ((0, 59, {}), (0, 23, {}), (1, 31, {}),
                 (1, 12, _MONTH_NAMES), (0, 7, _DOW_NAMES))
_MONTH_MAX_DAY = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _field_value(token: str, lo: int, hi: int,
                 names: dict) -> Optional[int]:
    if type(lo) is not int or type(hi) is not int:
        return None
    if token.lower() in names:
        return names[token.lower()]
    if not token.isascii() or not token.isdigit() or len(token) > 2:
        return None
    number = int(token)
    return number if lo <= number <= hi else None


def _field_values(field: str, lo: int, hi: int,
                  names: dict) -> Optional[set]:
    """Values a cron field can take, or None when malformed.

    cron-check-i: range/step/name judgement was missing, so
    ``99 99 99 99 99`` / ``*/0`` / ``jan2`` preset verdicts and
    stored schedules rode through as canonical. Wrap ranges
    (``fri-sun``, ``10-1``) keep the croniter contract.
    """
    if type(lo) is not int or type(hi) is not int:
        return None
    values: set = set()
    for item in field.split(","):
        if not item:
            return None
        base, slash, step_text = item.partition("/")
        step = 1
        if slash:
            if not step_text.isascii() or not step_text.isdigit() \
                    or len(step_text) > 4 or int(step_text) < 1:
                return None
            step = int(step_text)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            first, _, last = base.partition("-")
            start = _field_value(first, lo, hi, names)
            end = _field_value(last, lo, hi, names)
            if start is None or end is None:
                return None
        else:
            start = _field_value(base, lo, hi, names)
            if start is None:
                return None
            end = hi if slash else start
        span = list(range(start, end + 1)) if start <= end else \
            list(range(start, hi + 1)) + list(range(lo, end + 1))
        values.update(span[::step])
    return values or None


def cron_expr_or_none(value: Any) -> Optional[str]:
    """Canonical 5-field cron expression text, or None.

    Whitespace is collapsed to the single-space stored form.
    Field ranges/steps/names are judged here (cron-check-i);
    impossible month days (Feb 30) stay a calendar verdict for
    ``CronSchedule.next_after`` (bad_cron) and the preset face,
    calendar matching stays with croniter in ``CronSchedule``.
    """
    if _clean_text(value) is None:
        return None
    expr = " ".join(value.split())
    if not expr or len(expr) > MAX_CRON_EXPR_CHARS:
        return None
    fields = expr.split()
    if len(fields) != 5:
        return None
    judged = [_field_values(field, lo, hi, names)
              for field, (lo, hi, names)
              in zip(fields, _FIELD_BOUNDS)]
    if any(values is None for values in judged):
        return None
    return expr


def _impossible_month_day(expr: str) -> bool:
    """Feb 30 / Apr 31 with unrestricted weekday can never fire;
    with a weekday restriction the weekday side still fires
    (cron OR semantics). Preset verdicts refuse it outright."""
    fields = expr.split()
    if len(fields) != 5 or fields[4] != "*" \
            or fields[2] == "*" or fields[3] == "*":
        return False
    days = _field_values(fields[2], 1, 31, {})
    months = _field_values(fields[3], 1, 12, _MONTH_NAMES)
    if not days or not months:
        return False
    return not any(day <= _MONTH_MAX_DAY[month - 1]
                   for day in days for month in months)


def epoch_or_none(value: Any) -> Optional[float]:
    """Stored epoch seconds, or None when missing/invalid.

    Bool is never a moment; numeric strings are not the canonical
    stored shape (REAL column) and read invalid, so a garbage row
    is skipped and surfaced instead of crashing or firing.
    """
    if type(value) not in (int, float):
        return None
    from .timestamp_value import judged_epoch

    moment = judged_epoch(
        value, minimum=MIN_EPOCH_SECONDS, maximum=MAX_EPOCH_SECONDS)
    if moment is None:
        return None
    # cron-check-f: -0.0 is not a canonical stored moment.
    return moment + 0.0 if moment == 0 else moment


flag_or_none = _stored_flag_or_none  # sole authority (ci-other-cluster-b13)


def timezone_name_or_none(value: Any) -> Optional[str]:
    """Bounded IANA timezone name (trimmed), or None.

    Existence judgement stays with ``ZoneInfo`` in
    ``resolve_timezone``; this only bounds the shape so garbage
    never reaches it or error text verbatim.
    """
    if _clean_text(value) is None:
        return None
    name = value.strip()
    if not name or len(name) > MAX_TIMEZONE_CHARS:
        return None
    if any(char.isspace() or ord(char) < 32 for char in name):
        return None
    # cron-check-e: path shapes are not timezone names. Traversal,
    # absolute, backslash, empty/dot segments previously passed
    # the shape gate and rode into ZoneInfo / error text verbatim;
    # existence judgement stays with ZoneInfo.
    for segment in name.split("/"):
        if not segment or segment in DOT_SEGMENTS \
                or not segment[0].isascii() \
                or not segment[0].isalnum() \
                or segment.endswith(".") \
                or any(
                    not (char.isascii()
                         and (char.isalnum() or char in "_+-."))
                    for char in segment):
            return None
    # cron-check-j: labelled bank/pin text is not a timezone
    # name; judgement delegates the mascot labelled authority.
    from src.common.mascot_value import _labelled_bad_text
    if _labelled_bad_text(name):
        return None
    return name


__all__ = [
    "MAX_CRON_EXPR_CHARS",
    "MAX_EPOCH_SECONDS",
    "MAX_TIMEZONE_CHARS",
    "MIN_EPOCH_SECONDS",
    "MAX_EPOCH_MS",
    "cron_error_parts",
    "cron_expr_or_none",
    "cron_verdict_text",
    "judged_cron_method",
    "judged_cron_params",
    "judged_cron_space",
    "judged_classify_schedule",
    "judged_epoch_ms",
    "judged_cron_format_text",
    "judged_execution_window",
    "judged_missed_decision",
    "judged_preset_cron",
    "judged_tick_verdict",
    "epoch_or_none",
    "flag_or_none",
    "timezone_name_or_none",
]


# --- cron-check-b 2026-12-27: dual-engine contract shapes ---
# Judged in this sole authority, delegating failure_value;
# no second copy. Garbage never rides IPC / errors / verdicts.

MAX_EPOCH_MS = int(MAX_EPOCH_SECONDS * 1000)


def _second_identity_text(text: str) -> bool:
    """Space-token / variant / wrapped / pipe second identity.

    cron-check-k: ``alice•bob`` / ``alice|bob`` posed beside
    the bare Space, ``teacher account:alice`` / ``team nu11``
    rode params keys/values and format text, and ``【alice】``
    rode format text, while retention/registry/report faces
    already refused them. Judgement delegates the mascot
    space-token and retention variant authorities; the pipe
    shape follows registry-check-m. Prose (``modern • calm``
    / ``bank account explained``) keeps.
    """
    import re
    from src.common.mascot_value import (
        _space_token_identity_refused)
    from src.common.retention_value import (
        _variant_or_wrapped_identity)
    return _space_token_identity_refused(text) \
        or _variant_or_wrapped_identity(text) \
        or re.search(r"[A-Za-z0-9][|│¦‖][A-Za-z0-9]",
                     text) is not None


def judged_cron_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    if judged is None:
        return None
    # cron-check-j: synonym/leet namespace spellings
    # (4ccount:alice) posed beside the bare Space identity;
    # judgement delegates the mascot namespace authority.
    from src.common.mascot_value import _synonym_namespace_refused
    if _synonym_namespace_refused(judged):
        return None
    if _second_identity_text(judged):
        return None
    return judged


def _cron_params_clean(value: Any, depth: int = 0) -> Any:
    """Drop sensitive keys / labelled values / shadow keys.

    cron-check-j: bank_account/pin_code/magic_link keys and
    labelled bank/pin values rode IPC params beside the clean
    facts, and leet/case shadow keys (4uthor beside author)
    posed as a second param identity. Judgement delegates the
    mascot sensitive-key/labelled authorities and the
    retention shadow fold; first spelling wins, bare email
    and prose keep.
    """
    from src.common.mascot_value import (
        _labelled_bad_text, _secret_key)
    if depth > 8:
        return None
    if type(value) is dict:
        from src.common.retention_value import shadow_word
        result = {}
        seen: set = set()
        for key, item in value.items():
            if type(key) is not str:
                continue
            # cron-check-k: space-token / variant keys are a
            # second param identity, never a clean fact.
            if _second_identity_text(key):
                continue
            # Bare email under its own key is an identity, not
            # a credential (principal keep list).
            import re
            bare_email = key.casefold() == "email" \
                and type(item) is str and re.fullmatch(
                    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+"
                    r"\.[A-Za-z]{2,}", item) is not None \
                and not _labelled_bad_text(item)
            if _secret_key(key, item) and not bare_email:
                continue
            folded = shadow_word(key)
            if folded in seen:
                continue
            cleaned = _cron_params_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            seen.add(folded)
            result[key] = cleaned
        return result
    if type(value) is list:
        result = []
        for item in value:
            cleaned = _cron_params_clean(item, depth + 1)
            if cleaned is None and item is not None:
                continue
            result.append(cleaned)
        return result
    if type(value) is str and (
            _labelled_bad_text(value)
            or _second_identity_text(value)):
        return None
    return value


def judged_cron_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    judged = failure_params_or_none(value)
    if judged is None:
        return None
    return _cron_params_clean(judged)


def cron_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'routines schedule core refused')


def cron_verdict_text(verdict: Any, key: str) -> str:
    from src.common.failure_value import failure_verdict_text
    return failure_verdict_text(verdict, key)


def judged_epoch_ms(value: Any) -> Optional[int]:
    """Bounded epoch milliseconds: real int (or integral finite
    float) in 1970..2100; bool/str/container/inf read None."""
    if type(value) is float:
        if not value.is_integer():
            return None
        value = int(value)
    if type(value) is not int:
        return None
    return value if 0 <= value <= MAX_EPOCH_MS else None


# --- cron-check-c 2026-12-27: tick-trigger verdict backfill ---
# TS core (tick-trigger-judgement.ts) stays judgement authority;
# this only reconciles its verdict against staged facts so a
# tampered/garbage verdict cannot accept a negative interval,
# swallow a real tick error, fake running, drop a live scheduler
# without shutdown, or ride secret shapes into status.

_TICK_START_PLAN = {
    "action": "start",
    "job_defaults": {
        "max_instances": 1,
        "coalesce": True,
        "misfire_grace_time": None,
    },
    "replace_existing": True,
    "next_run": "now_utc",
    "listener_event": "job_error",
    "trigger_kind": "interval",
}


#: Largest tick interval APScheduler/timedelta can represent
#: (timedelta max is 999999999 days); beyond it the trigger
#: construction overflows instead of ticking.
MAX_TICK_INTERVAL_SECONDS = 86400.0 * 999999999


def _tick_interval_or_none(value: Any) -> Optional[float]:
    """Exact finite positive tick interval, else None.

    cron-check-e: a giant int crashed ``math.isfinite`` with
    OverflowError and a 1e308 interval was accepted only to
    overflow timedelta at trigger construction.
    """
    if type(value) is int:
        if value <= 0 or value.bit_length() > 63:
            return None
        value = float(value)
    if type(value) is not float:
        return None
    import math
    # cron-check-h: below timedelta resolution (1us) the
    # interval rounds to zero and the trigger busy-loops.
    if not math.isfinite(value) or value < 1e-6 \
            or value > MAX_TICK_INTERVAL_SECONDS:
        return None
    return value


def _tick_error_fact(facts: dict, key: str) -> Optional[bool]:
    """Staged probe-error fact: type-name str, None, else invalid.

    cron-check-e: truthiness of a garbage/evil fact ran its
    ``__bool__`` hook and crashed the judgement; staged facts
    are exact (``_err`` yields a type name or None).
    """
    value = facts.get(key)
    if value is None:
        return False
    # cron-check-f: staged error facts are exception type names
    # (_err); a secret/giant/garbage string is not one and must
    # not be read as a real probe error.
    if type(value) is str and 0 < len(value) <= 128 \
            and value[0].isascii() and value[0].isalpha() \
            and all(char.isascii()
                    and (char.isalnum() or char in "_.")
                    for char in value):
        return True
    return None


def _tick_bool_fact(facts: dict, key: str) -> Optional[bool]:
    """Staged bool fact: exact bool, missing reads False.

    cron-check-f: garbage ("yes"/1) previously read False, so a
    present scheduler could be judged noop / not running /
    synthesized instead of failing closed. The producer stages
    exact bools only.
    """
    value = facts.get(key)
    if value is None:
        return False
    if type(value) is bool:
        return value
    return None


def _tick_exact(verdict: Any, expected: dict) -> Optional[dict]:
    # cron-check-f: exact str keys first -- set()/lookup on evil
    # str-subclass keys ran their hash/eq hooks and crashed.
    if type(verdict) is not dict \
            or any(type(key) is not str for key in verdict) \
            or set(verdict) != set(expected):
        return None
    for key, want in expected.items():
        got = verdict[key]
        if type(want) is dict:
            if _tick_exact(got, want) is None:
                return None
        elif type(want) is float and type(got) in (int, float):
            if type(got) is int and got.bit_length() > 63:
                return None
            if float(got) != want:
                return None
        elif type(got) is not type(want) or got != want:
            return None
    # Judged copy, never the caller's dict: mutating the verdict
    # after judgement must not rewrite the accepted plan.
    import copy
    return copy.deepcopy(expected)


def judged_tick_verdict(method: Any, verdict: Any,
                        facts: Any) -> Optional[dict]:
    """Exact TS verdict for staged facts, else None (fail closed)."""
    if type(method) is not str or type(facts) is not dict \
            or any(type(key) is not str for key in facts):
        return None
    # cron-check-h: shadow/extra staged facts beside the exact
    # ones are a tampered staging, never silently ignored.
    known_facts = {
        "interval": {"float_error", "value"},
        "start_plan": {"scheduler_present"},
        "version_source": {"version_error", "truthy"},
        "job_error": {"exception_error", "truthy", "is_cancelled"},
        "shutdown_plan": {"scheduler_present"},
        "running": {"running_error", "scheduler_present",
                    "running_truthy"},
        "status": {"jobs_error", "job_probe_error", "running_error",
                   "scheduler_present", "running_truthy",
                   "version_truthy", "interval", "jobs"},
    }
    if method not in known_facts \
            or not set(facts) <= known_facts[method]:
        return None
    if method == "interval":
        error = _tick_error_fact(facts, "float_error")
        if error is None:
            return None
        if error:
            return _tick_exact(verdict,
                               {"action": "raise", "source": "float"})
        value = facts.get("value")
        if type(value) not in (int, float):
            return None
        interval = _tick_interval_or_none(value)
        if interval is None:
            return _tick_exact(verdict, {"action": "raise_value"})
        return _tick_exact(
            verdict, {"action": "accept", "interval": interval})
    if method == "start_plan":
        if facts.get("scheduler_present") is True:
            return _tick_exact(verdict,
                               {"action": "raise_already_started"})
        if facts.get("scheduler_present") is not False:
            return None
        return _tick_exact(verdict, dict(_TICK_START_PLAN))
    if method == "version_source":
        error = _tick_error_fact(facts, "version_error")
        if error is None:
            return None
        if error:
            return _tick_exact(verdict,
                               {"action": "raise", "source": "version"})
        truthy = _tick_bool_fact(facts, "truthy")
        if truthy is None:
            return None
        return _tick_exact(verdict, {
            "source": "version" if truthy else "empty"})
    if method == "job_error":
        error = _tick_error_fact(facts, "exception_error")
        if error is None:
            return None
        if error:
            return _tick_exact(verdict,
                               {"action": "raise", "source": "exception"})
        truthy = _tick_bool_fact(facts, "truthy")
        cancelled = _tick_bool_fact(facts, "is_cancelled")
        if truthy is None or cancelled is None:
            return None
        if not truthy:
            return _tick_exact(verdict, {"action": "synthesize"})
        if cancelled:
            return _tick_exact(verdict, {"action": "ignore_cancelled"})
        return _tick_exact(verdict, {"action": "report"})
    if method == "shutdown_plan":
        present = _tick_bool_fact(facts, "scheduler_present")
        if present is None:
            return None
        return _tick_exact(verdict, {
            "action": "shutdown" if present else "noop"})
    if method == "running":
        error = _tick_error_fact(facts, "running_error")
        if error is None:
            return None
        if error:
            return _tick_exact(verdict,
                               {"action": "raise", "source": "running"})
        present = _tick_bool_fact(facts, "scheduler_present")
        running = _tick_bool_fact(facts, "running_truthy")
        if present is None or running is None:
            return None
        return _tick_exact(verdict, {"running": bool(
            present and running)})
    if method == "status":
        for key, source in (("jobs_error", "jobs"),
                            ("job_probe_error", "job_probe"),
                            ("running_error", "running")):
            error = _tick_error_fact(facts, key)
            if error is None:
                return None
            if error:
                return _tick_exact(
                    verdict, {"action": "raise", "source": source})
        jobs = facts.get("jobs")
        if type(jobs) is not list or len(jobs) > 10000:
            return None
        interval = _tick_interval_or_none(facts.get("interval"))
        if interval is None:
            return None
        present = _tick_bool_fact(facts, "scheduler_present")
        running = _tick_bool_fact(facts, "running_truthy")
        version = _tick_bool_fact(facts, "version_truthy")
        if present is None or running is None or version is None:
            return None
        next_index = None
        for index, job in enumerate(jobs):
            if type(job) is not dict \
                    or any(type(key) is not str for key in job) \
                    or not set(job) <= {"id_is_tick",
                                        "next_run_present"}:
                return None
            is_tick = _tick_bool_fact(job, "id_is_tick")
            has_next = _tick_bool_fact(job, "next_run_present")
            if is_tick is None or has_next is None:
                return None
            if is_tick and has_next:
                next_index = index
        return _tick_exact(verdict, {
            "engine": "apscheduler",
            "version_source": "version" if version else "empty",
            "running": bool(present and running),
            "interval_seconds": interval,
            "job_count": len(jobs),
            "next_run_index": next_index,
        })
    return None


# --- cron-check-h 2026-12-28: schedule facade verdict shapes ---
# TS core stays judgement authority; these only reconcile its
# verdicts so a tampered/garbage verdict cannot read as due /
# in-window / classified, or ride secret shapes to callers.


def _exact_verdict(verdict: Any, keys: set) -> Optional[dict]:
    if type(verdict) is not dict \
            or any(type(key) is not str for key in verdict) \
            or set(verdict) != keys:
        return None
    return verdict


def judged_missed_decision(verdict: Any) -> Optional[str]:
    """Exact missed-run decision, else None (fail closed).

    A garbage/shadow decision previously rode through and the
    caller treated anything but "skip" as due to execute.
    """
    if _exact_verdict(verdict, {"decision"}) is None:
        return None
    decision = verdict["decision"]
    # cron-check-j: exact str only -- an evil eq hook read as
    # "due" and rode to the caller as the decision object.
    if type(decision) is str and decision in (
            "due", "catch_up_once", "skip"):
        return decision
    return None


def judged_execution_window(verdict: Any) -> Optional[dict]:
    """Exact execution-window verdict copy, else None.

    ``in_window="false"`` previously read True through bool();
    invalid/all-day reasons are in-window by TS contract, so a
    False beside them is an inconsistent verdict.
    """
    if _exact_verdict(verdict, {"in_window", "reason"}) is None:
        return None
    in_window = verdict["in_window"]
    reason = verdict["reason"]
    if type(in_window) is not bool or type(reason) is not str \
            or reason not in (
                "ok", "all_day", "invalid_timezone",
                "invalid_window"):
        return None
    if reason != "ok" and in_window is not True:
        return None
    return {"in_window": in_window, "reason": reason}


def judged_preset_cron(verdict: Any) -> Optional[str]:
    """Canonical preset cron (or @once), else None."""
    if _exact_verdict(verdict, {"cron"}) is None:
        return None
    text = verdict["cron"]
    if type(text) is not str:
        return None
    if text == "@once":
        return text
    judged = cron_expr_or_none(text)
    if judged is None or judged != text \
            or _impossible_month_day(text):
        return None
    return text


def _uneven_time_ok(value: Any) -> bool:
    """Uneven-schedule clock text: ``HH:MM`` 24h or ``H:MM AM/PM``.

    The TS core emits the 12-hour form (``9:00 AM``); a bare
    ``8:00`` is neither canonical form and stays refused.
    """
    if type(value) is not str:
        return False
    text = value
    meridiem = text.endswith((" AM", " PM"))
    if meridiem:
        text = text[:-3]
    hour, colon, minute = text.partition(":")
    if not colon or len(minute) != 2 \
            or not hour.isascii() or not hour.isdigit() \
            or not minute.isascii() or not minute.isdigit() \
            or int(minute) > 59:
        return False
    if meridiem:
        return len(hour) <= 2 and 1 <= int(hour) <= 12
    return len(hour) == 2 and int(hour) <= 23


def judged_classify_schedule(verdict: Any,
                             cron_count: Any) -> Optional[dict]:
    """Exact classify verdict copy reconciled with cron count."""
    if type(cron_count) is not int or cron_count < 0:
        return None
    if _exact_verdict(
            verdict, {"one_shot", "mixed_one_shot", "uneven"}) is None:
        return None
    one_shot = verdict["one_shot"]
    mixed = verdict["mixed_one_shot"]
    uneven = verdict["uneven"]
    if type(one_shot) is not bool or type(mixed) is not bool:
        return None
    if one_shot and mixed:
        return None
    if uneven is not None and (one_shot or mixed):
        return None
    if one_shot and cron_count != 1:
        return None
    if mixed and cron_count <= 1:
        return None
    if uneven is not None:
        if cron_count != 1 or _exact_verdict(
                uneven, {"freq", "n", "unit", "time", "cron"}) is None:
            return None
        limits = {"minutes": 59, "hours": 23, "days": 31}
        if type(uneven["freq"]) is not str \
                or uneven["freq"] != "Interval" \
                or type(uneven["unit"]) is not str \
                or uneven["unit"] not in limits \
                or type(uneven["n"]) is not int \
                or not 1 <= uneven["n"] <= limits[uneven["unit"]] \
                or not _uneven_time_ok(uneven["time"]):
            return None
        # cron-check-j: uneven is a definition, not a label --
        # an even step (5 minutes divides 60, 6 hours divides
        # 24, 1 day) resets at the field boundary and the TS
        # core never emits it as uneven; @once / a cron that
        # does not spell the same n/unit is a tampered verdict.
        n, unit, cron = uneven["n"], uneven["unit"], uneven["cron"]
        if (unit == "minutes" and 60 % n == 0) \
                or (unit == "hours" and 24 % n == 0) \
                or (unit == "days" and n == 1):
            return None
        interval_cron = {
            "minutes": f"*/{n} * * * *",
            "hours": f"0 */{n} * * *",
            "days": f"0 0 */{n} * *",
        }[unit]
        if type(cron) is not str or cron not in ("", interval_cron):
            return None
        uneven = dict(uneven)
    return {"one_shot": one_shot, "mixed_one_shot": mixed,
            "uneven": uneven}


def judged_cron_format_text(verdict: Any) -> Optional[str]:
    """Exact format_cron verdict text, else None.

    cron-check-i: any bounded text rode through, including
    injection-shaped ``alice;bob <script>`` descriptions.
    """
    if _exact_verdict(verdict, {"text"}) is None:
        return None
    text = verdict["text"]
    if _clean_text(text) is None or not text.strip() \
            or len(text) > 500 or text != text.strip() \
            or any(char in "<>;|&`$\\" for char in text):
        return None
    # cron-check-j: labelled bank/pin/PII text rode the
    # description face; judgement delegates the mascot
    # labelled authority, bare email/prose keep.
    from src.common.mascot_value import _labelled_bad_text
    if _labelled_bad_text(text) or _second_identity_text(text):
        return None
    return text
