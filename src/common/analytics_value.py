"""Analytics shape judgement (analytics-check 2026-12-27).

Single authority for the duckdb usage-analytics faces in
``analytics_query``.  The old input face str()-ified whatever
arrived: container created_at/model/actor/space landed as repr
(secret riding into the analytics table and back out in daily
rows), ``tokens_in=True`` counted 1, negative tokens subtracted
from totals, string/float tokens were coerced/truncated, huge
tokens overflowed, NaN/negative/string cost poisoned sums, a
container ``space_id`` filter and duckdb ``__version__`` echoed
as repr, bare-string rows crashed with the exception text in
the failure reason, and row count was unbounded.

Label/space caps delegate to the existing usage authority
(``usage_value``); this module only names the analytics row
shape, token/cost cleaning and result judgement.  Stored
garbage is cleaned on read (non-dict rows skipped, garbage
fields read empty/0/unpriced), never str()-ified; a garbage
container or space filter refuses fail-closed.

Residual (analytics-check-b): secret/bidi/surrogate text and
evil str subclasses (strip/lower forging model/space) rode,
garbage created_at grouped as a fake date, giant-int cost
crashed float(), and a tampered verdict that did not reconcile
(row total, unpriced, duplicates, totals vs daily sums, p95)
rode whole.  Labels are exact-str only here (the usage label
authority still trims/caps), created_at must carry a real
date, and the verdict must reconcile or read None.

Residual (analytics-check-d): namespace/reserved
(``agent:``/``bot:``/``space:``/``human/``/``owner:``...)
and Windows-alias/colon/encoded actor/Space spellings were
second identities beside the bare name, PUA/enclosing/
leading-mark glyphs rode labels, and a verdict with more
calls than the row cap (or per-call tokens past the stored
cap) reconciled impossible.  Reserved judgement delegates
to ``principal_names.reserved_principal_identity``, Windows
stem to ``path_value``, colon/encoded/leading-mark to
``grant_value``; model scope colon/slash keeps.

Residual (analytics-check-c): fullwidth/NBSP/multi-space
spellings were second model/actor/Space identities (fullwidth
``global`` a fake Space), homoglyph/filler/noncharacter/
pure-punctuation/reserved and separator-split-secret labels
rode, shadow field keys hid or duplicated row fields, evil
keys ran eq hooks, fullwidth-digit/future/garbage-time
created_at grouped, and -0.0 money/p95 rode non-canonical.
Identity is NFKC one spelling here; shadow folding delegates
to ``principal_names.shadow_fold_text``, unsafe/split-secret/
shadow-field judgement to ``audit_value``.
"""
from __future__ import annotations

import datetime
import math
import unicodedata
from typing import Any, Optional

from src.common.audit_value import (
    _shadow_fields,
    _split_secret,
    _unsafe as _audit_unsafe,
)
from src.common.principal_names import (
    reserved_principal_identity, shadow_fold_text)
from src.common.usage_value import (
    MAX_STORED_TOKENS,
    usage_label_or_none,
    MAX_SUMMARY_EVENTS,
    MAX_SUMMARY_ROWS,
    MAX_USAGE_ID_CHARS,
    MAX_USAGE_MODEL_CHARS,
    MAX_USAGE_SPACE_CHARS,
)

MAX_ANALYTICS_ROWS = MAX_SUMMARY_EVENTS
MAX_ANALYTICS_DAILY = MAX_SUMMARY_ROWS
MAX_ANALYTICS_COST = 1e12
_CREATED_CHARS = 64
_VERSION_CHARS = 64


_UNSAFE_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
_RESERVED_PREFIXES = ("role:", "principal:", "human:")
_ROW_FIELDS = ("created_at", "model", "actor", "space_id",
               "tokens_in", "tokens_out", "cost")


def _unsafe(value: str) -> bool:
    for index, ch in enumerate(value):
        code = ord(ch)
        if _audit_unsafe(ch) \
                or unicodedata.category(ch) in _UNSAFE_CATEGORIES \
                or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xE0000 <= code <= 0xE007F \
                or code in (0x180B, 0x180C, 0x180D, 0x180F):
            # ZWNJ/ZWJ keep only between substance (Persian /
            # emoji joins); a joiner suffix is a shadow spelling.
            if ch in ("\u200c", "\u200d") and 0 < index < len(value) - 1 \
                    and value[index - 1] != " " \
                    and value[index + 1] != " ":
                continue
            return True
    return False


