"""Routine body shape judgement (routine-check 2026-12-26).

Cron/timing shape lives in ``cron_value`` (cron-check); window,
cost, trigger-config and plan-step *content* judgement lives in
the TS routine-config core.  This module judges the routine body
faces that had no judgement at all in the store: name/owner/
creator/action/plan/agent/source/space text, plan-step container
shape, stored JSON columns, run-record shape and the pause-all
flag.  Before this, the gateway caps were the only gate -- the
internal store accepted an empty/newline/5000-char name, an
ownerless routine, an unknown ``action_kind`` (never executes,
never surfaces), ``auto_run="false"`` read back on, a string
``plan_steps`` stored as its characters, a list ``space_id``
stored as its repr (a Space nobody belongs to), and list ids
crashed sqlite binding with ProgrammingError.

Text safety delegates to ``draft_value`` (single authority);
caps mirror the gateway create contract so internal and gateway
writes agree.  Canonical shape only: non-strings, control/format
characters and over-cap text read None (refused), never
str()-ified, truncated or bool()-coerced into validity.

routine-check-c residuals: owner/space second spellings
(``human:alice`` beside ``alice``, percent/entity/wrapped/edge/
ADS/device/reserved identities) minted shadow routines no
owner list or Space gate could see; secret and split-secret
text rode name/action/plan/e6/artifacts/run records into chat
and the task ledger; stored JSON columns accepted duplicate
and shadow-duplicate keys (last wins), NaN and secret keys;
claim source keys in shadow spellings claimed twice, so one
mail/event fired the routine twice.  Identity judgement
delegates to ``principal_names``/``space_value``, secret shape
to ``distill_value`` -- no second tables here.

routine-check-d residuals: filler-glyph labels stored as
invisible routines, legacy entity identities
(``alice&ampbob``) beside the bare owner, synonym/encoded
secret keys in plan steps, garbage-prefix artifacts hiding
real ones, stock cost_period/run rows riding raw, and
update_routine cross-field drift (schedule trigger with no
schedule, create_plan with no steps, chat with no text).
Filler delegates ``path_value``, entity ``grant_value``,
secret keys ``payload_value`` -- still no second tables.

routine-check-e residuals: synonym/non-ASCII namespace and
leet-reserved identities (``account:alice`` / ``human密alice``
/ ``nu11``) beside the bare owner, labelled bank/pin/PII
text riding name/action/plan/trigger/run/artifacts, and
bank/pin/namespace plan-step keys.  Judgement delegates to
the mascot labelled/synonym/leet authorities -- no copies.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from typing import Any, Optional

from src.common.draft_value import (
    clean_draft_body, draft_body_or_none, draft_label_or_none)

#: Gateway create contract caps (RoutineCreateRequest).
ROUTINE_CAPS = {
    "name": 200,
    "owner_account_id": 200,
    "created_by": 200,
    "action_text": 2000,
    "plan_title": 200,
    "plan_goal": 2000,
    "agent_bot": 200,
    "source": 64,
    "space_id": 200,
    "routine_id": 200,
}
MAX_PLAN_STEPS = 50
MAX_PLAN_STEPS_JSON_CHARS = 100_000
MAX_E6_JSON_CHARS = 20_000
MAX_RUN_TEXT_CHARS = 20_000
MAX_ARTIFACTS = 100
MAX_CLAIM_KEY_CHARS = 512
MAX_OWNERS = 1000
MAX_OWNERS_SCAN = 100_000
MAX_FAILURES = 10 ** 12
RUN_STATUSES = (
    "success", "failed", "skipped",
    "awaiting_approval", "awaiting_first_run_approval",
)
E6_KEYS = ("skip_next", "condition", "chain_to", "notify", "quiet")
_IDENTITY_FIELDS = frozenset(
    {"owner_account_id", "created_by", "agent_bot"})
# Injection punctuation splits one identity into two addresses
# (report-check-i shape); emails/dots/colons/spaces keep.
_IDENTITY_BAD_CHARS = frozenset(";|<>?#,")


def _filler(text: str) -> bool:
    from src.common.path_value import filler_or_noncharacter
    return filler_or_noncharacter(text)


def _entity_shadow(text: str) -> bool:
    from src.common.grant_value import _named_entity_shadow
    return _named_entity_shadow(text)


def _labelled(text: str) -> bool:
    # Numbered identity labels (key1/seed1) keep: the
    # plaintext-field judge reads the digit as a value.
    if re.fullmatch(r"(?:key|seed)[0-9]+", text):
        return False
    from src.common.mascot_value import _labelled_bad_text
    return _labelled_bad_text(text)


def _namespace_refused(text: str) -> bool:
    """Synonym/non-ASCII namespace + leet reserved (e).

    ``account:alice`` / ``4ccount:alice`` / ``human密alice`` /
    ``role😀alice`` / ``nu11`` posed beside the bare owner;
    mascot synonym/leet authorities judge, non-ASCII folds
    delegate to mascot variants (human/role/agent heads the
    principal face already folds/refuses in ASCII).
    ``read:docs`` / ``llama3:8b`` / ``alice密bob`` / café /
    bare email / ``key1`` keep.
    """
    from src.common.mascot_value import (
        _leet_reserved, _nonascii_fold_variants,
        _synonym_namespace_refused)
    if _synonym_namespace_refused(text) or _leet_reserved(text):
        return True
    for variant in _nonascii_fold_variants(text):
        if ":" in variant and variant.split(":", 1)[0].strip(
                "[]()\u00ab\u00bb").casefold() in (
                "human", "role", "agent", "user", "bot",
                "employee", "member", "owner"):
            return True
    return False


def _secret(text: str) -> bool:
    from src.common.distill_value import secret_shaped
    return secret_shaped(text)


def _shadow_key(key: str) -> str:
    from src.common.space_value import shadow_key_or_none
    return shadow_key_or_none(key) or ""


def _secret_key(key: str) -> bool:
    # Synonym/encoded secret keys (jwt/database_url beside
    # &#97;pi_key) rode plan steps: decode, then the payload
    # secret-key authority judges -- no local parts table.
    from src.common.payload_value import secret_key
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(key)
    if _shadow_key(decoded) in (
            "databaseurl", "connectionstring", "dsn",
            "authcode", "verificationcode", "onetimecode"):
        return True
    if secret_key(decoded):
        return True
    from src.common.mascot_value import _secret_key as _mascot_key
    return _mascot_key(decoded, None)


def routine_label_or_none(value: Any, field: str) -> Optional[str]:
    """Bounded single-line label, "" unset, None invalid.

    Identity fields judge as principals (``human:alice`` folds
    to the one ``alice``; encoded/wrapped/edge/reserved/secret
    spellings refuse); every label refuses secret-shaped text.
    """
    if value is None:
        return ""
    if type(value) is not str:
        return None
    label = draft_label_or_none(unicodedata.normalize("NFKC", value))
    if label is None or len(label) > ROUTINE_CAPS[field]:
        return None
    if not label:
        return ""
    if _secret(label) or _filler(label) or _entity_shadow(label) \
            or _labelled(label):
        return None
    if field in _IDENTITY_FIELDS:
        if _namespace_refused(label):
            return None
        if any(ch in _IDENTITY_BAD_CHARS for ch in label):
            return None
        from src.common.principal_names import principal_or_none
        canonical = principal_or_none(label)
        if canonical is None or len(canonical) > ROUTINE_CAPS[field]:
            return None
        return canonical
    if field == "source" and (
            _namespace_refused(label) or any(
                ch in _IDENTITY_BAD_CHARS for ch in label)):
        return None
    return label


def routine_body_or_none(value: Any, field: str) -> Optional[str]:
    """Bounded multiline body, "" unset, None invalid.

    Secret-shaped bodies refuse: action text is sent to chat /
    a model and plan goals ride exports, so a credential in
    either is a leak, never an instruction to store.
    """
    if value is None:
        return ""
    if type(value) is not str:
        return None
    body = draft_body_or_none(value)
    if body is None or len(body) > ROUTINE_CAPS[field]:
        return None
    if body and (_secret(body) or _filler(body)
                 or _labelled(body)):
        return None
    return body


def routine_id_or_none(value: Any) -> Optional[str]:
    """Canonical routine/run id, or None (reads as missing)."""
    if type(value) is not str:
        return None
    label = draft_label_or_none(
        unicodedata.normalize("NFKC", value))
    if not label or len(label) > ROUTINE_CAPS["routine_id"]:
        return None
    if _secret(label) or _filler(label) or _entity_shadow(label) \
            or _labelled(label) or _namespace_refused(label) \
            or any(ch in _IDENTITY_BAD_CHARS for ch in label):
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity)
    if identity_shape_refused(label) or identity_edge_refused(label) \
            or reserved_principal_identity(label):
        return None
    return label


def space_id_or_none(value: Any) -> Optional[str]:
    """Space id, None for global/unset *or* invalid.

    Callers that must distinguish invalid from global check the
    raw value first: a non-blank raw that reads None here is
    invalid and the write is refused, never silently global.
    Judgement delegates to the Space authority (fullwidth folds
    to the one Space); encoded/wrapped/edge/device spellings
    that authority still passes refuse here, as on the
    principal face.
    """
    if value is None:
        return None
    if type(value) is not str:
        return None
    if not value.strip():
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    from src.common.space_value import space_id_or_none as _space_id
    ident = _space_id(value)
    if ident is None or len(ident) > ROUTINE_CAPS["space_id"]:
        return None
    if _secret(ident) or _filler(ident) or _entity_shadow(ident) \
            or _labelled(ident) or _namespace_refused(ident) or any(
            ch in _IDENTITY_BAD_CHARS for ch in ident) \
            or identity_shape_refused(ident) \
            or identity_edge_refused(ident):
        return None
    return ident


def claim_key_or_none(value: Any) -> Optional[str]:
    """Canonical trigger-dedupe key, or None (never claims).

    Shadow spellings are the same fire: percent/entity/escape
    decoded and fullwidth-folded copies canonicalise onto the
    bare key, so one mail/event/schedule occurrence claims
    once however it is spelled.  Wrapped/edge/injection and
    secret-shaped keys refuse (claim reads False, fail-closed:
    the routine does not fire on an unjudged key).
    """
    if type(value) is not str or len(value) > MAX_CLAIM_KEY_CHARS:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if any(ch in text for ch in "%&\\"):
        import html
        from urllib.parse import unquote
        for _ in range(3):
            decoded = re.sub(
                r"\\u([0-9a-fA-F]{4})",
                lambda m: chr(int(m.group(1), 16)),
                re.sub(r"\\x([0-9a-fA-F]{2})",
                       lambda m: chr(int(m.group(1), 16)),
                       unquote(html.unescape(text))))
            decoded = unicodedata.normalize("NFKC", decoded).strip()
            if decoded == text:
                break
            text = decoded
    label = draft_label_or_none(text)
    if not label or len(label) > MAX_CLAIM_KEY_CHARS:
        return None
    # Clean claim prefixes keep (email:msg-1, routine-check-c);
    # a labelled rest still refuses.
    _prefix, _sep, _rest = label.partition(":")
    _clean_prefix = _sep and _prefix.casefold() in (
        "email", "mail", "routine", "calendar", "webhook",
        "schedule", "event") and not _labelled(_rest)
    if _secret(label) or _filler(label) \
            or (_labelled(label) and not _clean_prefix) \
            or _namespace_refused(label) or any(
                ch in _IDENTITY_BAD_CHARS for ch in label) \
            or ".." in label or "::" in label:
        return None
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    if identity_shape_refused(label) or identity_edge_refused(label):
        return None
    return label


def owners_or_none(value: Any) -> Optional[list]:
    """Judged owner list, None for a non-list container.

    Canonical principals only, deduped, bounded: garbage and
    duplicate rows never consume the cap hiding real owners
    behind them, and a 5000-owner list never becomes 5000 SQL
    placeholders.  An empty result reads as no owners (empty
    set), never the whole table.
    """
    if type(value) not in (list, tuple):
        return None
    items = (list.__getitem__(value, slice(MAX_OWNERS_SCAN))
             if type(value) is list
             else tuple.__getitem__(value, slice(MAX_OWNERS_SCAN)))
    out: list = []
    seen_plain: set = set()
    seen_shadow: set = set()
    from src.common.grant_value import _shadow_dup
    for item in items:
        label = routine_label_or_none(item, "owner_account_id")
        if label and not _shadow_dup(
                label, seen_plain, seen_shadow):
            out.append(label)
            if len(out) >= MAX_OWNERS:
                break
    return out


def failures_or_none(value: Any) -> Optional[int]:
    """Consecutive-failure count: exact bounded int or None."""
    if type(value) is not int or not 0 <= value <= MAX_FAILURES:
        return None
    return value


def _judged_json_value(value: Any, depth: int = 0) -> bool:
    """Bounded JSON value: exact types, finite, secret-free."""
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 10 ** 12
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        return len(value) <= MAX_RUN_TEXT_CHARS and not _secret(value) \
            and not _filler(value) and not _labelled(value) \
            and draft_body_or_none(value) is not None
    if depth >= 4:
        return False
    if type(value) is list:
        return len(value) <= 100 and all(
            _judged_json_value(item, depth + 1) for item in value)
    if type(value) is dict:
        if len(value) > 100:
            return False
        seen: set = set()
        seen_plain: set = set()
        seen_shadow: set = set()
        from src.common.grant_value import _shadow_dup
        for key, item in dict.items(value):
            if type(key) is not str or not key or len(key) > 100:
                return False
            if draft_label_or_none(key) != key or _secret(key) \
                    or _secret_key(key) or _labelled(key) \
                    or _namespace_refused(key) \
                    or key[0] in "[({\u3010" \
                    or key[-1] in "])}\u3011":
                return False
            squashed = _shadow_key(key)
            if squashed in seen or _shadow_dup(
                    key, seen_plain, seen_shadow):
                return False
            seen.add(squashed)
            if not _judged_json_value(item, depth + 1):
                return False
        return True
    return False


def plan_steps_or_none(value: Any) -> Optional[list]:
    """Plan-step container shape: list of dicts, bounded.

    Step content (title/what/assignee/risk) stays with the TS
    routine-config core via ``validate_plan_steps``; this only
    stops a string being stored as its characters, junk rows
    landing verbatim, and unserialisable/unbounded payloads.
    Secret keys/values and shadow-duplicate keys refuse: steps
    ride plan creation and exports.
    """
    if type(value) is not list or len(value) > MAX_PLAN_STEPS:
        return None
    steps = []
    for step in list.__getitem__(value, slice(MAX_PLAN_STEPS)):
        if type(step) is not dict or not _judged_json_value(step):
            return None
        steps.append(dict(step))
    try:
        encoded = json.dumps(steps, ensure_ascii=False,
                             allow_nan=False)
    except (TypeError, ValueError):
        return None
    if len(encoded) > MAX_PLAN_STEPS_JSON_CHARS:
        return None
    return steps


def _strict_json_loads(value: str) -> Any:
    """JSON with duplicate/shadow-duplicate keys and NaN refused.

    ``json.loads`` last-wins let ``{"a":1,"a":2}`` and a
    fullwidth ``ｎｏｔｉｆｙ`` beside ``notify`` present two
    values for one setting; NaN/Infinity are not JSON.
    """
    def _pairs(pairs):
        out: dict = {}
        seen: set = set()
        seen_plain: set = set()
        seen_shadow: set = set()
        from src.common.grant_value import _shadow_dup
        for key, item in pairs:
            squashed = _shadow_key(key)
            if squashed in seen or _shadow_dup(
                    key, seen_plain, seen_shadow):
                raise ValueError("duplicate key")
            seen.add(squashed)
            out[key] = item
        return out

    def _constant(name):
        raise ValueError(name)

    return json.loads(value, object_pairs_hook=_pairs,
                      parse_constant=_constant)


def plan_steps_json_or_none(value: Any) -> Optional[str]:
    """Stored plan_steps_json column: JSON list of dicts or None."""
    if type(value) is not str \
            or len(value) > MAX_PLAN_STEPS_JSON_CHARS:
        return None
    try:
        parsed = _strict_json_loads(value)
    except (ValueError, RecursionError):
        return None
    if plan_steps_or_none(parsed) is None:
        return None
    return value


def judged_e6_dict(value: Any, *, strict_condition: bool = True) -> Optional[dict]:
    """E6 settings dict: known keys, judged values, or None."""
    if type(value) is not dict:
        return None
    out: dict = {}
    for key, item in dict.items(value):
        if key not in E6_KEYS:
            return None
        if key in ("skip_next", "notify", "quiet"):
            if type(item) is bool:
                out[key] = item
            elif type(item) is int and item in (0, 1):
                out[key] = bool(item)
            else:
                return None
        elif key == "condition":
            if type(item) is not str:
                return None
            cond = item.strip().lower()
            if strict_condition and cond not in ("", "weekday", "weekend"):
                return None
            if _secret(cond):
                return None
            out[key] = cond
        else:  # chain_to: a routine id or unset
            if type(item) is not str:
                return None
            if not item.strip():
                out[key] = ""
            else:
                ident = routine_id_or_none(item)
                if ident is None:
                    return None
                out[key] = ident
    return out


def e6_json_or_none(value: Any) -> Optional[str]:
    """Stored e6_json column: judged E6 object or None.

    E6 content judgement stays with ``validate_e6``/TS core; a
    stored ``[1]`` previously read back as the e6 dict and every
    ``.get`` consumer was one shape away from crashing.
    Duplicate/shadow keys, NaN, unknown and secret keys refuse.
    """
    if type(value) is not str or len(value) > MAX_E6_JSON_CHARS:
        return None
    try:
        parsed = _strict_json_loads(value)
    except (ValueError, RecursionError):
        return None
    return value if judged_e6_dict(parsed) is not None else None


def judged_trigger_config(value: Any) -> dict:
    """Read-face trigger config: judged known keys or {}.

    Stock garbage (a list, secret keywords, shadow keys) reads
    as no config -- the pollers skip the routine -- never raw.
    """
    if type(value) is not dict:
        return {}
    out: dict = {}
    for key, item in dict.items(value):
        if key in ("sender_contains", "subject_contains",
                   "body_contains"):
            label = routine_label_or_none(item, "name")
            if label is None or len(label) > 200:
                return {}
            out[key] = label
        elif key == "mode":
            if item not in ("before_start", "on_create") \
                    or type(item) is not str:
                return {}
            out[key] = item
        elif key == "minutes_before":
            if type(item) is not int or not 0 <= item <= 10080:
                return {}
            out[key] = item
        else:
            return {}
    return out


def run_text_or_none(value: Any) -> Optional[str]:
    """Bounded multiline run-record text, "" unset, None invalid."""
    if type(value) is not str and value is not None:
        return None
    body = draft_body_or_none(value)
    if body is None or len(body) > MAX_RUN_TEXT_CHARS:
        return None
    if body and (_secret(body) or _filler(body)
                 or _labelled(body)):
        return None
    return body


def clean_run_text(value: Any, max_chars: int) -> str:
    """Run-record text cleaned for storage; secret reads empty.

    A failed run must still record (prior contract), so secret
    text scrubs to "" instead of refusing the record -- it
    never rides the ledger sync or chat notice.
    """
    cleaned = clean_draft_body(value, max_chars)
    if cleaned and (_secret(cleaned) or _filler(cleaned)
                    or _labelled(cleaned)):
        return ""
    return cleaned


def tokens_or_none(value: Any) -> Optional[int]:
    """Token count: strict non-negative int (bool is not a count)."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= 10**12 else None


