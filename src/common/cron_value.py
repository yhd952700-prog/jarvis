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
    if any((unicodedata.category(char) in ("Cc", "Cs", "Cf")
            and not char.isspace())
           or unicodedata.category(char) in ("Zl", "Zp")
           or char == "\u034f"
           or "\ufe00" <= char <= "\ufe0f"
           or "\U000e0100" <= char <= "\U000e01ef"
           # cron-check-f: noncharacters are invisible shadow
           # spellings too, never a stored identity.
           or "\ufdd0" <= char <= "\ufdef"
           or ord(char) & 0xFFFE == 0xFFFE
           # cron-check-h: private-use / unassigned codepoints and
           # invisible fillers are shadow spellings too.
           or unicodedata.category(char) in ("Co", "Cn")
           or char in ("\u115f", "\u1160", "\u2800",
                       "\u3164", "\uffa0")
           for char in value):
        return None
    # cron-check-f: combining marks are never part of a cron
    # expression or IANA name; on a base they are a shadow
    # spelling, alone a pure-invisible field.
    if any(unicodedata.category(char) in ("Mn", "Me")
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


def cron_expr_or_none(value: Any) -> Optional[str]:
    """Bounded cron expression text, or None.

    Shape only: 5-field/validity judgement stays with croniter in
    ``CronSchedule``. Whitespace is collapsed to the canonical
    single-space form that gets stored.
    """
    if _clean_text(value) is None:
        return None
    expr = " ".join(value.split())
    if not expr or len(expr) > MAX_CRON_EXPR_CHARS:
        return None
    return expr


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


def flag_or_none(value: Any) -> Optional[bool]:
    """Canonical stored flag: real bool or int 0/1, else None.

    ``"false"``/``2``/``1.0`` are not canonical; callers fail
    closed (enabled/auto_run read False) instead of ``bool()``
    turning a stored "off" into on.
    """
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    return None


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
        if not segment or segment in (".", "..") \
                or not segment[0].isascii() \
                or not segment[0].isalnum() \
                or segment.endswith(".") \
                or any(
                    not (char.isascii()
                         and (char.isalnum() or char in "_+-."))
                    for char in segment):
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


def judged_cron_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_cron_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_cron_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def cron_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "routines schedule core refused"
    return parts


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
    if decision in ("due", "catch_up_once", "skip"):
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
    if type(in_window) is not bool or reason not in (
            "ok", "all_day", "invalid_timezone", "invalid_window"):
        return None
    if reason != "ok" and in_window is not True:
        return None
    return {"in_window": in_window, "reason": reason}


def judged_preset_cron(verdict: Any) -> Optional[str]:
    """Canonical preset cron (or @once), else None."""
    if _exact_verdict(verdict, {"cron"}) is None:
        return None
    text = verdict["cron"]
    if text == "@once":
        return text
    judged = cron_expr_or_none(text)
    if judged is None or judged != text \
            or len(text.split()) != 5:
        return None
    # Field charset / name shape (same product contract as
    # CronSchedule; croniter validity stays with croniter).
    names = {"jan", "feb", "mar", "apr", "may", "jun", "jul",
             "aug", "sep", "oct", "nov", "dec", "sun", "mon",
             "tue", "wed", "thu", "fri", "sat"}
    for field in text.split():
        if any(char not in
               "0123456789abcdefghijklmnopqrstuvwxyz"
               "ABCDEFGHIJKLMNOPQRSTUVWXYZ*,/-"
               for char in field):
            return None
        letters = ""
        for char in field + " ":
            if char.isalpha():
                letters += char.lower()
                continue
            if letters and letters not in names:
                return None
            letters = ""
    return text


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
    if one_shot and cron_count != 1:
        return None
    if mixed and cron_count <= 1:
        return None
    if uneven is not None:
        if cron_count != 1 or _exact_verdict(
                uneven, {"freq", "n", "unit", "time", "cron"}) is None:
            return None
        limits = {"minutes": 59, "hours": 23, "days": 31}
        if uneven["freq"] != "Interval" \
                or uneven["unit"] not in limits \
                or type(uneven["n"]) is not int \
                or not 1 <= uneven["n"] <= limits[uneven["unit"]] \
                or _clean_text(uneven["time"]) is None \
                or not uneven["time"] \
                or len(uneven["time"]) > 32 \
                or (uneven["cron"] != ""
                    and judged_preset_cron(
                        {"cron": uneven["cron"]}) is None):
            return None
        uneven = dict(uneven)
    return {"one_shot": one_shot, "mixed_one_shot": mixed,
            "uneven": uneven}