def _secret(value: str) -> bool:
    if _split_secret(value):
        return True
    compact = "".join(ch for ch in value if ch not in ".|:_/")
    return compact != value and _split_secret(compact)


def _shadow_spelling(value: str) -> bool:
    """Mixed-script homoglyph spelling; pure non-Latin keeps."""
    if not any(ch.isascii() and ch.isalpha() for ch in value):
        return False
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", value)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    return shadow_fold_text(value) != demarked


def _squashed(value: str) -> str:
    return "".join(shadow_fold_text(value).split())


def _exact_text(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > cap:
        return None
    if _unsafe(value) or _secret(value):
        return None
    return value


def analytics_label_or_none(value: Any, cap: int) -> Optional[str]:
    """Canonical analytics label; judgement delegates to the
    usage label authority (usage-check-e, one identity)."""
    return usage_label_or_none(value, cap)


def _label(value: Any, cap: int) -> Optional[str]:
    return analytics_label_or_none(value, cap)


def _shadow_glyph(text: str) -> bool:
    """PUA/unassigned/enclosing/leading-mark shadow spelling."""
    from src.common.grant_value import _leading_mark
    if _leading_mark(text):
        return True
    return any(unicodedata.category(ch) in ("Co", "Cn", "Me")
               for ch in text)


def _identity_label(value: Any, cap: int) -> Optional[str]:
    """Actor/Space identity: namespace/alias/encoded refuse.

    ``agent:alice`` beside ``alice`` (and ``CON``/``alice.``/
    ``alice%3aads`` beside their bare names) grouped as a
    second person/Space in the report while approval/member
    faces already refused them (analytics-check-d).
    """
    from src.common.grant_value import _encoded_shadow
    from src.common.path_value import _windows_alias_stem
    label = analytics_label_or_none(value, cap)
    if not label:
        return label
    if _shadow_glyph(label) or reserved_principal_identity(label) \
            or _windows_alias_stem(label) \
            or label.endswith(".") or "/" in label \
            or "\\" in label or ":" in label \
            or _encoded_shadow(label):
        return None
    return label


def _model_label(value: Any, cap: int) -> Optional[str]:
    label = analytics_label_or_none(value, cap)
    if label and _shadow_glyph(label):
        return None
    return label


def _space(value: Any) -> Optional[str]:
    space = _identity_label(value, MAX_USAGE_SPACE_CHARS)
    if space is None:
        return None
    # Fullwidth/NBSP ``global`` is the legacy bucket too.
    return "" if _squashed(space) == "global" else space


def _valid_date(text: str) -> bool:
    # ASCII digits only: fullwidth digits parsed via int() and
    # grouped as a shadow date beside the canonical one.
    if len(text) != 10 or text[4] != "-" or text[7] != "-" \
            or not text.replace("-", "").isascii() \
            or not text.replace("-", "").isdigit():
        return False
    try:
        day = datetime.date(int(text[:4]), int(text[5:7]),
                            int(text[8:]))
    except ValueError:
        return False
    # Future rows pin a fake fresh bucket; one day of timezone
    # slack, no more.
    latest = datetime.datetime.now(
        datetime.timezone.utc).date() + datetime.timedelta(days=1)
    return 1970 <= day.year and day <= latest


def _created(value: Any) -> str:
    text = _exact_text(value, _CREATED_CHARS)
    if not text or not _valid_date(text[:10]):
        return ""
    if len(text) > 10:
        if text[10] not in ("T", " "):
            return ""
        try:
            datetime.datetime.fromisoformat(
                text.replace("Z", "+00:00"))
        except ValueError:
            return ""
    return text


def analytics_error_name(exc: BaseException) -> str:
    """Exception class name safe to echo, else neutral.

    A secret-shaped/overlong class name (or a metaclass hook
    returning one) never rides into reason/log text.
    """
    try:
        name = type(exc).__name__
    except Exception:  # noqa: BLE001 - hook must not crash face
        return "Error"
    if type(name) is not str or not name or len(name) > 128:
        return "Error"
    name = unicodedata.normalize("NFKC", name)
    if _unsafe(name) or _shadow_spelling(name) or _secret(name):
        return "Error"
    if all(part.isidentifier() and len(part) <= 32
           for part in name.split(".")):
        return name
    return "Error"


def analytics_version(value: Any) -> str:
    """Engine version text: canonical bounded label, else empty."""
    return _model_label(value, _VERSION_CHARS) or ""


def analytics_space_or_none(value: Any) -> Optional[str]:
    """Space filter: None (all) or a judged space id.

    Garbage reads None only when the caller passed None; the
    sentinel for refusal is handled by ``analytics_space_ok``.
    """
    if value is None:
        return None
    return _space(value)


def analytics_space_ok(value: Any) -> bool:
    # Blank/global is not a Space filter: it used to select
    # the legacy '' bucket as if it were a real Space report.
    return value is None or bool(_space(value))


def _tokens(value: Any) -> int:
    if type(value) is int:
        return value if 0 <= value <= MAX_STORED_TOKENS else 0
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() \
            and 0 <= value <= MAX_STORED_TOKENS:
        return int(value)
    return 0


def _cost(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= MAX_ANALYTICS_COST:
        return None
    number = float(value)
    if not math.isfinite(number) \
            or not 0 <= number <= MAX_ANALYTICS_COST:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def analytics_rows_or_none(rows: Any) -> Optional[list]:
    """Judged insert tuples, or None to refuse fail-closed.

    Exact list/tuple only (bare string/dict/None refuse, never
    iterated per character/key), capped at the summary event
    bound the caller already enforces.  Non-dict rows are
    skipped; garbage fields clean to empty/0/unpriced.
    """
    if type(rows) not in (list, tuple) \
            or len(rows) > MAX_ANALYTICS_ROWS:
        return None
    out = []
    for row in rows:
        if type(row) is not dict:
            continue
        # Shadow field keys read the true field; exact+shadow
        # conflict or evil keys make the row garbage (skipped).
        fields = _shadow_fields(row, _ROW_FIELDS)
        if fields is None:
            continue
        created = _created(fields.get("created_at"))
        model = _model_label(fields.get("model"),
                             MAX_USAGE_MODEL_CHARS) or ""
        actor = _identity_label(fields.get("actor"),
                                MAX_USAGE_ID_CHARS) or ""
        space = _space(fields.get("space_id")) or ""
        out.append((created, model, actor, space,
                    _tokens(fields.get("tokens_in")),
                    _tokens(fields.get("tokens_out")),
                    _cost(fields.get("cost"))))
    return out


def _count(value: Any) -> Optional[int]:
    if type(value) is int:
        return value if 0 <= value <= 10 ** 15 else None
    if type(value) is float and math.isfinite(value) \
            and value.is_integer() and 0 <= value <= 10 ** 15:
        return int(value)
    return None


def _p95(value: Any) -> Optional[float]:
    # Per-call tokens: in+out, each capped at MAX_STORED_TOKENS.
    if type(value) not in (int, float):
        return None
    cap = 2 * MAX_STORED_TOKENS
    if type(value) is int and not 0 <= value <= cap:
        return None
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= cap:
        return None
    return number + 0.0


def analytics_result_or_none(totals: Any, daily: Any) -> Optional[dict]:
    """Judge duckdb aggregate output before it rides out.

    A tampered/fake engine result (container counts, negative
    or NaN money, secret-bearing model, unbounded daily rows)
    reads None so the caller reports unavailable, never echoes.
    The verdict must also reconcile: each daily row total is
    in+out, unpriced never exceeds calls, (date, model) never
    repeats, daily sums equal the totals, and p95 never
    exceeds the token total (absent only when calls is 0).
    """
    if type(totals) not in (list, tuple) or len(totals) != 5:
        return None
    calls = _count(totals[0])
    total_tokens = _count(totals[1])
    cost_known = _cost(totals[2])
    unpriced = _count(totals[3])
    p95_raw = totals[4]
    p95 = None if p95_raw is None else _p95(p95_raw)
    if None in (calls, total_tokens, cost_known, unpriced) \
            or (p95_raw is not None and p95 is None):
        return None
    if unpriced > calls or calls > MAX_ANALYTICS_ROWS \
            or total_tokens > calls * 2 * MAX_STORED_TOKENS:
        return None
    if calls == 0:
        if total_tokens or cost_known or unpriced \
                or p95 is not None:
            return None
    elif p95 is None or p95 > total_tokens:
        return None
    if type(daily) not in (list, tuple) \
            or len(daily) > MAX_ANALYTICS_DAILY:
        return None
    if bool(daily) != bool(calls):
        return None
    rows = []
    seen = set()
    sum_calls = sum_tokens = sum_unpriced = 0
    sum_cost = 0.0
    for entry in daily:
        if type(entry) not in (list, tuple) or len(entry) != 8:
            return None
        date = _exact_text(entry[0], _CREATED_CHARS)
        model = _model_label(entry[1], MAX_USAGE_MODEL_CHARS)
        row_calls = _count(entry[2])
        row_in = _count(entry[3])
        row_out = _count(entry[4])
        row_total = _count(entry[5])
        row_cost = None if entry[6] is None else _cost(entry[6])
        row_unpriced = _count(entry[7])
        if None in (date, model, row_calls, row_in, row_out,
                    row_total, row_unpriced) \
                or (entry[6] is not None and row_cost is None):
            return None
        if date and not _valid_date(date):
            return None
        if row_calls < 1 or row_unpriced > row_calls \
                or row_total != row_in + row_out \
                or row_in > row_calls * MAX_STORED_TOKENS \
                or row_out > row_calls * MAX_STORED_TOKENS:
            return None
        # SUM(cost) is NULL only when every row is unpriced.
        if (row_cost is None) != (row_unpriced == row_calls):
            return None
        key = (date, model)
        if key in seen:
            return None
        seen.add(key)
        sum_calls += row_calls
        sum_tokens += row_total
        sum_unpriced += row_unpriced
        sum_cost += row_cost or 0.0
        rows.append({
            "date": date, "model": model, "calls": row_calls,
            "tokens_in": row_in, "tokens_out": row_out,
            "total_tokens": row_total,
            "cost_known_part": (None if row_cost is None
                                else round(row_cost, 6)),
            "cost_complete": row_unpriced == 0,
        })
    if sum_calls != calls or sum_tokens != total_tokens \
            or sum_unpriced != unpriced \
            or not math.isclose(sum_cost, cost_known,
                                rel_tol=1e-9, abs_tol=1e-6):
        return None
    return {
        "calls": calls,
        "total_tokens": total_tokens,
        "cost_known_part": round(cost_known, 6),
        "cost_complete": unpriced == 0,
        "p95_total_tokens": p95,
        "daily_by_model": rows,
    }


# PostHog audit (queue 106): session replay capture admission.
# PostHog masks replay inputs by default; Jarvis is stricter --
# capture is off unless the owner explicitly opts in, inputs
# and text are both masked, network bodies and console output
# are never captured (both ride secrets), the recording stays
# bound to one Space, and retention is bounded.  Garbage
# shapes read None and never capture.
MAX_REPLAY_RETENTION_DAYS = 30


def judged_session_replay_capture(
        *, owner_opt_in: Any, mask_inputs: Any, mask_text: Any,
        network_bodies: Any, console_capture: Any,
        retention_days: Any, space_bound: Any) -> Optional[str]:
    flags = (owner_opt_in, mask_inputs, mask_text,
             network_bodies, console_capture, space_bound)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(retention_days) is not int:
        return None
    if not owner_opt_in:
        return "refuse_no_owner_opt_in"
    if not mask_inputs:
        return "refuse_unmasked_inputs"
    if not mask_text:
        return "refuse_unmasked_text"
    if network_bodies:
        return "refuse_network_bodies"
    if console_capture:
        return "refuse_console_capture"
    if not space_bound:
        return "refuse_not_space_bound"
    if not 1 <= retention_days <= MAX_REPLAY_RETENTION_DAYS:
        return "refuse_retention_unbounded"
    return "allow_masked_replay"


def session_replay_may_capture(**kwargs: Any) -> bool:
    return judged_session_replay_capture(
        **kwargs) == "allow_masked_replay"


# Umami audit (queue 107): cookieless visitor counting.
# Umami counts visitors with a rotating hash of site id, IP
# and user agent and stores no cookie and no raw IP; Jarvis
# is stricter -- counting is off unless the owner explicitly
# opts in, fingerprinting and cross-site tracking are named
# refusals, the salt must rotate (a fixed salt is a permanent
# identifier), Do Not Track is honoured, the count stays
# bound to one Space, and retention is bounded.  Garbage
# shapes read None and never count.
MAX_VISITOR_RETENTION_DAYS = 365


def judged_cookieless_visitor_count(
        *, owner_opt_in: Any, cookies: Any,
        raw_ip_stored: Any, fingerprinting: Any,
        cross_site_tracking: Any, salt_rotates: Any,
        do_not_track_respected: Any, space_bound: Any,
        retention_days: Any) -> Optional[str]:
    flags = (owner_opt_in, cookies, raw_ip_stored,
             fingerprinting, cross_site_tracking, salt_rotates,
             do_not_track_respected, space_bound)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(retention_days) is not int:
        return None
    if not owner_opt_in:
        return "refuse_no_owner_opt_in"
    if cookies:
        return "refuse_cookies"
    if raw_ip_stored:
        return "refuse_raw_ip_stored"
    if fingerprinting:
        return "refuse_fingerprinting"
    if cross_site_tracking:
        return "refuse_cross_site_tracking"
    if not salt_rotates:
        return "refuse_salt_never_rotates"
    if not do_not_track_respected:
        return "refuse_do_not_track_ignored"
    if not space_bound:
        return "refuse_not_space_bound"
    if not 1 <= retention_days <= MAX_VISITOR_RETENTION_DAYS:
        return "refuse_retention_unbounded"
    return "allow_cookieless_count"


def visitor_may_be_counted(**kwargs: Any) -> bool:
    return judged_cookieless_visitor_count(
        **kwargs) == "allow_cookieless_count"

# DuckDB audit (queue 108): analytical query admission.
# DuckDB runs in-process OLAP with file-as-table, remote
# file reads (S3/HTTP) and installable extensions; Jarvis
# is stricter -- analytical queries are read-only, bound
# to one Space, read only owner-approved local paths,
# remote endpoints refuse by default (outbound needs its
# own approval), extension installs need explicit owner
# confirmation, and rows/timeout are bounded.  Garbage
# shapes read None and never execute.  SQLite stays the
# transactional storage authority; this judges admission
# only, it is not a second storage engine.


MAX_ANALYTICAL_ROWS = 100_000
MAX_ANALYTICAL_TIMEOUT_SECONDS = 300


def judged_analytical_query(
        *, read_only: Any, space_bound: Any,
        owner_approved_path: Any, remote_endpoint: Any,
        extension_install: Any,
        extension_owner_confirmed: Any,
        row_limit: Any, timeout_seconds: Any) -> Optional[str]:
    flags = (read_only, space_bound, owner_approved_path,
             remote_endpoint, extension_install,
             extension_owner_confirmed)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(row_limit) is not int \
            or type(timeout_seconds) is not int:
        return None
    if not read_only:
        return "refuse_write_query"
    if not space_bound:
        return "refuse_not_space_bound"
    if not owner_approved_path:
        return "refuse_path_not_owner_approved"
    if remote_endpoint:
        return "refuse_remote_endpoint"
    if extension_install and not extension_owner_confirmed:
        return "refuse_extension_unconfirmed"
    if not 1 <= row_limit <= MAX_ANALYTICAL_ROWS:
        return "refuse_unbounded_rows"
    if not 1 <= timeout_seconds \
            <= MAX_ANALYTICAL_TIMEOUT_SECONDS:
        return "refuse_unbounded_timeout"
    return "allow_query"


def analytical_query_may_run(**kwargs: Any) -> bool:
    return judged_analytical_query(**kwargs) == "allow_query"
