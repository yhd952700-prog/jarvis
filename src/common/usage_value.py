"""Usage-ledger shape judgement (usage-ledger check 2026-12-26).

Single authority for the account usage ledger's label/id-set/
stored-row faces.  The old write face str()-ified whatever
arrived: a list model/session/key/space landed as its repr, a
100k route grade landed whole, ``estimated="false"`` read as
estimated, and cache tokens could exceed total input (the
meter clamps each cache leg separately, so read+write could
still exceed).  Read faces iterated a bare-string ``owners``
per character -- ``owners="alice"`` matched account ``"a"``
and hid alice's own rows -- and a stored text/blob token row
crashed every summary/events read.

Token-count range judgement stays with the existing token
authority (``limit_value.token_limit_or_none``, 1e12 ceiling);
this module only names the ledger's label caps, id-set shape,
cache invariant and stored-row cleaning.  Invalid writes read
None so the caller refuses fail-closed; stored garbage is
cleaned on read, never str()-ified into the record and never
allowed to poison totals.

Numeric verdicts (cache_within_input/usage_days/
stored_tokens/stored_estimated) live in the TS core
``usage.value`` (sidecar/src/usage-value-judgement.ts,
dual346 A); this module keeps probes only (kind plus
int/float repr, string codepoints). Label/id-set/text
shape stays local. Core unavailable: cache legs read
(0, 0), days read None, stored reads 0, estimated
reads False, fail closed. Former Python numeric
verdicts deleted.
"""
from __future__ import annotations

import datetime as _datetime
import math as _math
import unicodedata
from typing import Any, Optional


