"""排程残留面形状判定唯一权威（scheduler-check 2026-12-27）。

工作流调度器 / 托管宿主 / 租约预检共用：拍间隔与停机超时
有限有界、启用旗标只认真 True（存量 1 同 workflow 口径）、
根路径真路径、事件过滤只认标量。垃圾读默认/空/不匹配，
绝不让 "false" 启动线程或触发已停用流程、Inf 间隔睡死、
容器 repr 冒充过滤值。原语委托 supervisor/workflow/worker
判定，不另立一套。
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import clamped_int

from pathlib import Path
from typing import Any, Optional

from src.common.supervisor_value import clean_path, clean_seconds
from src.common.workflow_value import (
    workflow_bool_or_none,
    workflow_label_or_none,
    workflow_text_or_none,
)
from src.common.distill_value import secret_shaped
from src.common.grant_value import _named_entity_shadow
from src.common.policy_value import is_noncharacter
from src.common.policy_value import int_in_range_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.policy_value import exact_bool_or_none as _exact_bool_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import NEWLINE_TAB_CHARS
judged_schedule_method = _failure_method_or_none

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
    if type(value) is not int or type(maximum) is not int:
        return fallback
    return min(maximum, value) if value > 0 else 0


_secret_shaped = secret_shaped  # sole authority (ci-other-cluster-a18)


def _labelled_bad(text: str) -> bool:
    # schedule-check-k: labelled bank/pin/PII text
    # (bank_account-<digits> / pin code 1234 / magic_link-<v>)
    # rode presentation/event/error/cron/filter/payload beside
    # the mascot/grant faces that already refused it; judgement
    # delegates to the mascot labelled authority, prose and
    # bare email keep.
    # Numbered producer identities (key1/seed1/ref1/job1)
    # are the shipped keep face, not labelled secrets.
    import re

    if re.fullmatch(r"(?:key|seed|ref|job)[0-9]+", text):
        return False
    from src.common.mascot_value import _labelled_bad_text

    return _labelled_bad_text(text)


def _second_identity_text(text: str) -> bool:
    """schedule-check-l: pipe/box variant (alice│bob) and
    space-token (teacher account:alice / team nu11) second
    identity rode label/space/display/params/payload beside
    the cron/registry faces that already refused them.
    Judgement delegates the mascot space-token and retention
    variant authorities; pipe shape follows registry-check-m.
    Prose (modern • calm / bank account explained) keeps."""
    import re

    from src.common.mascot_value import (
        _space_token_identity_refused)
    from src.common.retention_value import (
        _variant_or_wrapped_identity)

    return _space_token_identity_refused(text) \
        or _variant_or_wrapped_identity(text) \
        or re.search(r"[^\W\d_][|│¦‖┃❘][^\W\d_]",
                     text) is not None


def _is_invisible(ch: str) -> bool:
    import unicodedata

    if ch in JOINER_CHARS:  # ZWNJ/ZWJ legitimate in names
        return False
    return unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES \
        or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0d" \
        or "\U000e0100" <= ch <= "\U000e01ef" \
        or "\U000e0000" <= ch <= "\U000e007f"


_is_noncharacter = is_noncharacter


_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


_entity_shadow = _named_entity_shadow  # sole authority (ci-other-cluster-a18)


def _decoded(text: str) -> str:
    from src.common.protocol_value import decoded_identity_text

    return decoded_identity_text(text)


def _canonical(text: str) -> str:
    """NFC + Zs-folded identity spelling; shadow spellings
    (NFD/NBSP/ideographic space) are one identity."""
    import unicodedata

    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFC", text))
    return " ".join(folded.split())


def _has_visible_base(text: str) -> bool:
    import unicodedata

    return any(
        unicodedata.category(ch)[0] in "LNSP"
        and not _is_noncharacter(ch) for ch in text)


def _clean_display(text: str, limit: int) -> str:
    """Bounded display text: secret-shaped reads empty,
    invisible format chars stripped, window before scan."""
    if type(limit) is not int or limit < 0:
        return ""
    window = text[:limit + 1024]
    if _secret_shaped(window) or _labelled_bad(window) \
            or _second_identity_text(window):
        return ""
    cleaned = "".join(
        ch for ch in window
        if not _is_invisible(ch) and not _is_noncharacter(ch))
    return _canonical(cleaned)[:limit]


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
    """身份/键/事件名：有界单行真文本，垃圾读空。

    schedule-check-g: canonical NFC/Zs identity, noncharacter /
    pure-combining / pure-joiner / split-secret identities read
    empty; ZWNJ/ZWJ names with a visible base stay legitimate.
    """
    judged = workflow_label_or_none(value)
    if not judged:
        return ""
    if any(_is_noncharacter(ch) or _is_invisible(ch) or ch == "\ufe0f"
           or ch in _FILLERS or ch in ";|<>?#," for ch in judged) \
            or not _has_visible_base(judged) \
            or _entity_shadow(judged) \
            or _secret_shaped(judged) \
            or _labelled_bad(judged):
        return ""
    # schedule-check-k: synonym namespace identity
    # (account:/person:/worker:alice, leet stem) posed beside
    # the bare job identity; stem judgement delegates to the
    # mascot synonym authority, read:docs/llama3:8b keep.
    from src.common.mascot_value import _synonym_namespace_refused

    if _synonym_namespace_refused(judged) \
            or _second_identity_text(judged):
        return ""
    return _canonical(judged)


def filter_matches(config: Any, payload: Any) -> bool:
    """事件过滤：config/payload/filters 必须 exact dict；
    过滤值只认 exact 标量，secret 形期望/实际不匹配。

    无 filters 照旧全匹配；evil 子类钩子永不跑，容器/secret
    repr 冒充不了过滤值。schedule-check-g: canonical shadow
    keys match one identity, type-confused values (1 vs "1",
    True vs 1) never match, split secrets never match.
    """
    if type(config) is not dict or type(payload) is not dict:
        return False
    filters = dict.get(config, "filters")
    if type(filters) is not dict or not filters:
        return True
    if len(filters) > 64:
        return False
    from src.common.redaction import contains_secret

    actual_by_key = {}
    from itertools import islice as _islice

    for raw_key, raw_value in _islice(dict.items(payload), 100000):
        if len(actual_by_key) >= 10000:
            break
        key = label_or_empty(_decoded(raw_key)) \
            if type(raw_key) is str else ""
        if key and key not in actual_by_key:
            actual_by_key[key] = raw_value
    for raw_key, expected in dict.items(filters):
        key = label_or_empty(_decoded(raw_key)) \
            if type(raw_key) is str else ""
        if not key or len(key) > 256 or key not in actual_by_key:
            return False
        actual = actual_by_key[key]
        for value in (expected, actual):
            if type(value) not in (str, int, float, bool):
                return False
            if type(value) is int and value.bit_length() > 63:
                return False
            if type(value) is float and _finite_number(value) is None:
                return False
            if type(value) is str and (
                    len(value) > 4096 or contains_secret(value)
                    or _secret_shaped(value)
                    or _labelled_bad(value)
                    or any(_is_noncharacter(ch) for ch in value)):
                return False
        if type(expected) is bool or type(actual) is bool:
            if type(expected) is not type(actual) \
                    or expected is not actual:
                return False
        elif type(expected) is str and type(actual) is str:
            if _canonical(expected) != _canonical(actual):
                return False
        elif type(expected) in (int, float) \
                and type(actual) in (int, float):
            if float(expected) != float(actual):
                return False
        elif str(actual) != str(expected):
            # Judged loose scalar contract ("1" matches 1);
            # bool above stays exact, never "True".
            return False
    return True


# --- scheduler-check-b: job row / list / gateway presentation ---

JOB_STATUSES = ("pending", "running", "retry_wait",
                "completed", "dead", "cancelled")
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
    """Recognizable shadow spelling (invisible suffix, case)
    reads the true canonical status, never a phantom state."""
    if value is None:
        return None
    if type(value) is not str or len(value) > 256 \
            or type(statuses) not in (list, tuple):
        return None
    cleaned = "".join(
        ch for ch in _decoded(value)
        if not _is_invisible(ch) and not _is_noncharacter(ch))
    folded = _canonical(cleaned).casefold()
    if not folded or _secret_shaped(folded):
        return None
    # schedule-check-k: wrapped/leet status ([pending] /
    # p3nding / pending。) read unknown and hid the true state
    # beside the audit/report faces that already read it;
    # shadow judgement delegates to retention shadow_word
    # (1 folds l/i), garbage still reads None.
    from src.common.retention_value import shadow_word

    # Whitespace-separated spelling (retry wait) is not a
    # wrapped/leet shadow; g-face judged it unknown.
    candidates = set() if any(ch.isspace() for ch in folded) \
        else {shadow_word(folded),
              shadow_word(folded.replace("1", "i"))}
    for item in statuses[:64]:
        if type(item) is str and len(item) <= 256 \
                and not _secret_shaped(item) and (
                    _canonical(item).casefold() == folded
                    or shadow_word(item) in candidates):
            return item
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


_SECRET_SYNONYMS = frozenset({
    "jwt", "dsn", "databaseurl", "connectionstring",
    "signature", "csrf", "cookie", "authorization",
    "onetimecode", "mnemonicphrase", "recoveryphrase",
    "walletseed", "otpcode", "mfacode", "2facode",
})


def _clean_payload_value(value: Any, depth: int = 0) -> Any:
    """schedule-check-i: export cleaning left encoded/punct-split
    secret values, shadow secret-named keys (fullwidth TOKEN)
    and shadow duplicate keys (a beside fullwidth a, user_name
    beside userName) riding payload/result to disk and gateway.
    Secret-shaped strings read None (plain-secret contract),
    secret-named keys drop, shadow duplicates first wins."""
    if depth > 32:
        return None
    # Instant fact {aware, us}: microsecond digit string is a
    # typed fact, not a card number (ci45 office scheduling).
    if type(value) is dict and set(value) == {"aware", "us"} \
            and type(value.get("aware")) is bool \
            and type(value.get("us")) is str \
            and value["us"].lstrip("-").isdigit() \
            and len(value["us"]) <= 20:
        return dict(value)
    if type(value) is dict:
        from src.common.catalog_value import squashed_key
        from src.common.redaction import _is_secret_key

        out = {}
        seen = set()
        for key, item in dict.items(value):
            if type(key) is not str:
                continue
            # scheduler-check-g: encoded key spelling is a
            # second identity beside the true key; synonym
            # secret names (jwt/database_url/one_time_code)
            # rode payload/result to disk and gateway.
            if _decoded(key) != key:
                continue
            squashed = squashed_key(key)
            # ci41: job_key is an idempotency identity, not a
            # credential; the *_key secret shape dropped it
            # from dead-letter audit details.
            # schedule-check-k: bank/pin/PII keys (bank_account/
            # voter_id/credit_score/magic_link/passw0rd) rode
            # payload beside the mascot face that dropped them;
            # key judgement delegates to the mascot sensitive
            # authority, author/token_count/country_code keep.
            from src.common.privacy_value import _is_plaintext_field

            # Bare-email identity under the exact email key is
            # the shipped keep face, not a labelled PII ride.
            bare_email = key == "email" and type(item) is str \
                and "@" in item and not _labelled_bad(item) \
                and not _secret_shaped(item)
            # schedule-check-l: space-token/variant keys are a
            # second payload identity; exact token_count is
            # the k keep face (upstream secret-key tightening
            # dropped it), restored only as a plain count.
            if _second_identity_text(key):
                continue
            # ci55: generic numeric ``value`` is job data
            # (handler payload {"value": 7}), not a credential
            # plaintext field; secret-shaped string values
            # still read None below.
            numeric_value = key == "value" and type(item) in (
                int, float, bool)
            if key not in ("job_key", "token_count") \
                    and not bare_email and not numeric_value and (
                    _is_secret_key(key) or _is_secret_key(squashed)
                    or squashed in _SECRET_SYNONYMS
                    or _secret_shaped(key)
                    or _is_plaintext_field(key)):
                continue
            if type(item) is int and abs(item) > 2 ** 53 - 1:
                continue
            # schedule-check-l: leet shadow key (4uthor beside
            # author) posed as a second payload identity;
            # shadow fold delegates to retention, first wins.
            from src.common.retention_value import shadow_word

            marker = shadow_word(key) or squashed or key
            if marker in seen:
                continue
            seen.add(marker)
            # CI 53211470804 shard 30: reminder producer identity
            # in payload/result/audit is not labelled PII.  The
            # uuid4 hex[:12] id that happens to be all digits
            # (089944411012) read labelled-bad below, so enqueue
            # stored reminder_id=None, handle_fire skipped
            # "not found" and the occurrence silently never
            # fired -- the job_key/concurrency identity fix in
            # e18f330a8 never reached the payload face.  Only
            # the exact producer shapes under their exact keys
            # keep verbatim; the same digits under any other
            # key, and secret spellings, still read None.
            import re

            producer_identity = (
                key == "reminder_id" and type(item) is str
                and re.fullmatch(r"[0-9a-f]{12}", item)
                and not _secret_shaped(item)) or (
                key == "job_key"
                and _reminder_system_job(item, 500) is not None)
            out[key] = item if producer_identity else \
                _clean_payload_value(item, depth + 1)
        return out
    if type(value) is list:
        return [None if type(item) is int
                and abs(item) > 2 ** 53 - 1
                else _clean_payload_value(item, depth + 1)
                for item in value]
    if type(value) is int and abs(value) > 2 ** 53 - 1:
        return None
    if type(value) is str and (_secret_shaped(value)
                               or _labelled_bad(value)
                               or _second_identity_text(value)):
        return None
    return value


def _json_obj_or_empty(value: Any) -> dict:
    from src.common.export_value import clean_export_value

    parsed = _strict_json(value) if type(value) is str else value
    if type(parsed) is not dict:
        return {}
    judged = clean_export_value(parsed)
    if type(judged) is not dict:
        return {}
    cleaned = _clean_payload_value(judged)
    return cleaned if type(cleaned) is dict else {}


def _json_value_or_none(value: Any) -> Any:
    from src.common.export_value import clean_export_value

    if value is None or (type(value) is str and value == ""):
        return None
    parsed = _strict_json(value) if type(value) is str else value
    if parsed is None:
        return None
    return _clean_payload_value(clean_export_value(parsed))


def _audit_text_or_none(value: Any) -> Optional[str]:
    text = workflow_text_or_none(value)
    if not text or _secret_shaped(text[:8192]) \
            or _labelled_bad(text[:8192]):
        return None
    cleaned = "".join(
        ch for ch in text if ch in NEWLINE_TAB_CHARS
        or (not _is_invisible(ch) and not _is_noncharacter(ch)))
    return cleaned or None


def _stamp_or_none(value: Any, *, future_ok: bool,
                   min_year: int = 2000) -> Optional[str]:
    """Stored stamp: real ISO date/datetime, sane years;
    fake/future (where not allowed) reads None."""
    if type(value) is not str or not value or len(value) > 64:
        return None
    text = value.strip()
    if text != value or any(
            _is_invisible(ch) or _is_noncharacter(ch) for ch in text):
        return None
    from datetime import date, datetime, timezone

    try:
        if len(text) == 10:
            parsed_date = date.fromisoformat(text)
            if not min_year <= parsed_date.year <= 2100:
                return None
            if not future_ok and parsed_date > datetime.now(
                    timezone.utc).date():
                return None
            return parsed_date.isoformat()
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        return None
    if not min_year <= parsed.year <= 2100:
        return None
    if not future_ok:
        aware = parsed if parsed.tzinfo is not None else parsed.replace(
            tzinfo=timezone.utc)
        try:
            if aware.timestamp() > datetime.now(
                    timezone.utc).timestamp() + 300:
                return None
        except (OverflowError, OSError, ValueError):
            return None
    return parsed.isoformat()


def _stamp_moment(text: Optional[str]) -> Any:
    if not text:
        return None
    from datetime import datetime, timezone

    try:
        if len(text) == 10:
            return datetime.fromisoformat(text).replace(
                tzinfo=timezone.utc)
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(
        tzinfo=timezone.utc)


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
    max_attempts = count_or_zero(row[7], cap=1000)
    attempts = count_or_zero(row[6])
    if max_attempts:
        attempts = min(attempts, max_attempts)
    created_at = _stamp_or_none(row[10], future_ok=False) or ""
    completed_at = _stamp_or_none(row[11], future_ok=False)
    dead_lettered_at = _stamp_or_none(row[12], future_ok=False)
    created_moment = _stamp_moment(created_at)
    for stamp_name in ("completed_at", "dead_lettered_at"):
        stamp = completed_at if stamp_name == "completed_at" \
            else dead_lettered_at
        moment = _stamp_moment(stamp)
        if moment is not None and created_moment is not None \
                and moment < created_moment:
            if stamp_name == "completed_at":
                completed_at = None
            else:
                dead_lettered_at = None
    return {
        "id": job_id,
        "job_key": judged_job_identity(row[1], 500) or "",
        "job_name": judged_job_identity(row[2], 200) or "",
        "payload": _json_obj_or_empty(row[3]),
        # schedule-check-i: shadow status spelling read a
        # phantom state, garbage status rode presentation.
        "status": job_status_or_none(row[4], JOB_STATUSES) or "",
        "run_at": _stamp_or_none(row[5], future_ok=True, min_year=1970) or "",
        "attempts": attempts,
        "max_attempts": max_attempts,
        "last_error": _audit_text_or_none(row[8]),
        "result": _json_value_or_none(row[9]),
        "created_at": created_at,
        "completed_at": completed_at,
        "dead_lettered_at": dead_lettered_at,
        "concurrency_key": judged_job_identity(row[13], 200),
        "timeout_seconds": timeout,
        "reentrant": enabled_flag(row[15]),
        "space_id": judged_job_identity(row[16], 200),
    }


def stats_dict(value: Any) -> dict:
    """by_status presentation: exact dict, label keys,
    bounded counts; evil hooks never run, huge dicts isliced."""
    if type(value) is not dict:
        return {}
    from itertools import islice

    from src.common.redaction import _is_secret_key

    out = {}
    # schedule-check-i: garbage/secret prefix ate the scan cap
    # and hid true rows; bounded scan collects judged rows.
    for key, count in islice(dict.items(value), 100000):
        # scheduler-check-f: shadow status spellings are one
        # state; duplicate canonical rows sum, never split.
        status_label = job_status_or_none(key, JOB_STATUSES)
        label = status_label or label_or_empty(key)
        if label and not _is_secret_key(label):
            if label in out and status_label is not None:
                out[label] = min(
                    10 ** 9,
                    out[label] + count_or_zero(count, cap=10 ** 9))
            elif label not in out and len(out) < 64:
                out[label] = count_or_zero(count, cap=10 ** 9)
    return out


def name_list(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    out = []
    seen = set()
    seen_plain = set()
    seen_shadow = set()
    # schedule-check-k: leet shadow name (4lice beside alice)
    # rode the list as a second identity; collection judgement
    # delegates to grant _shadow_dup, separator spellings
    # without leet stay distinct, first spelling wins.
    from src.common.grant_value import _shadow_dup

    for item in value[:100000]:
        label = label_or_empty(item) \
            or _dotted_system_job(item, 500) or ""
        if label and label not in seen \
                and not _shadow_dup(label, seen_plain, seen_shadow):
            seen.add(label)
            out.append(label)
            if len(out) >= 1000:
                break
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

    judged = failure_space_or_none(value)
    if judged is None or judged == "global_legacy":
        return judged
    # schedule-check-l: variant/pipe Space (alice•bob /
    # alice│bob) posed beside the bare Space identity.
    from src.common.mascot_value import _synonym_namespace_refused

    if _synonym_namespace_refused(judged) \
            or _second_identity_text(judged):
        return None
    return judged


reentrant_flag = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)
tick_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


def judged_schedule_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none

    # Instant facts survive generic cleaning (see
    # _clean_payload_value): extract exact {aware, us} facts
    # first, judge the rest, then restore them.
    facts = {}
    rest = value
    if type(value) is dict:
        rest = {}
        for key, item in value.items():
            if type(item) is dict and set(item) == {"aware", "us"} \
                    and type(item.get("aware")) is bool \
                    and type(item.get("us")) is str \
                    and item["us"].lstrip("-").isdigit() \
                    and len(item["us"]) <= 20:
                facts[key] = dict(item)
            else:
                rest[key] = item
    judged = failure_params_or_none(rest)
    if judged is None:
        return None
    # schedule-check-k: bank/pin/PII params rode the envelope
    # beside the payload face; same payload cleaning applies.
    cleaned = _clean_payload_value(judged)
    if type(cleaned) is not dict:
        return cleaned
    cleaned.update(facts)
    return cleaned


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
    if judged == 0 and allow_zero is not True:
        return None
    return judged + 0.0 if judged else 0.0


def slot_limit_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, MAX_SLOT_LIMIT)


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
    """Exact datetime, sane years, plain copy; evil tzinfo
    hooks normalised to UTC, never run downstream."""
    from datetime import datetime, timezone

    # ci40: epoch-slot chains (interval slot 1000 x 33.3s)
    # legitimately land in 1970; the text run_at path already
    # allowed min_year=1970, the datetime path refusing
    # <2000 broke chaining.  One sane range: 1970-2100.
    if type(value) is not datetime \
            or not 1970 <= value.year <= 2100:
        return None
    plain = datetime(value.year, value.month, value.day,
                     value.hour, value.minute, value.second,
                     value.microsecond, tzinfo=value.tzinfo,
                     fold=value.fold)
    if plain.tzinfo is None:
        return plain
    try:
        if plain.utcoffset() is None:
            return plain.replace(tzinfo=None)
        return plain.astimezone(timezone.utc)
    except Exception:  # noqa: BLE001 - judged shape
        return None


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
    max_queue = count_or_zero(dict.get(value, "max_queue"), cap=10 ** 9)
    reserve = count_or_zero(
        dict.get(value, "critical_reserve"), cap=10 ** 9)
    if max_queue:
        reserve = min(reserve, max_queue)
    return {
        "by_priority": stats_dict(dict.get(value, "by_priority")),
        "active": count_or_zero(dict.get(value, "active"), cap=10 ** 9),
        "max_queue": max_queue,
        "critical_reserve": reserve,
    }


def due_epoch_or_none(value: Any) -> Optional[float]:
    """Followup due: real finite epoch in sane range only;
    bool/str/container/negative/astronomical read None."""
    judged = _finite_number(value)
    if judged is None or not 946684800 <= judged <= MAX_DUE_EPOCH:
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
        return judged_default + 0.0 if judged_default else 0.0
    judged = min(judged_max, judged)
    return judged + 0.0 if judged else 0.0


# --- tick-check: LocalScheduler._tick residual shapes ---
# Shed signal false-string, container deferred count, garbage
# claim rows iterated as jobs, tampered counters/cap/active
# crashed the tick (on_error then stops the scheduler).

MAX_TICK_COUNTER = 10 ** 9
MAX_CLAIMED_JOBS = 1000


def tick_counter(value: Any) -> int:
    """Exact bounded counter; bool/text/container/negative read 0."""
    return clamped_int(value, 0, 0, MAX_TICK_COUNTER)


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
    seen_ids = set()
    for row in value[:100000]:
        if type(row) is not dict:
            continue
        row_id = event_id_or_none(dict.get(row, "id"))
        if "id" in row and row_id is None:
            continue
        if row_id is not None:
            marker = (type(row_id).__name__, str(row_id))
            if marker in seen_ids:
                continue
            seen_ids.add(marker)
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
    rows = []
    seen_keys = set()
    seen_plain = set()
    seen_shadow = set()
    from src.common.grant_value import _shadow_dup

    for row in value[:100000]:
        if type(row) is not dict:
            continue
        marker = label_or_empty(dict.get(row, "trigger_key"))
        if not marker:
            if "trigger_key" in row and dict.get(row, "trigger_key"):
                continue
            row_id = event_id_or_none(dict.get(row, "id"))
            marker = "" if row_id is None else f"id:{row_id}"
        if marker:
            if marker in seen_keys or _shadow_dup(
                    marker, seen_plain, seen_shadow):
                continue
            seen_keys.add(marker)
        rows.append(row)
        if len(rows) >= MAX_TRIGGER_ROWS:
            break
    return rows


def judged_payload_dict(value: Any) -> dict:
    """Trigger config / event payload: exact dict cleaned by
    the export authority (secret keys/values dropped, bounded);
    garbage reads empty, evil hooks never run."""
    if type(value) is not dict:
        return {}
    from src.common.export_value import clean_export_value

    judged = clean_export_value(value)
    if type(judged) is not dict:
        return {}
    cleaned = _clean_payload_value(judged)
    return cleaned if type(cleaned) is dict else {}


def expired_run_ids(value: Any) -> list:
    """expire_overdue presentation: bounded judged id labels;
    container/secret garbage reads empty."""
    if type(value) not in (list, tuple):
        return []
    out = []
    seen = set()
    seen_plain = set()
    seen_shadow = set()
    from src.common.grant_value import _shadow_dup

    for item in value[:100000]:
        label = label_or_empty(item)
        if label and label not in seen \
                and not _shadow_dup(label, seen_plain, seen_shadow):
            seen.add(label)
            out.append(label)
            if len(out) >= MAX_TRIGGER_ROWS:
                break
    return out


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
    return int_in_range_or_none(value, 0, MAX_SLOT)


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
    if parsed.tzinfo is not None:
        from datetime import timezone

        parsed = parsed.astimezone(timezone.utc)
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
        if contains_secret(text) or _secret_shaped(text) \
                or _labelled_bad(text):
            return None
        if any(_is_noncharacter(ch) or ch in _FILLERS
               for ch in text):
            return None
        # Cron itself: no invisible at all. Description: emoji
        # variation selectors legitimate, other invisible not.
        if text is cron and any(_is_invisible(ch) for ch in text):
            return None
        if text is description and any(
                _is_invisible(ch) and not ("\ufe00" <= ch <= "\ufe0f")
                for ch in text):
            return None
    aliases = {"@hourly", "@daily", "@midnight", "@weekly",
               "@monthly", "@yearly", "@annually"}
    if cron not in aliases and not _cron_fields_ok(cron):
        return None
    return {"cron": cron, "description": description}


def _cron_fields_ok(cron: str) -> bool:
    """Real cron fields: ranges/names/steps in bounds;
    garbage words and 99-fields never schedule."""
    fields = cron.split(" ")
    if len(fields) == 5:
        bounds = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
        names = [None, None, None,
                 {name: index + 1 for index, name in enumerate(
                     ("JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                      "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"))},
                 {name: index for index, name in enumerate(
                     ("SUN", "MON", "TUE", "WED", "THU", "FRI",
                      "SAT"))}]
    elif len(fields) == 6:
        bounds = [(0, 59), (0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]
        names = [None, None, None, None,
                 {name: index + 1 for index, name in enumerate(
                     ("JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                      "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"))},
                 {name: index for index, name in enumerate(
                     ("SUN", "MON", "TUE", "WED", "THU", "FRI",
                      "SAT"))}]
    else:
        return False
    for field, (low, high), name_map in zip(fields, bounds, names):
        if not field:
            return False
        for part in field.split(","):
            if not part:
                return False
            base, slash, step = part.partition("/")
            if slash:
                if not step.isascii() or not step.isdigit() \
                        or not 1 <= int(step) <= high:
                    return False
            if base == "*":
                continue
            start, dash, end = base.partition("-")
            values = []
            for token in (start, end) if dash else (start,):
                if name_map and token.upper() in name_map:
                    values.append(name_map[token.upper()])
                elif token.isascii() and token.isdigit() \
                        and len(token) <= 2:
                    values.append(int(token))
                else:
                    return False
            if any(not low <= item <= high for item in values):
                return False
            if dash and values[0] > values[1]:
                return False
    return True


# --- scheduler-check-e: producer identity / payload / tick ---
# Register/enqueue/converge shadow spellings were second
# identities (double execution, second serial group, second
# idempotency key), reentrant="false" read True (crash rerun
# of a non-idempotent handler), payload secret/NaN/object
# repr/huge rode to disk, tick garbage crashed or slept
# forever, run_at far years rode and errors echoed raw input,
# corrupt claimed payload crashed claiming for every job.

MAX_JOB_NAME_CHARS = 200
MAX_JOB_KEY_CHARS = 500


def _dotted_system_job(value: Any, maximum: int) -> Optional[str]:
    """System job names (jarvis.backup.daily) are job identities,
    not principals: the catalog label authority refuses the
    reserved jarvis.* principal namespace, which silently broke
    register/enqueue/list for every system job (schedule-check-i).
    Only the exact dotted system shape is allowed back."""
    if type(value) is not str or len(value) > maximum:
        return None
    import re

    # ci40: producers derive idempotency keys from the system
    # job name ("jarvis.local.heartbeat:300:7",
    # "jarvis.backup.daily:2026-01-05",
    # "jarvis.routine.fire:r1:1700000000"); refusing the colon
    # suffix broke seed/converge/enqueue for every system job
    # even after the bare name was allowed back.  Suffix
    # segments stay single safe tokens: no empty segment
    # ("::"), no edge/injection/secret spelling.
    if _secret_shaped(value):
        return None
    if re.fullmatch(
            r"jarvis(?:\.[a-z][a-z0-9_]*(?:-[a-z0-9_]+)*)+"
            r"(?::[A-Za-z0-9][A-Za-z0-9._%+\-@]*)*", value) \
            and ".." not in value \
            and not value.endswith((".", "-", "_", "+", "@")):
        return value
    return None


def _reminder_system_job(value: Any, maximum: int) -> Optional[str]:
    """Reminder producer keys are job identities, not labelled
    PII: ``reminder:<12hex>`` is the concurrency group and
    ``reminder:<12hex>:v<n>:<occurrence>`` the idempotency key
    (src/tasks/reminders.py, uuid4 hex[:12]).  A random hex id
    that happens to be all digits (or leet-folds to a labelled
    shape) read as bank/pin text in label_or_empty, so create()
    persisted the reminder then enqueue refused its own key
    (CI 53200894096 shard 13, ~8% of 292-reminder runs).  Only
    the exact producer shape is allowed back, secret spellings
    still refuse; suffix segments stay single safe tokens."""
    if type(value) is not str or len(value) > maximum:
        return None
    import re

    if _secret_shaped(value):
        return None
    if re.fullmatch(
            r"reminder:[0-9a-f]{12}"
            r"(?::[A-Za-z0-9][A-Za-z0-9._%+\-@]*)*", value) \
            and ".." not in value \
            and not value.endswith((".", "-", "_", "+", "@")):
        return value
    return None


def judged_job_identity(value: Any, maximum: int) -> Optional[str]:
    """Job name/key/group identity: exact bounded text,
    canonical shadow spelling is one identity; invisible/
    secret/garbage reads None."""
    if type(maximum) is not int or not 1 <= maximum <= 4096:
        return None
    if type(value) is not str or len(value) > maximum:
        return None
    label = label_or_empty(value)
    if not label:
        return _dotted_system_job(value, maximum) \
            or _reminder_system_job(value, maximum)
    if len(label) > maximum:
        return None
    # schedule-check-i: wrapped/edge/injection spellings posed
    # beside the bare job identity (second serial group, second
    # idempotency key); shape/edge judgement delegates to the
    # principal authority.  Dotted/colon/space/cafe names keep.
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)

    if identity_shape_refused(label) \
            or identity_edge_refused(label) \
            or any(ch in label for ch in ";|<>?#"):
        return None
    return label


def judged_enqueue_payload(value: Any) -> Optional[dict]:
    """Producer payload: exact dict, strict JSON (no NaN,
    no object repr via default=str), bounded serialized,
    secret keys/values dropped by the export authority.
    None reads empty (shipped contract); garbage reads None."""
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    import json

    try:
        text = json.dumps(value, ensure_ascii=False,
                          allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return None
    if len(text) > MAX_JOB_JSON_CHARS:
        return None
    return judged_payload_dict(value)


def judged_tick_seconds(value: Any) -> Optional[float]:
    """Local tick interval: exact finite number in
    (0, MAX_TICK_INTERVAL]; str/bool/evil/huge read None."""
    judged = _finite_number(value)
    if judged is None or not 0 < judged <= MAX_TICK_INTERVAL:
        return None
    return judged


def run_at_iso_or_none(value: Any) -> Optional[str]:
    """Producer run_at: exact datetime or ISO text, sane
    years, canonical naive-UTC ISO; garbage/far years read
    None and never echo into errors."""
    from datetime import datetime, timezone

    if type(value) is datetime:
        plain = datetime_or_none(value)
        if plain is None:
            return None
        if plain.tzinfo is not None:
            plain = plain.astimezone(timezone.utc).replace(
                tzinfo=None)
        return plain.isoformat()
    stamp = _stamp_or_none(value, future_ok=True, min_year=1970)
    if stamp is None:
        return None
    if len(stamp) == 10:
        return stamp + "T00:00:00"
    moment = _stamp_moment(stamp)
    if moment is None:
        return None
    return moment.astimezone(timezone.utc).replace(
        tzinfo=None).isoformat()


def judged_claimed_payload(value: Any) -> Optional[dict]:
    """Stored claimed payload: strict JSON exact dict cleaned
    by the export authority; corrupt/non-dict reads None so
    the row dead-letters instead of crashing every claim or
    running the handler with garbage."""
    parsed = _strict_json(value) if type(value) is str else None
    if type(parsed) is not dict:
        return None
    return judged_payload_dict(parsed)


# --- scheduler-check-f: shadow stock / terminal shapes ---
# Shadow stock status (PENDING / padded / fullwidth) was a
# phantom state: cancel read not-active and the job still ran,
# filtered list/due missed it, stats split it, converge never
# saw the second chain, claim ran beside a shadow serial
# group and executed garbage run_at early.  Corrupt recovery
# rows crashed the whole sweep (json.loads / text counters)
# and reentrant="false" reran a non-idempotent handler.
# Handler result secret/NaN/object-repr/huge rode to disk,
# circular result crashed the terminal write leaving the job
# running, secret error rode store/audit/hooks/logs.


def canonical_job_status(value: Any) -> Optional[str]:
    return job_status_or_none(value, JOB_STATUSES)


def judged_result_text(value: Any) -> str:
    """Handler result -> strict bounded cleaned JSON text.

    Secret keys/values dropped by the export authority, NaN /
    object repr / circular / huge never ride or crash the
    terminal write; unserializable reads a judged marker.
    """
    import json

    from src.common.export_value import clean_export_value

    try:
        cleaned = _clean_payload_value(clean_export_value(value))
        text = json.dumps(cleaned, ensure_ascii=False,
                          allow_nan=False, sort_keys=True)
    except (TypeError, ValueError, RecursionError):
        return '{"result_unserializable": true}'
    if len(text) > MAX_JOB_JSON_CHARS:
        return '{"result_too_large": true}'
    return text


def judged_error_text(value: Any, limit: int = 1000) -> str:
    """Error text for store/audit/hooks/logs: exact str,
    secret-shaped withheld whole, other secrets redacted by
    the redaction authority, invisible stripped, bounded."""
    if type(value) is not str or not value:
        return "unknown error"
    judged_limit = limit if type(limit) is int \
        and 1 <= limit <= 10000 else 1000
    window = value[:8192]
    if _secret_shaped(window) or _labelled_bad(window) \
            or _second_identity_text(window):
        return "error details withheld"
    from src.common.redaction import redact_text

    cleaned = "".join(
        ch for ch in redact_text(window)
        if ch in NEWLINE_TAB_CHARS
        or (not _is_invisible(ch) and not _is_noncharacter(ch)))
    cleaned = cleaned.strip()
    if not cleaned or _secret_shaped(cleaned) \
            or _labelled_bad(cleaned):
        return "error details withheld"
    return cleaned[:judged_limit]


def payload_space_ok(payload: Any, space_id: Any) -> bool:
    """Payload space claim: only the exact ``space_id`` key may
    claim ownership and it must equal the server-validated
    space; shadow spellings (spaceId / SPACE_ID) beside or
    instead of the exact key are a second ownership claim."""
    if type(payload) is not dict:
        return False
    from src.common.catalog_value import squashed_key

    for key in dict.keys(payload):
        if type(key) is not str:
            return False
        if squashed_key(_decoded(key)) != "spaceid":
            continue
        if key != "space_id":
            return False
        value = dict.get(payload, key)
        if value is not None and (
                type(value) is not str or value != space_id):
            return False
    return True


def judged_job_dict(value: Any) -> Optional[dict]:
    """Claimed-job dict for terminal writes: exact dict and
    id, judged counters/labels/payload; garbage reads None
    so a tampered dict never crashes fail/dead handling."""
    if type(value) is not dict:
        return None
    job_id = event_id_or_none(dict.get(value, "id"))
    if job_id is None:
        return None
    out = {
        "id": job_id,
        "attempts": count_or_zero(dict.get(value, "attempts"),
                                  cap=1000) or 1,
        "max_attempts": count_or_zero(
            dict.get(value, "max_attempts"), cap=1000) or 1,
        "job_name": label_or_empty(dict.get(value, "job_name")),
        "job_key": label_or_empty(dict.get(value, "job_key")),
        "payload": judged_payload_dict(dict.get(value, "payload")),
        "space_id": label_or_empty(dict.get(value, "space_id"))
        or None,
    }
    if "lease_token" in value:
        out["lease_token"] = dict.get(value, "lease_token")
    return out