def artifacts_or_none(value: Any) -> Optional[list]:
    """Run artifacts: bounded list of bounded single-line labels."""
    if value is None:
        return []
    if type(value) not in (list, tuple) \
            or len(value) > MAX_ARTIFACTS:
        return None
    out = []
    for item in value:
        if type(item) is not str:
            return None
        label = draft_label_or_none(item)
        if label is None or not label or len(label) > 1000 \
                or _secret(label) or _filler(label) \
                or _labelled(label):
            return None
        out.append(label)
    return out


def clean_artifacts(value: Any) -> list:
    """Read-face artifacts: judged labels only, garbage dropped."""
    judged = artifacts_or_none(value)
    if judged is not None:
        return judged
    if type(value) is not list:
        return []
    out = []
    for item in list.__getitem__(value, slice(MAX_OWNERS_SCAN)):
        one = artifacts_or_none([item])
        if one:
            out.append(one[0])
            if len(out) >= MAX_ARTIFACTS:
                break
    return out


_WINDOW_RE = re.compile(r"[0-9]{1,2}:[0-9]{2}")
_COST_RE = re.compile(
    r"-?(?:0|[0-9]+)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


def window_shape_ok(value: Any) -> bool:
    """Canonical ASCII HH:MM spelling (range stays TS core).

    ``int()`` accepted fullwidth/Arabic digits, ``+8`` and
    ``0_5`` -- shadow spellings of one window beside the
    canonical form every other face stores.
    """
    return type(value) is str \
        and _WINDOW_RE.fullmatch(value.strip()) is not None


def window_or_none(value: Any) -> Optional[str]:
    """Canonical HH:MM window (range judged), else None.

    cron-check-h: stock garbage/out-of-range windows rode the
    routine read face verbatim beside the canonical form every
    write face stores.
    """
    if not window_shape_ok(value):
        return None
    hour, minute = value.strip().split(":")
    hour, minute = int(hour), int(minute)
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def cost_shape_ok(value: Any) -> bool:
    """Canonical cost spelling (bounds stay TS core).

    ``float()`` accepted fullwidth digits, ``1_000`` and ``+5``;
    a giant int crashed float() instead of reading invalid.
    """
    if value is None or (type(value) is str and value == ""):
        return True
    if type(value) is bool:
        return True  # TS core owns the bad_bool verdict
    if type(value) is int:
        return abs(value) <= 10 ** 12
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        text = value.strip()
        return len(text) <= 32 \
            and _COST_RE.fullmatch(text) is not None
    return False


def judged_routine_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_routine_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_routine_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def routine_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "routine config core refused"
    return parts