MAX_USAGE_MODEL_CHARS = 200
MAX_USAGE_ID_CHARS = 512
MAX_USAGE_SPACE_CHARS = 128
MAX_USAGE_ROUTE_CHARS = 64
MAX_USAGE_REASONING_CHARS = 200
#: Id-set bound for IN (...) faces (SQLite variables).
MAX_USAGE_IDS = 10000
#: Stored token ceiling, same bound as the write authority.
MAX_STORED_TOKENS = 1_000_000_000_000
#: Key-usage window ceiling (100 years); beyond is garbage,
#: not a window -- timedelta overflow crashed the face.
MAX_USAGE_DAYS = 36500


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr / codepoints.

    Bool carries its truth as int 1/0 so the core
    can tell stored True from stored False."""
    if value is None:
        return {"kind": "none", "int": None,
                "float": None, "text": None}
    if type(value) is bool:
        return {"kind": "bool",
                "int": "1" if value else "0",
                "float": None, "text": None}
    if type(value) is int:
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact, "text": None}
    if type(value) is float:
        return {"kind": "float", "int": None,
                "float": repr(value), "text": None}
    if type(value) is str:
        stripped = value.strip()
        points = [ord(ch) for ch in stripped] \
            if len(stripped) <= 1024 else None
        return {"kind": "str", "int": None,
                "float": None, "text": points}
    return {"kind": "invalid", "int": None,
            "float": None, "text": None}


def _judge(method: str, params: dict):
    from src.dual_engine.usage_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def _unsafe_label(value: str) -> bool:
    from src.common.audit_value import _unsafe as _audit_unsafe
    for index, ch in enumerate(value):
        code = ord(ch)
        if _audit_unsafe(ch) \
                or unicodedata.category(ch) in (
                    "Cc", "Cf", "Cs", "Zl", "Zp",
                    # PUA/unassigned/enclosing glyphs render as
                    # nothing portable and split one visual
                    # label into a shadow identity
                    # (usage-check-f; voice/catalog precedent).
                    "Co", "Cn", "Me") \
                or 0x20D0 <= code <= 0x20F0 \
                or code == 0x034F \
                or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xE0000 <= code <= 0xE007F \
                or code in (0x180B, 0x180C, 0x180D, 0x180F):
            # ZWNJ/ZWJ keep only between substance (Persian /
            # emoji joins); a joiner suffix is a shadow spelling.
            if ch in ("\u200c", "\u200d") \
                    and 0 < index < len(value) - 1 \
                    and value[index - 1] != " " \
                    and value[index + 1] != " ":
                continue
            return True
    return False


_SECRET_SEPARATORS = (
    " |./:\\·•・@#_+=~"
    "\u2010\u2011\u2012\u2013\u2014\u2015\u2212")


def _secret_label(value: str) -> bool:
    # Separator-split secret (usage-check-f): s@k-/sk#-/ghp/.
    # spellings read clean when only .|:_/ compacted.  Compact
    # every separator spelling, and judge separator-as-dash /
    # separator-as-underscore folds too (catalog precedent).
    from src.common.audit_value import _split_secret
    if _split_secret(value):
        return True
    compact = "".join(
        ch for ch in value if ch not in _SECRET_SEPARATORS)
    if compact != value and _split_secret(compact):
        return True
    for mark in ("-", "_"):
        folded = []
        for ch in value:
            if ch in _SECRET_SEPARATORS:
                if not folded or folded[-1] != mark:
                    folded.append(mark)
            else:
                folded.append(ch)
        text = "".join(folded)
        if text != value and _split_secret(text):
            return True
    return False


def _shadow_spelling(value: str) -> bool:
    """Mixed-script homoglyph spelling; pure non-Latin keeps."""
    if not any(ch.isascii() and ch.isalpha() for ch in value):
        return False
    from src.common.principal_names import shadow_fold_text
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", value)
        if not unicodedata.category(ch).startswith("M")
        and ch not in ("\u200c", "\u200d")).casefold()
    return shadow_fold_text(value) != demarked


def _squashed(value: str) -> str:
    from src.common.principal_names import shadow_fold_text
    return "".join(shadow_fold_text(value).split())


def _fields(value: Any, known, *,
            refuse_unknown: bool = False) -> Optional[dict]:
    """Known fields by exact/shadow spelling; conflicts refuse.

    Shadow-field judgement delegates to ``audit_value``; a
    fullwidth ``cost_complete`` is that field, never an absent
    one beside it."""
    if type(value) is not dict:
        return None
    from src.common.audit_value import _shadow_fields
    from src.common.principal_names import shadow_fold_text
    if refuse_unknown:
        folds = {shadow_fold_text(k) for k in known}
        for key in value:
            if type(key) is not str or len(key) > 4096 \
                    or shadow_fold_text(key) not in folds:
                return None
    return _shadow_fields(value, known)


def _word(value: Any, vocab) -> Optional[str]:
    """Vocabulary word by exact/shadow spelling, else None.

    Wrapped/leet stock spellings (``[priced]`` / ``pr1ced`` /
    ``[ok]``) read the true word (usage-check-g; cost-check-k
    precedent, retention shadow authority); homoglyph letters
    are a second spelling, not a wrapped stock word."""
    if type(value) is not str or len(value) > 128:
        return None
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(
        unicodedata.normalize("NFKC", value).strip())
    for word in vocab:
        if folded == shadow_fold_text(word):
            return word
    if any(not ch.isascii() and ch.isalpha() for ch in value):
        return None
    from src.common.retention_value import shadow_word
    squashed = {shadow_word(word): word for word in vocab}
    for candidate in (shadow_word(value),
                      shadow_word(value.replace("1", "i"))):
        if candidate in squashed:
            return squashed[candidate]
    return None


def _labelled_bad(label: str) -> bool:
    """Labelled PII/synonym-secret/leet text (usage-check-g).

    Judgement delegates to the mascot labelled authority,
    gated as oauth-check-j: a bare numbered identity
    (key1/ref1) is not a labelled value; without a separator
    only a leet sensitive word itself (passw0rd) judges, and
    a digit/long tail must ride."""
    import re
    from src.common.mascot_value import _labelled_bad_text
    from src.common.retention_value import shadow_word
    tail = re.split(r"[-_:\s\uff1a]", label)[-1]
    return bool(
        (re.search(r"[-_:\s\uff1a]", label)
         or shadow_word(label) in (
             "password", "secret", "token", "apikey"))
        and (any(ch.isdigit() for ch in label)
             or len(tail) >= 12)
        and _labelled_bad_text(label))


_RESERVED_PREFIXES = ("role:", "principal:", "human:")


def usage_label_or_none(value: Any, cap: int) -> Optional[str]:
    """Canonical single-line label: blank reads empty.

    NFKC + Zs folding + whitespace collapse is one identity
    (fullwidth/NBSP spellings were second model/actor/Space
    identities); homoglyph/filler/noncharacter/pure-
    punctuation/reserved and separator-split-secret spellings
    refuse.  Exact str only (evil subclass hooks forged
    identity); raw scan bounded, padded legitimate labels
    pass.  Analytics labels delegate here."""
    if value is None:
        return ""
    if type(value) is not str or len(value) > 8192:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Zl", "Zp")
           for ch in value):
        return None  # single-line: newline never folds in
    label = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in unicodedata.normalize("NFKC", value))
    label = " ".join(label.split())
    if not label:
        return ""
    if unicodedata.category(label[0]).startswith("M"):
        return None  # leading mark has no base character
    # Bare email is an identity, not a credential
    # (usage-check-g; principal keep list, approval authority);
    # labelled PII / synonym-secret / leet-sensitive text rode
    # the label beside the mascot/profile faces that already
    # refused it -- judgement delegates to mascot, bare topic
    # and prose keep.
    from src.common.approval_value import _bare_email
    # ci49: a dated key identifier (key-2026-01) is an id,
    # not a labelled credential value.
    import re as _re
    if _re.fullmatch(r"key-\d{4}-\d{2}", label):
        return label if len(label) <= cap else None
    if len(label) > cap or _unsafe_label(label) \
            or _shadow_spelling(label) \
            or (not _bare_email(label)
                and _secret_label(label)) \
            or _labelled_bad(label):
        return None
    if not any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in label):
        return None
    squashed = _squashed(label)
    if squashed in ("global_legacy", "__unassigned__") \
            or squashed.startswith(_RESERVED_PREFIXES):
        return None
    return label


def _usage_identity_or_none(value: Any,
                            cap: int) -> Optional[str]:
    """Usage identity (model/Space/id/gate/metric), else None.

    Blank reads "".  Namespace/reserved/Windows-alias/ADS/
    percent-encoded/dot-segment spellings posed as a second
    identity beside the bare one while principal/catalog
    faces already refused them (usage-check-f); judgement
    delegates to the principal and path authorities, no copy.
    Generic labels keep merchant/category spellings (CON/null
    stay legal there), so this never enters usage_label.
    ``llama3:8b`` / ``openai/gpt-4`` / ``read:docs`` / email
    shapes / bare ``%`` keep."""
    label = usage_label_or_none(value, cap)
    if not label:
        return label
    import re
    from src.common.approval_value import _reserved_identity
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        identity_edge_refused, reserved_principal_identity)
    if reserved_principal_identity(label):
        return None
    # Synonym/non-ASCII namespace, leet reserved, variant-
    # separator and wrapped spellings are the same second
    # identity (usage-check-g: account:/human+CJK/nu11/
    # alice•bob/[alice] rode model/Space/id beside the bare
    # name while grant/approval already refused them);
    # judgement delegates to the approval reserved and
    # principal/catalog edge authorities, synonym table as
    # grant-check-q.  ``openai/gpt-4`` / ``docs/guide: intro``
    # keep (usage-check-f).
    if _reserved_identity(label) \
            or _encoded_variant_refused(label) \
            or any(identity_edge_refused(seg)
                   for seg in label.replace("\\", "/").split("/")) \
            or re.match(
                r"(?i)(?:account|person|identity|contact|"
                r"operator|sender|author|creator|approver|"
                r"reviewer|manager|leader|staff|worker):",
                label):
        return None
    segments = label.replace("\\", "/").split("/")
    if any(seg in (".", "..") for seg in segments) \
            or label.endswith(".") or label.startswith(":") \
            or label.endswith(":") or ":$" in label \
            or (":" in label
                and label.rsplit(":", 1)[-1].casefold() == "ads") \
            or any(_windows_alias_stem(seg.split(":", 1)[0])
                   for seg in segments):
        return None
    for i, ch in enumerate(label[:-2]):
        if ch == "%" and all(
                c in "0123456789abcdefABCDEF"
                for c in label[i + 1:i + 3]):
            return None
    return label


def usage_space_or_none(value: Any) -> Optional[str]:
    """Space attribution: blank/global reads legacy empty.

    ``global`` (any case or shadow spelling) is not a Space
    id; it used to land as a fake Space of its own, invisible
    to both the legacy claim window and any real Space
    filter."""
    space = _usage_identity_or_none(value, MAX_USAGE_SPACE_CHARS)
    if space is None:
        return None
    return "" if _squashed(space) == "global" else space


def usage_id_set_or_none(value: Any) -> Optional[list]:
    """Id set for owners/visible-space faces.

    None stays None (unfiltered).  A bare string is ONE id --
    iterating it per character let ``owners="alice"`` match
    account ``"a"``.  Ids canonicalise to one identity and
    garbage drops fail-closed; an unrecognised container
    reads as the empty set (matches nothing), never as
    unfiltered.  Scan bounded, output capped."""
    if value is None:
        return None
    if type(value) is str:
        label = _usage_identity_or_none(value, MAX_USAGE_ID_CHARS)
        return [label] if label else []
    if type(value) in (list, tuple, set, frozenset):
        from src.common.grant_value import _shadow_dup
        ids: list = []
        seen: set = set()
        seen_plain: set = set()
        seen_shadow: set = set()
        for index, item in enumerate(value):
            if index >= 100000 or len(ids) >= MAX_USAGE_IDS:
                break
            label = _usage_identity_or_none(item, MAX_USAGE_ID_CHARS)
            # Case/leet-shadow spellings are one id
            # (usage-check-f/g): alice/ALICE/4lice carried
            # separate owner buckets; separator spellings
            # without leet stay distinct (grant authority).
            if label and _squashed(label) not in seen \
                    and not _shadow_dup(
                        label, seen_plain, seen_shadow):
                seen.add(_squashed(label))
                ids.append(label)
        return ids
    return []


def cache_within_input(tokens_in: int, cache_read: int,
                       cache_write: int) -> tuple:
    """Cache legs clamped so read+write never exceeds input.

    ``tokens_in`` is total input including cache (meter
    口径); uncached = in - read - write must not go negative
    and bill as a negative leg. Judgement in the TS core;
    core unavailable reads (0, 0), fail closed."""
    raw = _judge("cache_within_input", {
        "tokens_in": _fact(tokens_in),
        "cache_read": _fact(cache_read),
        "cache_write": _fact(cache_write)})
    if raw is None:
        return 0, 0
    read, _, write = raw.partition(",")
    return int(read), int(write)


def usage_days_or_none(value: Any) -> Optional[int]:
    """Key-usage window days: integral in [0, MAX], else None.

    Huge windows clamp to the ceiling (all-time intent),
    never timedelta-overflow; negative/garbage refuse.
    Judgement in the TS core; core unavailable reads
    None, fail closed."""
    raw = _judge("usage_days", {"value": _fact(value)})
    return None if raw is None else int(raw)


def stored_tokens(value: Any) -> int:
    """Stored token count cleaned: garbage reads 0, clamped.

    Text/blob rows crashed ``int()`` on every read; negative
    rows subtracted from totals; huge rows overflowed SQL
    SUM.  Only true numbers count, truncated toward zero.
    Judgement in the TS core; core unavailable reads 0."""
    raw = _judge("stored_tokens", {"value": _fact(value)})
    return 0 if raw is None else int(raw)


def stored_usage_text(value: Any) -> str:
    """Stored label cleaned to its canonical identity.

    Blob/fullwidth/filler/secret/pure-punctuation rows read
    empty instead of a second bucket or a repr; a stored
    newline cannot forge a line in exports/logs."""
    return usage_label_or_none(value, MAX_USAGE_ID_CHARS) or ""


def stored_estimated(value: Any) -> bool:
    """Only the canonical stored 1 reads estimated.

    ``estimated="false"`` (text affinity) bool()-read as True,
    marking a real-usage row as an estimate. Judgement in
    the TS core; core unavailable reads False."""
    raw = _judge("stored_estimated", {"value": _fact(value)})
    return raw == "1"


# --- Billing usage residual (usage-check 2026-12-27) ---
# Price table / model identity / aggregate shapes for
# BillingEngine: a list price table, container model key or
# secret-bearing price entry used to land whole; a tampered
# aggregate crashed usage_report; the usage_report verdict
# was trusted raw ("false" read unknown, string costs and
# out-of-range unknown indices rode into the report).
MAX_PRICE_MODELS = 10000
MAX_PRICE_VALUE = 1e12
_PRICE_FIELDS = ("input", "output", "cached_input", "cache_write")
_AGG_FIELDS = ("tokens_in", "tokens_out", "tokens_cache_read",
               "tokens_cache_write", "total_tokens", "cost",
               "unknown")


def _price_number(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= MAX_PRICE_VALUE:
        return None
    number = float(value)
    if not _math.isfinite(number) or number < 0 \
            or number > MAX_PRICE_VALUE:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def price_table_or_none(value: Any) -> Optional[dict]:
    """Cleaned deep copy of a price table, else None.

    Model keys are bounded single-line labels; entries are a
    finite non-negative number or a dict of only the four
    price fields (a secret key beside them refuses whole).
    """
    if type(value) is not dict or len(value) > MAX_PRICE_MODELS:
        return None
    table: dict = {}
    seen_names: set = set()
    for model, entry in value.items():
        name = usage_model_or_none(model)
        if not name or _squashed(name) in seen_names:
            return None
        seen_names.add(_squashed(name))
        if type(entry) is dict:
            entry = _fields(entry, _PRICE_FIELDS,
                            refuse_unknown=True)
            if not entry:
                return None
            cleaned = {}
            for field, raw in entry.items():
                number = _price_number(raw)
                if number is None:
                    return None
                cleaned[field] = number
            table[name] = cleaned
        else:
            number = _price_number(entry)
            if number is None:
                return None
            table[name] = number
    return table


def usage_model_or_none(value: Any) -> Optional[str]:
    """Billing model identity: bounded single-line, else None."""
    name = _usage_identity_or_none(value, MAX_USAGE_MODEL_CHARS)
    return name or None


def usage_aggregates_or_none(value: Any) -> Optional[list]:
    """Tampered aggregate table judged: [(model, agg copy)].

    Every field must be a finite non-negative number (unknown
    only 0/1); garbage reads None so the report fails closed
    instead of crashing or riding a repr into totals.
    """
    if type(value) is not dict or len(value) > MAX_PRICE_MODELS:
        return None
    rows = []
    seen: set = set()
    for model, agg in value.items():
        name = usage_model_or_none(model)
        agg = _fields(agg, _AGG_FIELDS)
        if name is None or _squashed(name) in seen or agg is None:
            return None
        seen.add(_squashed(name))
        cleaned = {}
        for field in _AGG_FIELDS:
            number = _price_number(agg.get(field, 0.0))
            if number is None:
                return None
            if field == "unknown" and number not in (0.0, 1.0):
                return None
            cleaned[field] = number
        rows.append((name, cleaned))
    return rows


# --- Usage report refill (usage-check-b 2026-12-27) ---
# judge_report trusted the verdict raw: container calls rode
# secret into the report, "false" read cost_complete, negative
# day/model indices wrapped to the last entry, numeric NaN
# costs and 9999 shares rode, container trend/days rode, and
# bare-string events / container created_at crashed or
# str()-ified. Only the TS core's real shapes refill now;
# counts/tokens/money delegate to spend_value, no copy.
_REPORT_ERRORS = ("ValueError", "TypeError", "OverflowError",
                  "ZeroDivisionError", "ForecastError")
_REPORT_TRENDS = ("stable", "increasing", "decreasing")


def usage_report_rows_or_none(value: Any) -> Optional[list]:
    if type(value) not in (list, tuple) or len(value) > 1000000:
        return None
    if any(type(row) is not dict for row in value):
        return None
    return list(value)


def usage_report_text_or_none(value: Any) -> Optional[str]:
    label = usage_label_or_none(value, 64)
    return label or None


def usage_report_days_or_none(value: Any) -> Optional[int]:
    if type(value) is not int or not 1 <= value <= MAX_USAGE_DAYS:
        return None
    return value


def _report_money(value: Any) -> Optional[float]:
    # TS sends canonical money strings; a numeric NaN is tamper.
    if type(value) is not str:
        return None
    from src.common.spend_value import spend_money_or_none
    return spend_money_or_none(value)


def _report_index(value: Any, size: int, seen: set) -> Optional[int]:
    from src.common.spend_value import spend_index_or_none
    return spend_index_or_none(value, size, seen)


def _report_agg(value: Any, size: int) -> Optional[dict]:
    from src.common.spend_value import (
        spend_count_or_none, spend_tokens_or_none)
    value = _fields(value, (
        "calls", "total_tokens", "cost", "cost_known_part",
        "cost_complete", "pricing_status", "unknown_models"))
    if value is None:
        return None
    calls = spend_count_or_none(value.get("calls"))
    tokens = spend_tokens_or_none(value.get("total_tokens"))
    known = _report_money(value.get("cost_known_part"))
    complete = value.get("cost_complete")
    status = _word(value.get("pricing_status"),
                   ("priced", "unknown_price"))
    unknown_raw = value.get("unknown_models")
    if None in (calls, tokens, known) or type(complete) is not bool \
            or status not in ("priced", "unknown_price") \
            or complete is not (status == "priced") \
            or type(unknown_raw) is not list \
            or len(unknown_raw) > 10000:
        return None
    seen: set = set()
    unknown = []
    for item in unknown_raw:
        index = _report_index(item, size, seen)
        if index is None:
            return None
        unknown.append(index)
    if complete is bool(unknown):
        return None
    if complete:
        cost = _report_money(value.get("cost"))
        if cost is None:
            return None
    else:
        if value.get("cost") is not None:
            return None
        cost = None
    return {"calls": calls, "total_tokens": tokens, "cost": cost,
            "cost_known_part": known, "cost_complete": complete,
            "pricing_status": status, "unknown_models": unknown}


def _report_share(value: Any) -> Optional[float]:
    share = _report_money(value)
    if share is None or not 0 <= share <= 100:
        return None
    return share


def _report_alloc(value: Any, key: str, size: int) -> Optional[list]:
    if type(value) is not list or len(value) > 10000:
        return None
    seen: set = set()
    out = []
    for row in value:
        row = _fields(row, (key, "cost_known_part", "share_pct"))
        if row is None:
            return None
        index = _report_index(row.get(key), size, seen)
        known = _report_money(row.get("cost_known_part"))
        raw_share = row.get("share_pct")
        share = None if raw_share is None else _report_share(raw_share)
        if index is None or known is None \
                or (raw_share is not None and share is None):
            return None
        out.append({key: index, "cost_known_part": known,
                    "share_pct": share})
    return out


def _report_buckets(value: Any, key: str, size: int,
                    names: int) -> Optional[list]:
    if type(value) is not list or len(value) > 10000:
        return None
    seen: set = set()
    out = []
    for row in value:
        if type(row) is not dict:
            return None
        index = _report_index(
            (_fields(row, (key,)) or {}).get(key), size, seen)
        agg = _report_agg(row, names)
        if index is None or agg is None:
            return None
        out.append({key: index, **agg})
    return out


def usage_report_error_or_none(value: Any) -> Optional[tuple]:
    """(error, message) for a judged error verdict, (None, None)
    for no error, None for garbage. Unknown errors and raw
    messages never echo; known conversion prefixes keep."""
    value = _fields(value, ("error", "message"))
    if value is None:
        return None
    error = _word(value.get("error"), _REPORT_ERRORS) \
        if value.get("error") is not None else None
    if value.get("error") is not None and error is None:
        return None
    if error is None:
        return (None, None)
    message = value.get("message")
    if type(message) is not str or len(message) > 512 \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in message):
        message = ""
    if error != "ForecastError" and not message.startswith((
            "invalid literal for int()",
            "int() argument must be",
            "could not convert string to float")):
        message = ""
    return (error, message)


def usage_report_verdict_or_none(value: Any, *, names: int,
                                 prev_names: int, days: int,
                                 months: int,
                                 empty: bool) -> Optional[dict]:
    from src.common.spend_value import (
        spend_count_or_none, spend_tokens_or_none)
    value = _fields(value, (
        "current", "previous", "daily", "monthly",
        "allocation_by_bot", "allocation_by_model", "compare",
        "active_days", "forecast_daily_avg",
        "forecast_next_30d", "forecast_trend",
        "forecast_confidence", "tip_unknown", "tip_empty",
        "tip_top_model", "tip_top_share_pct"))
    if value is None:
        return None
    current = _report_agg(value.get("current"), names)
    previous = _report_agg(value.get("previous"), prev_names)
    daily = _report_buckets(value.get("daily"), "day_code",
                            days, names)
    monthly = _report_buckets(value.get("monthly"), "month_code",
                              months, names)
    by_bot = _report_alloc(value.get("allocation_by_bot"),
                           "bot", names)
    by_model = _report_alloc(value.get("allocation_by_model"),
                             "model", names)
    compare_raw = _fields(value.get("compare"), (
        "calls_delta", "tokens_delta", "cost_known_delta"))
    if None in (current, previous, daily, monthly, by_bot,
                by_model) or type(compare_raw) is not dict:
        return None
    calls_delta = compare_raw.get("calls_delta")
    if type(calls_delta) is not int \
            or abs(calls_delta) > 10 ** 15:
        return None
    tokens_delta = spend_tokens_or_none(
        compare_raw.get("tokens_delta"))
    cost_delta = _report_money(compare_raw.get("cost_known_delta"))
    active = spend_count_or_none(value.get("active_days"))
    avg = _report_money(value.get("forecast_daily_avg"))
    nxt = _report_money(value.get("forecast_next_30d"))
    trend = _word(value.get("forecast_trend"), _REPORT_TRENDS)
    confidence = value.get("forecast_confidence")
    tip_unknown = value.get("tip_unknown")
    tip_empty = value.get("tip_empty")
    tip_model = value.get("tip_top_model")
    tip_share_raw = value.get("tip_top_share_pct")
    if None in (tokens_delta, cost_delta, active, avg, nxt) \
            or active != max(1, len(daily)) \
            or trend is None \
            or type(confidence) not in (int, float) \
            or not 0 <= confidence <= 1 \
            or type(tip_unknown) is not bool \
            or tip_unknown is not bool(current["unknown_models"]) \
            or type(tip_empty) is not bool \
            or tip_empty is not empty:
        return None
    if tip_model is None:
        if tip_share_raw is not None:
            return None
        tip_share = None
    else:
        tip_model = _report_index(tip_model, names, set())
        tip_share = _report_share(tip_share_raw)
        if tip_model is None or tip_share is None \
                or tip_share < 50:
            return None
    return {
        "current": current, "previous": previous, "daily": daily,
        "monthly": monthly, "allocation_by_bot": by_bot,
        "allocation_by_model": by_model,
        "compare": {"calls_delta": calls_delta,
                    "tokens_delta": tokens_delta,
                    "cost_known_delta": cost_delta},
        "active_days": active, "forecast_daily_avg": avg,
        "forecast_next_30d": nxt, "forecast_trend": trend,
        "forecast_confidence": float(confidence) + 0.0,
        "tip_unknown": tip_unknown, "tip_empty": tip_empty,
        "tip_top_model": tip_model,
        "tip_top_share_pct": tip_share}


# --- Usage summary presentation (usage-check-c 2026-12-27) ---
# /v1/usage adapter trusted its inputs raw: bool/float/negative
# window days read as a real window, huge/container crashed; a
# tampered events page (bare-string events, has_more="false")
# looped forever extending characters; summary garbage rode
# secret, "false" read cost_complete, bare unknown_models
# split per character, non-dict crashed; analytics/spend-gate/
# llm-eval side views rode secret keys, NaN and raw exception
# text. Only the real shapes refill now, else fail closed.
MAX_SUMMARY_ROWS = 10000
MAX_SUMMARY_EVENTS = 1000000
_MESSAGE_CHARS = 512


def usage_window_days_or_none(value: Any) -> Optional[int]:
    """Summary window: exact int in [1, 365] (Query range)."""
    if type(value) is not int or not 1 <= value <= 365:
        return None
    return value


def usage_page_or_none(value: Any) -> Optional[tuple]:
    """One events page -> (rows, has_more), else None.

    has_more only true bool and then rows must be non-empty,
    so a tampered page can never loop the pager forever."""
    value = _fields(value, ("events", "has_more"))
    if value is None:
        return None
    rows = value.get("events")
    has_more = value.get("has_more")
    if type(rows) is not list or len(rows) > 10000 \
            or type(has_more) is not bool \
            or (has_more and not rows) \
            or any(type(row) is not dict for row in rows):
        return None
    return list(rows), has_more


def _summary_count(value: Any) -> Optional[int]:
    # TS-decoded token legs arrive as integral floats.
    if type(value) is int:
        return value if 0 <= value <= 10 ** 15 else None
    if type(value) is float and _math.isfinite(value) \
            and value.is_integer() and 0 <= value <= 10 ** 15:
        return int(value)
    return None


def _summary_money(value: Any,
                   cap: float = 1e12) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= cap:
        return None
    number = float(value)
    if not _math.isfinite(number) or not 0 <= number <= cap:
        return None
    return number + 0.0  # -0.0 reads canonical 0.0


def _summary_text(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > _MESSAGE_CHARS:
        return None
    # analytics-check-c / usage-check-f: noncharacters/
    # fillers/CGJ/variation selectors, PUA/unassigned/
    # enclosing glyphs and separator-split secrets (s@k-)
    # rode summary text; unsafe/split judgement is the one
    # label authority above, no second copy.  Labelled PII /
    # bank-pin text rode cost_message (usage-check-g);
    # judgement delegates to the mascot labelled authority.
    if _unsafe_label(value) or _secret_label(value) \
            or _labelled_bad(value):
        return None
    return value


def _summary_model_row(value: Any) -> Optional[dict]:
    value = _fields(value, (
        "model", "tokens_in", "tokens_out", "tokens_cache_read",
        "tokens_cache_write", "total_tokens", "cost",
        "pricing_status", "message"))
    if value is None:
        return None
    model = usage_model_or_none(value.get("model"))
    if model is None:
        return None
    row: dict = {"model": model}
    for field in ("tokens_in", "tokens_out",
                  "tokens_cache_read", "tokens_cache_write",
                  "total_tokens"):
        number = _summary_count(value.get(field))
        if number is None:
            return None
        row[field] = number
    if row["total_tokens"] != row["tokens_in"] + row["tokens_out"]:
        return None
    # account_usage/economy-billing rows spell it "unknown";
    # the usage-grouping TS face spells it "unknown_price".
    # Accepting only the latter 502'd every summary containing
    # an unpriced model (ci33-skill).
    status = _word(value.get("pricing_status"),
                   ("priced", "unknown", "unknown_price"))
    message = _summary_text(value.get("message", ""))
    if status is None or message is None:
        return None
    if status == "priced":
        cost = _summary_money(value.get("cost"))
        if cost is None:
            return None
    else:
        if value.get("cost") is not None:
            return None
        cost = None
    row.update({"cost": cost, "pricing_status": status,
                "message": message})
    return row


def usage_summary_view_or_none(value: Any, *,
                               window: bool = False
                               ) -> Optional[dict]:
    """Judged summary/window totals, else None.

    Window face carries total instead of calls/tokens; tokens
    then sum from judged by_model rows. cost is the known
    part (numeric) and cost_complete only true bool,
    consistent with unknown_models."""
    value = _fields(value, (
        "calls", "total", "tokens_in", "tokens_out", "cost",
        "cost_complete", "unknown_models", "cost_message",
        "budget_note", "by_model"))
    if value is None:
        return None
    by_model_raw = value.get("by_model")
    if type(by_model_raw) is not list \
            or len(by_model_raw) > MAX_SUMMARY_ROWS:
        return None
    by_model = []
    seen_models: set = set()
    for entry in by_model_raw:
        row = _summary_model_row(entry)
        if row is None or _squashed(row["model"]) in seen_models:
            return None
        seen_models.add(_squashed(row["model"]))
        by_model.append(row)
    if window:
        calls = _summary_count(value.get("total"))
        tokens_in = sum(r["tokens_in"] for r in by_model)
        tokens_out = sum(r["tokens_out"] for r in by_model)
    else:
        calls = _summary_count(value.get("calls"))
        tokens_in = _summary_count(value.get("tokens_in"))
        tokens_out = _summary_count(value.get("tokens_out"))
    cost = _summary_money(value.get("cost"))
    complete = value.get("cost_complete")
    unknown_raw = value.get("unknown_models")
    cost_message = _summary_text(value.get("cost_message", ""))
    budget_note = _summary_text(value.get("budget_note", ""))
    if None in (calls, tokens_in, tokens_out, cost,
                cost_message, budget_note) \
            or type(complete) is not bool \
            or type(unknown_raw) is not list \
            or len(unknown_raw) > MAX_SUMMARY_ROWS:
        return None
    unknown = []
    for item in unknown_raw:
        name = usage_model_or_none(item)
        if name is None or _squashed(name) in {
                _squashed(u) for u in unknown}:
            return None
        unknown.append(name)
    if complete is bool(unknown):
        return None
    return {"calls": calls, "tokens_in": tokens_in,
            "tokens_out": tokens_out, "cost": cost,
            "cost_complete": complete,
            "unknown_models": unknown,
            "cost_message": cost_message,
            "budget_note": budget_note, "by_model": by_model}


def _summary_date_ok(text: str) -> bool:
    # ASCII digits only (fullwidth grouped as a shadow date);
    # future dates pin a fake fresh bucket (one day slack).
    if len(text) != 10 or text[4] != "-" or text[7] != "-" \
            or not text.replace("-", "").isascii() \
            or not text.replace("-", "").isdigit():
        return False
    try:
        day = _datetime.date(int(text[:4]), int(text[5:7]),
                             int(text[8:]))
    except ValueError:
        return False
    latest = _datetime.datetime.now(
        _datetime.timezone.utc).date() \
        + _datetime.timedelta(days=1)
    return 1970 <= day.year and day <= latest


def usage_analytics_view_or_none(value: Any) -> Optional[dict]:
    # Residual (analytics-check-b): the view echoed secret
    # version text, crashed on giant-int money, and carried
    # daily rows that did not reconcile with the totals (or an
    # unavailable verdict carrying fake numbers).  Empty
    # date/model are the cleaned-row shape and stay legal.
    # analytics-check-c: shadow field keys hid/duplicated the
    # true fields, fullwidth model was a second identity, and
    # split-secret version text rode.  Shadow-field judgement
    # delegates to audit_value; daily model identity is
    # judged here (usage-check-f).
    from src.common.analytics_value import analytics_version
    from src.common.audit_value import _shadow_fields
    if type(value) is not dict:
        return None
    value = _shadow_fields(value, (
        "engine", "available", "calls", "total_tokens",
        "cost_complete", "daily_by_model", "cost_known_part",
        "p95_total_tokens", "version", "note", "reason",
        "space_id"))
    if value is None \
            or type(value.get("engine")) is not str \
            or unicodedata.normalize(
                "NFKC", value["engine"]) != "duckdb" \
            or type(value.get("available")) is not bool:
        return None
    calls = _summary_count(value.get("calls"))
    tokens = _summary_count(value.get("total_tokens"))
    complete = value.get("cost_complete")
    daily_raw = value.get("daily_by_model")
    if None in (calls, tokens) or type(complete) is not bool \
            or type(daily_raw) is not list \
            or len(daily_raw) > MAX_SUMMARY_ROWS:
        return None
    known_raw = value.get("cost_known_part")
    known = None if known_raw is None else _summary_money(known_raw)
    if known_raw is not None and known is None:
        return None
    p95_raw = value.get("p95_total_tokens")
    p95 = None if p95_raw is None else _summary_money(
        p95_raw, cap=2 * MAX_STORED_TOKENS)
    if p95_raw is not None and p95 is None:
        return None
    if not value["available"]:
        if calls or tokens or daily_raw or known is not None \
                or p95 is not None or complete:
            return None
    elif known is None or bool(daily_raw) != bool(calls) \
            or (calls == 0) != (p95 is None) \
            or (p95 is not None and p95 > tokens):
        return None
    daily = []
    seen = set()
    sum_calls = sum_tokens = 0
    sum_cost = 0.0
    any_incomplete = False
    for entry in daily_raw:
        if type(entry) is not dict:
            return None
        entry = _shadow_fields(entry, (
            "date", "model", "calls", "tokens_in", "tokens_out",
            "total_tokens", "cost_complete", "cost_known_part"))
        if entry is None:
            return None
        date = _summary_text(entry.get("date"))
        # Daily model is an identity face (usage-check-f);
        # empty stays the cleaned-row shape.
        model = _usage_identity_or_none(
            entry.get("model"), MAX_USAGE_MODEL_CHARS)
        row_calls = _summary_count(entry.get("calls"))
        row_in = _summary_count(entry.get("tokens_in"))
        row_out = _summary_count(entry.get("tokens_out"))
        row_total = _summary_count(entry.get("total_tokens"))
        row_complete = entry.get("cost_complete")
        row_known_raw = entry.get("cost_known_part")
        row_known = None if row_known_raw is None else \
            _summary_money(row_known_raw)
        if None in (date, model, row_calls, row_in, row_out,
                    row_total) \
                or type(row_complete) is not bool \
                or (row_known_raw is not None
                    and row_known is None):
            return None
        if date and not _summary_date_ok(date):
            return None
        if row_calls < 1 or row_total != row_in + row_out:
            return None
        if row_complete and row_known is None:
            return None
        key = (date, _squashed(model))
        if key in seen:
            return None
        seen.add(key)
        sum_calls += row_calls
        sum_tokens += row_total
        sum_cost += row_known or 0.0
        any_incomplete = any_incomplete or not row_complete
        daily.append({"date": date, "model": model,
                      "calls": row_calls, "tokens_in": row_in,
                      "tokens_out": row_out,
                      "total_tokens": row_total,
                      "cost_known_part": row_known,
                      "cost_complete": row_complete})
    if value["available"] and (
            sum_calls != calls or sum_tokens != tokens
            or complete == any_incomplete
            or not _math.isclose(sum_cost, known,
                                 rel_tol=1e-9, abs_tol=1e-6)):
        return None
    view = {"engine": "duckdb", "available": value["available"],
            "calls": calls, "total_tokens": tokens,
            "daily_by_model": daily, "p95_total_tokens": p95,
            "cost_known_part": known, "cost_complete": complete}
    if "version" in value:
        version = analytics_version(value["version"])
        if version:
            view["version"] = version
    if "note" in value:
        note = _summary_text(value["note"])
        if note is not None:
            view["note"] = note
    if not value["available"]:
        view["reason"] = "分析引擎不可用"
    return view


def _gate_entries(value: Any, key: str) -> Optional[list]:
    if type(value) is not list or len(value) > MAX_SUMMARY_ROWS:
        return None
    from src.common.grant_value import _shadow_dup
    out = []
    seen: set = set()
    seen_plain: set = set()
    seen_shadow: set = set()
    for entry in value:
        entry = _fields(entry, (key, "state", "warnings",
                                "violations"))
        if entry is None:
            return None
        name = _usage_identity_or_none(entry.get(key), 512)
        state = _word(entry.get("state"),
                      ("ok", "warning", "paused"))
        # Leet-shadow employee is one gate bucket
        # (usage-check-g: alice/4lice two entries).
        if not name or _squashed(name) in seen \
                or _shadow_dup(name, seen_plain, seen_shadow) \
                or state is None:
            return None
        seen.add(_squashed(name))
        cleaned = {key: name, "state": state}
        for field in ("warnings", "violations"):
            items = entry.get(field)
            if type(items) is not list or len(items) > 100:
                return None
            rows = []
            for item in items:
                item = _fields(item, ("kind", "message", "used",
                                      "limit", "ratio"))
                if item is None:
                    return None
                kind = _summary_text(item.get("kind"))
                message = _summary_text(item.get("message", ""))
                if kind is None or message is None:
                    return None
                row = {"kind": kind, "message": message}
                for num in ("used", "limit", "ratio"):
                    if num in item:
                        number = _summary_money(item[num])
                        if number is None:
                            return None
                        row[num] = number
                rows.append(row)
            cleaned[field] = rows
        out.append(cleaned)
    return out


def _gate_limits(value: Any) -> Optional[dict]:
    if type(value) is not dict or len(value) > 20:
        return None
    from src.common.grant_value import _shadow_dup
    out = {}
    seen_plain: set = set()
    seen_shadow: set = set()
    for key, raw in value.items():
        name = _usage_identity_or_none(key, 512)
        if not name or _squashed(name) in {
                _squashed(k) for k in out} \
                or _shadow_dup(name, seen_plain, seen_shadow):
            return None
        if type(raw) is bool:
            out[name] = raw
        else:
            number = _summary_money(raw)
            if number is None:
                return None
            out[name] = number
    return out


def usage_spend_gate_view_or_none(value: Any) -> Optional[dict]:
    value = _fields(value, (
        "employees", "tasks", "truncated", "suggested_limits",
        "default_limits"))
    if value is None:
        return None
    employees = _gate_entries(value.get("employees"), "employee")
    tasks = _gate_entries(value.get("tasks"), "task_id")
    truncated = value.get("truncated", False)
    suggested = _gate_limits(value.get("suggested_limits", {}))
    default = _gate_limits(value.get("default_limits", {}))
    if None in (employees, tasks, suggested, default) \
            or type(truncated) is not bool:
        return None
    return {"employees": employees, "tasks": tasks,
            "truncated": truncated,
            "suggested_limits": suggested,
            "default_limits": default}


def usage_llm_eval_view_or_none(value: Any) -> Optional[dict]:
    value = _fields(value, ("engine", "total", "by_metric",
                            "space_id", "unavailable"))
    if value is None \
            or _word(value.get("engine"),
                     ("opik-local",)) is None:
        return None
    total = _summary_count(value.get("total"))
    rows_raw = value.get("by_metric")
    space = value.get("space_id")
    if total is None or type(rows_raw) is not list \
            or len(rows_raw) > MAX_SUMMARY_ROWS \
            or (space is not None
                and usage_space_or_none(space) != space):
        return None
    rows = []
    seen: set = set()
    for entry in rows_raw:
        entry = _fields(entry, ("metric", "count", "avg",
                                "min", "max"))
        if entry is None:
            return None
        metric = _usage_identity_or_none(entry.get("metric"), 128)
        count = _summary_count(entry.get("count"))
        numbers = {}
        for field in ("avg", "min", "max"):
            raw = entry.get(field)
            if type(raw) not in (int, float) \
                    or (type(raw) is int
                        and abs(raw) > 10 ** 12) \
                    or not _math.isfinite(float(raw)) \
                    or abs(float(raw)) > 1e12:
                return None
            numbers[field] = float(raw) + 0.0
        if not metric or _squashed(metric) in seen or not count \
                or not numbers["min"] <= numbers["avg"] \
                <= numbers["max"]:
            return None
        seen.add(_squashed(metric))
        rows.append({"metric": metric, "count": count, **numbers})
    if total != sum(r["count"] for r in rows):
        return None
    view = {"engine": "opik-local", "total": total,
            "by_metric": rows, "space_id": space}
    if value.get("unavailable") is True:
        view["unavailable"] = True
    return view
