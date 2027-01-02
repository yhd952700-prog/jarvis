"""Budget shape judgement (budget check 2026-12-26,
dual341 A numeric verdicts to TS).

Single authority for the employee/task spend gate shapes
in ``src/ai/budget.py`` (threshold verdicts stay with the
Paperclip ``budget_policy`` engine; this module only
judges shapes).  Probes before the fix: a stored task
policy of ``"garbage"`` crashed the task hard gate with
TypeError (the employee side already had a safe-policy
read, the task side did not); a release grant of
``extra_cost=1e308`` was persisted and then crashed every
later evaluation, and a stored release expiring in ten
years with ``extra_calls=10**30`` crashed the summary;
grants accepted bool ``True`` as $1, truncated
``extra_calls=1.9``, str()-ified a list reason and raised
bare ValueError on ``"abc"``; ``cost_limit=10**400`` and
``warn_ratio=10**400`` OverflowError'd instead of reading
as invalid budget parameters; ``enabled="maybe"``
silently enabled.

Numeric verdicts live in the TS core ``budget.value``
(sidecar/src/budget-value-judgement.ts); this module
keeps probes only (kind plus int/float repr; no policy
text crosses IPC) and the period/task-id/reason text
shapes.  Write faces raise ValueError (the caller maps
it to its BudgetError/400); stored faces cap or skip
garbage so a hand-edited row can neither crash the gate
nor lift it forever.  Core unavailable fails closed:
write faces raise (never read unlimited), stored extras
read zero.  Caps mirror the existing policy caps: cost
1e9, calls 1e9, tokens 1e12, release window 720 hours.
Former Python numeric verdicts deleted.
"""
from __future__ import annotations

import math
import re
import unicodedata
from decimal import Decimal
from fractions import Fraction
from typing import Any, Dict, Optional
from .distill_value import bare_email_text
from src.common.policy_value import has_substance
from src.common.session_value import secret_shaped_text
from src.common.path_value import filler_or_noncharacter
from src.common.policy_value import judged_cap_or_none as _judged_cap_or_none
from src.common.policy_value import SEPARATOR_ENCLOSING_MARK_CATEGORIES
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_budget_params = _failure_params_judged
_judged_cap = _judged_cap_or_none  # sole authority: policy_value.judged_cap_or_none (ci-other-cluster-a20)

MAX_BUDGET_COST = 1e9
MAX_BUDGET_CALLS = 1_000_000_000
MAX_BUDGET_TOKENS = 1_000_000_000_000
MAX_RELEASE_HOURS = 720.0
MAX_TASK_ID_CHARS = 256
MAX_RELEASE_REASON_CHARS = 200
BUDGET_PERIODS = ("day", "week", "month")
MAX_TEXT_INPUT_CHARS = 16_384
MAX_FACT_TEXT_CHARS = 128


_secret_shaped = secret_shaped_text  # sole authority (ci-other-cluster-a18)


def _unsafe_text(text: str) -> bool:
    # Me enclosing marks (U+20D0-U+20F0) split one visual
    # identity into shadow spellings (redteam-check-e;
    # redteam-d fixed member/space, budget missed it).
    return any(unicodedata.category(ch)[0] == "C"
               or unicodedata.category(ch) in SEPARATOR_ENCLOSING_MARK_CATEGORIES
               or 0x20D0 <= ord(ch) <= 0x20F0
               for ch in text)


_filler_or_noncharacter = filler_or_noncharacter  # sole authority (ci-other-cluster-a18)


def _mixed_homoglyph(text: str) -> bool:
    from src.common.path_value import mixed_homoglyph

    return mixed_homoglyph(text)


def _split_secret(text: str) -> bool:
    from src.common.path_value import _split_secret_shape

    return _split_secret_shape(text)


_has_substance = has_substance  # sole authority (ci-other-cluster-a18)


def _canonical_text(text: str) -> str:
    """One identity spelling: NFKC + Zs folding + collapse.

    Fullwidth/NFD/NBSP/multi-space spellings were second
    budget identities beside the canonical one
    (budget-check-h); judgement/display now share this.
    """
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in folded)
    return " ".join(folded.split())


def _shadow_unsafe(text: str) -> bool:
    # Variation selectors are shadow suffixes on identity /
    # verdict-key faces (reason body text keeps emoji VS).
    return (_unsafe_text(text)
            or _filler_or_noncharacter(text)
            or _mixed_homoglyph(text)
            or any(0xFE00 <= ord(ch) <= 0xFE0F
                   or 0xE0100 <= ord(ch) <= 0xE01EF
                   for ch in text))


_bare_email = bare_email_text


def _labelled_or_secret(text: str) -> bool:
    """Labelled PII / synonym-secret value / leet sensitive
    spelling (budget-check-l; member-check-k shape).
    Delegates to the redaction / retention / privacy
    authorities; a bare email and bare topic words keep."""
    if _bare_email(text):
        return False
    from src.common.privacy_value import _is_plaintext_field
    if _is_plaintext_field(text) and any(
            ch.isdigit() or ch == "@" for ch in text):
        return True
    if not any(ch.isdigit() or ch in ":：" for ch in text):
        return False
    from src.common.redaction import pii_violations
    from src.common.retention_value import _joined_secret
    for copy in {text, text.replace("-", " "),
                 text.replace("-", "：")}:
        if pii_violations(copy) or _joined_secret(copy):
            return True
    return False


def _reserved_identity(text: str) -> bool:
    # One reserved-identity authority (approval_value);
    # the duplicated prefix list here is deleted
    # (redteam-check-m separator spellings included).
    from src.common.approval_value import _reserved_identity as judge

    return judge(text)


def shadow_fields_or_none(value: Any, known) -> Optional[dict]:
    """Known fields by exact or shadow spelling; conflict None.

    A fullwidth ``cost_limit``/``calls``/``employees`` is that
    field, never an absent one beside it: exact-key reads
    erased shadow-spelled usage to zero, reset a shadow
    policy to defaults and read a shadow top level as an
    empty store (budget-check-k).  Judgement delegates to
    the audit shadow-field authority; unknown keys drop.
    """
    from src.common.audit_value import _shadow_fields

    if type(value) is not dict:
        return None
    return _shadow_fields(value, known)


def _ascii_numeric_text(value: Any) -> bool:
    # Python int()/float() silently canonicalise underscore
    # and non-ASCII digit spellings ("1_000", fullwidth or
    # Arabic-Indic digits) that the TS core reads as
    # garbage; the fact probe must not mint a real limit
    # from a shadow spelling (budget-check-j).
    return type(value) is not str or all(
        ch in "0123456789+-.eE \t" for ch in value)


def _int_fact(value: Any):
    if not _ascii_numeric_text(value):
        return None
    if type(value) is int and value.bit_length() > 63:
        return "overflow_neg" if value < 0 else "overflow_pos"
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if number.bit_length() > 63:
        return "overflow_neg" if number < 0 else "overflow_pos"
    return str(number)


def _float_fact(value: Any):
    if not _ascii_numeric_text(value):
        return None
    try:
        return repr(float(value))
    except OverflowError:
        return "overflow"
    except (TypeError, ValueError):
        return None


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr; verdict in TS.

    Exact types only (budget-check-g): str/int/float
    subclasses forged facts through strip/int/float hooks
    and arbitrary int()/float()-able objects ran hooks in
    judgement.  Exact Decimal/Fraction keep the old
    limit/cost contract kind, bounded so a huge exponent
    cannot materialise a giant int.
    """
    invalid = {"kind": "invalid", "int": None, "float": None}
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if type(value) is bool:
        return {"kind": "bool", "int": None, "float": None}
    if type(value) is str:
        if (type(value) is str and value == ""):
            return {"kind": "empty", "int": None, "float": None}
        if len(value) > MAX_FACT_TEXT_CHARS:
            return {"kind": "str", "int": None, "float": None}
        return {"kind": "str", "int": _int_fact(value),
                "float": _float_fact(value)}
    if type(value) is int:
        return {"kind": "int", "int": _int_fact(value),
                "float": _float_fact(value)}
    if type(value) is float:
        return {"kind": "float", "int": None,
                "float": repr(value)}
    if type(value) is Decimal:
        if not value.is_finite() or abs(value.adjusted()) > 18:
            if value.is_nan() or value.is_infinite():
                return {"kind": "other", "int": None,
                        "float": _float_fact(value)}
            return invalid
    elif type(value) is Fraction:
        if value.numerator.bit_length() > 63 or \
                value.denominator.bit_length() > 63:
            return invalid
    else:
        return invalid
    return {"kind": "other", "int": _int_fact(value),
            "float": _float_fact(value)}


def _judge(method: str, params: dict):
    from src.dual_engine.budget_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if type(verdict) is dict else None


def _optional(method: str, params: dict, message: str):
    verdict = _judge(method, params)
    if not verdict or verdict.get("ok") is not True:
        raise ValueError(message)
    raw = verdict.get("value")
    if raw is None:
        return None
    if type(raw) is not str or len(raw) > 64:
        raise ValueError(message)
    return raw


def limit_int_or_none(value: Any, maximum: int) -> Optional[int]:
    """Optional count limit: None/"" is explicit unlimited.

    Raises ValueError on garbage (bool, non-integer float,
    non-numeric, negative, over maximum, huge int).
    """
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None:
        raise ValueError("count limit must be an integer in range")
    raw = _optional("limit_int", {
        "value": _fact(value), "maximum": str(cap)},
        "count limit must be an integer in range")
    if raw is None:
        return None
    number = int(raw)
    if not 0 <= number <= cap:
        raise ValueError("count limit must be an integer in range")
    return number


def cost_limit_or_none(value: Any) -> Optional[float]:
    """Optional cost limit in [0, 1e9]; None/"" unlimited.

    Raises ValueError on garbage, including huge ints
    whose float() OverflowErrors (10**400) and NaN/Inf
    spellings that would never trigger the cap.
    """
    raw = _optional("cost_limit", {"value": _fact(value)},
                    "cost limit must be a number in range")
    if raw is None:
        return None
    number = float(raw)
    if not math.isfinite(number) or not 0 <= number <= MAX_BUDGET_COST:
        raise ValueError("cost limit must be a number in range")
    return number + 0.0


def warn_ratio_or_none(value: Any) -> Optional[float]:
    """Warn ratio strictly inside (0, 1); None/"" unset."""
    raw = _optional("warn_ratio", {"value": _fact(value)},
                    "warn ratio must be inside (0, 1)")
    if raw is None:
        return None
    number = float(raw)
    if not 0 < number < 1:
        raise ValueError("warn ratio must be inside (0, 1)")
    return number + 0.0


def period_or_none(value: Any) -> Optional[str]:
    """day/week/month, case/space normalised, else None.

    Shadow spellings (fullwidth/homoglyph/zero-width) read
    the true period, never garbage beside it
    (budget-check-h).
    """
    if type(value) is not str or len(value) > 64:
        return None
    from src.common.principal_names import shadow_fold_text

    period = " ".join(shadow_fold_text(value).split())
    if period in BUDGET_PERIODS:
        return period
    # Wrapped/leet period ([month]/m0nth) read unknown and
    # the caller fell back to "day", resetting a month
    # policy's window (budget-check-l); shadow-word
    # judgement delegates to retention (1 respells l/i).
    from src.common.retention_value import shadow_word
    for candidate in {shadow_word(value),
                      shadow_word(value.replace("1", "i"))}:
        if candidate in BUDGET_PERIODS:
            return candidate
    return None


_TASK_ID_CACHE: dict = {}
_PLAIN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,255}$")


def task_id_or_none(value: Any) -> Optional[str]:
    # shard19: pure id judgement re-run for every record of
    # every budget-store scan (agent_id ambiguity check),
    # serialised behind the process write lock; the
    # 20-concurrent x 10-round closure test timed out at
    # 300s. Success-only memo for plain ids, bounded
    # (label-cache precedent); refused/secret-shaped text
    # is never retained, semantics unchanged.
    if type(value) is str and _PLAIN_ID_RE.match(value):
        hit = _TASK_ID_CACHE.get(value)
        if hit is not None:
            return hit
        result = _task_id_or_none_uncached(value)
        if result is not None:
            if len(_TASK_ID_CACHE) >= 8192:
                _TASK_ID_CACHE.clear()
            _TASK_ID_CACHE[value] = result
        return result
    return _task_id_or_none_uncached(value)


def _task_id_or_none_uncached(value: Any) -> Optional[str]:
    """Single-line task id within cap, else None.

    A list id used to str()-ify into a repr key and an
    empty id evaluated the default cap and passed the
    hard gate; both are invalid shapes now.  Exact str
    only and secret-shaped ids are refused
    (budget-check-g: subclasses forged ids, secret ids
    rode stored views).
    """
    if type(value) is not str or len(value) > 4096:
        return None
    if _shadow_unsafe(value):
        return None
    tid = _canonical_text(value)
    if not tid or len(tid) > MAX_TASK_ID_CHARS:
        return None
    # Windows-alias/path ids (CON/trailing dot/ADS/slash)
    # were a second budget bucket beside the bare identity
    # while space/member/oauth refused them
    # (redteam-check-m); component judgement delegates to
    # the path authority, café/Chinese ids keep.
    from src.common.path_value import component_or_none

    # Wrapped/tail-variant, overlay, variant-separator,
    # non-ASCII-namespace, leet-reserved and labelled
    # PII/secret ids posed beside the bare id while
    # member/goal/tag faces already refused them; a bare
    # email id was refused by the split-secret/component
    # scan (principal/label定版 keeps it, labelled email
    # still refuses) (budget-check-l).  Edge/overlay
    # judgement delegates to principal_names, label shape
    # to catalog, namespace copies to grant.
    from src.common.catalog_value import _leet_reserved_refused
    from src.common.grant_value import _nonascii_separator_copies
    from src.common.principal_names import (
        _VARIANT_SEPARATORS, identity_edge_refused,
        overlay_mark_refused, reserved_principal_identity)
    bare_email = _bare_email(tid)
    if not _has_substance(tid) or _reserved_identity(tid) \
            or identity_edge_refused(tid) \
            or overlay_mark_refused(tid) \
            or _leet_reserved_refused(tid) \
            or any(ch in _VARIANT_SEPARATORS for ch in tid) \
            or _labelled_or_secret(tid) \
            or any(reserved_principal_identity(copy)
                   for copy in _nonascii_separator_copies(tid)) \
            or (not bare_email
                and (component_or_none(tid) is None
                     or _split_secret(tid))):
        return None
    return tid


def id_or_none(value: Any) -> Optional[str]:
    """Single-line identity (agent/space) within cap.

    Empty/None reads "" (unbound); containers and other
    non-text read None -- a dict agent_id used to
    str()-ify into a repr key (secret included) that
    was stored and echoed (budget check 2026-12-27).
    """
    if value is None:
        return ""
    if type(value) is not str or len(value) > 4096:
        return None
    if not value.strip():
        return ""
    return task_id_or_none(value)


def _clean_text(value: Any, maximum: int) -> Optional[str]:
    cap = _judged_cap(maximum, 10_000)
    if cap is None or type(value) is not str:
        return None
    if len(value) > MAX_TEXT_INPUT_CHARS:
        return None
    if _filler_or_noncharacter(value) or _mixed_homoglyph(value):
        return None
    text = _canonical_text(value)
    if not text:
        return ""
    # Labelled PII/secret values and overlay spellings rode
    # stored name/model/reason text; a bare email was
    # refused by the split-secret scan (budget-check-l).
    from src.common.principal_names import overlay_mark_refused
    if _unsafe_text(text) or not _has_substance(text) \
            or overlay_mark_refused(text) \
            or _labelled_or_secret(text) \
            or (not _bare_email(text) and _split_secret(text)):
        return None
    return text[:cap]


def text_or_empty(value: Any, maximum: int = 128) -> str:
    """Stored display text: judged single-line or ""."""
    return _clean_text(value, maximum) or ""


def release_grant(extra_cost: Any, extra_calls: Any,
                  extra_tokens: Any, hours: Any,
                  reason: Any) -> Dict[str, Any]:
    """Judged release grant fields or ValueError.

    Strict numbers only: bool is not $1, 1.9 calls is not
    1 call, "5" is not a measured grant, and 1e308 is not
    a release -- it persisted and crashed every later
    evaluation.  Reason is text, single-line, capped.
    """
    verdict = _judge("release", {
        "extra_cost": _fact(extra_cost),
        "extra_calls": _fact(extra_calls),
        "extra_tokens": _fact(extra_tokens),
        "hours": _fact(hours)})
    if not verdict or verdict.get("ok") is not True:
        raise ValueError("release grant numbers out of range")
    if reason is None:
        text = ""
    else:
        cleaned = _clean_text(reason, MAX_RELEASE_REASON_CHARS)
        if cleaned is None:
            raise ValueError("reason must be text")
        text = cleaned
    try:
        grant = {"extra_cost": float(verdict["extra_cost"]) + 0.0,
                 "extra_calls": int(verdict["extra_calls"]),
                 "extra_tokens": int(verdict["extra_tokens"]),
                 "hours": float(verdict["hours"]) + 0.0,
                 "reason": text}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "release grant numbers out of range") from exc
    if not (math.isfinite(grant["extra_cost"])
            and 0 <= grant["extra_cost"] <= MAX_BUDGET_COST
            and 0 <= grant["extra_calls"] <= MAX_BUDGET_CALLS
            and 0 <= grant["extra_tokens"] <= MAX_BUDGET_TOKENS
            and math.isfinite(grant["hours"])
            and 0 < grant["hours"] <= MAX_RELEASE_HOURS):
        raise ValueError("release grant numbers out of range")
    return grant


def stored_release_extra(releases: Any) -> Dict[str, float]:
    """Capped extra sums from stored active releases.

    Each stored extra is judged and capped at the policy
    caps and the sum is capped too, so a hand-edited
    1e308/10**30 row cannot crash evaluation or lift the
    gate past every legal limit.  Non-finite/negative/
    non-numeric extras contribute nothing.  Exact rows
    only, bounded before IPC, and a tampered verdict is
    clamped to the same caps (budget-check-g).
    """
    totals = {"extra_calls": 0.0, "extra_tokens": 0.0,
              "extra_cost": 0.0}
    if type(releases) not in (list, tuple):
        return totals
    # Shadow field spellings are the same fields, and a
    # garbage prefix must not mask real releases past the
    # row cap: bounded scan, judged-row cap unchanged,
    # exact+shadow conflict fails closed (budget-check-h).
    rows = []
    for row in releases[:100_000]:
        if type(row) is not dict:
            continue
        fields = shadow_fields_or_none(row, totals)
        if fields is None:
            return totals
        if not fields:
            continue
        rows.append({key: _fact(fields.get(key)) for key in totals})
        if len(rows) >= MAX_RELEASE_ROWS:
            break
    verdict = _judge("stored_extra", {"rows": rows})
    if not verdict:
        return totals
    caps = {"extra_calls": MAX_BUDGET_CALLS,
            "extra_tokens": MAX_BUDGET_TOKENS,
            "extra_cost": MAX_BUDGET_COST}
    judged = {}
    for key, cap in caps.items():
        value = verdict.get(key)
        if type(value) is str:
            # TS verdict 回传数字字符串（stored_extra 实测 '2'/'5'）；
            # 只认有界十进制串，垃圾串仍读零（fail-closed）。
            if len(value) > 32:
                return totals
            try:
                value = float(value)
            except ValueError:
                return totals
        if type(value) not in (int, float):
            return totals
        if type(value) is int and value.bit_length() > 63:
            judged[key] = float(cap) if value > 0 else 0.0
            continue
        number = float(value)
        judged[key] = (min(max(number, 0.0), float(cap)) + 0.0
                       if math.isfinite(number) else 0.0)
    return judged


def context_window_or_none(value: Any,
                           maximum: int = 1_000_000) -> Optional[int]:
    """True-int context window in [1, maximum], else None.

    Bool is not a 1-token window and 10**30 is not a
    configured window (budget-check-b probes); garbage
    reads unset so resolution falls through honestly.
    """
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None or type(value) is not int:
        return None
    return value if 1 <= value <= cap else None


def count_or_none(value: Any,
                  maximum: int = 1_000_000) -> Optional[int]:
    """True-int count in [0, maximum], else None."""
    cap = _judged_cap(maximum, MAX_BUDGET_TOKENS)
    if cap is None or type(value) is not int:
        return None
    return value if 0 <= value <= cap else None


def seq_tag_or_empty(value: Any) -> str:
    """Summary ``[#seq]`` tag from a judged seq only.

    A container seq used to repr (secret included) into
    the deterministic summary text.
    """
    if type(value) is int:
        return f"[#{value}] " if 0 <= value <= 10**12 else ""
    text = task_id_or_none(value)
    return f"[#{text}] " if text else ""


def amount_or_none(value: Any) -> Optional[float]:
    """Real money amount: int/float, never bool.

    reserve(True) used to encode as a 1.0 fact and hold
    $1 (budget-check-c probe); bool is not money.
    """
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    number = float(value)
    # A negative or astronomical reserve is not real money:
    # it judged, rode the reserved dict and could credit the
    # bucket on consume (redteam-check-o).
    return (number + 0.0 if math.isfinite(number)
            and 0 <= number <= MAX_BUDGET_COST else None)


def reservation_id_or_none(value: Any) -> Optional[str]:
    """Judged reservation id; unhashable ids crashed raw."""
    return task_id_or_none(value)


def verdict_accepted(verdict: Any) -> bool:
    """Only a true True accepts; "false" used to reserve.

    A shadow ``accepted`` spelling is that field; an
    exact+shadow conflict fails closed (budget-check-h).
    """
    if type(verdict) is not dict:
        return False
    fields = shadow_fields_or_none(verdict, {"accepted"})
    if fields is not None and fields.get("accepted") is True:
        # A wrapped/leet shadow beside the exact field with
        # a different value is a conflict, never an accept
        # (budget-check-l).
        from src.common.retention_value import shadow_word
        for key, val in dict.items(verdict):
            if type(key) is str and key != "accepted" and (
                    shadow_word(key) == "accepted"
                    or shadow_word(key.replace("1", "i"))
                    == "accepted") and val is not True:
                return False
        return True
    # Wrapped/leet accepted key ([accepted]/4ccepted) is
    # that field; shadow-word judgement delegates to
    # retention (budget-check-l).
    from src.common.retention_value import shadow_word
    seen = []
    for key, val in dict.items(verdict):
        if type(key) is str and (
                shadow_word(key) == "accepted"
                or shadow_word(key.replace("1", "i"))
                == "accepted"):
            seen.append(val)
    return bool(seen) and all(val is True for val in seen)


def decoded_number_or_none(fact: Any) -> Optional[float]:
    """Judged encoded-number fact, else None (fail closed).

    Garbage verdict numbers used to crash float() raw and
    could ride container repr into errors.  Exact dict /
    exact value only: evil get/eq forged nan
    (budget-check-g).
    """
    if type(fact) is not dict:
        return None
    value = fact.get("value")
    if type(value) is str:
        return {"nan": float("nan"), "inf": float("inf"),
                "-inf": float("-inf"), "-0": 0.0}.get(value)
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    number = float(value)
    return number + 0.0 if math.isfinite(number) else None


def budget_verdict_or_none(value: Any):
    """Bounded plain snapshot of a verdict, else None.

    Shallow copies let nested mutation ride back into the
    judged verdict and evil dicts forged fields
    (budget-check-g); only exact plain shapes survive,
    secret-shaped text refuses the whole verdict.
    """
    budget = [10_000]

    def snapshot(item: Any, depth: int):
        budget[0] -= 1
        if budget[0] < 0 or depth > 6:
            raise ValueError
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            if item.bit_length() > 63:
                raise ValueError
            return item
        if type(item) is float:
            if not math.isfinite(item) or abs(item) > 1e15:
                raise ValueError
            return item + 0.0
        if type(item) is str:
            if len(item) > 4096 or _shadow_unsafe(item) \
                    or _labelled_or_secret(item) \
                    or (not _bare_email(item)
                        and _split_secret(item)):
                raise ValueError
            return item
        if type(item) in (list, tuple):
            if len(item) > 10_000:
                raise ValueError
            return [snapshot(v, depth + 1) for v in item]
        if type(item) is dict:
            if len(item) > 10_000:
                raise ValueError
            out = {}
            for key, val in item.items():
                if type(key) is not str or len(key) > 256 \
                        or _shadow_unsafe(key) or _split_secret(key):
                    raise ValueError
                # Shadow duplicate keys (a / fullwidth a) are
                # one field, never two (budget-check-h);
                # leet/wrapped duplicates (4uthor/[author])
                # likewise (budget-check-l, retention
                # shadow-word delegation).
                name = _canonical_text(key)
                from src.common.retention_value import shadow_word
                shadow = shadow_word(key)
                shadow_i = shadow_word(key.replace("1", "i"))
                if not name or not _has_substance(name) \
                        or name in out \
                        or any(shadow_word(existing) in
                               (shadow, shadow_i)
                               or shadow_word(
                                   existing.replace("1", "i"))
                               in (shadow, shadow_i)
                               for existing in out):
                    raise ValueError
                out[name] = snapshot(val, depth + 1)
            return out
        raise ValueError

    if type(value) is not dict:
        return None
    try:
        return snapshot(value, 0)
    except (ValueError, RecursionError):
        return None


MAX_BUDGET_STORE_BYTES = 16 * 1024 * 1024
MAX_SNAPSHOT_COUNT = 1_000_000_000_000
MAX_RELEASE_ROWS = 1000
MAX_USAGE_BUCKETS = 1000


def snapshot_count(value: Any) -> int:
    """Provider snapshot count: true int / integral float.

    "5" counted as 5, 1.9 truncated to 1 and 1e30 rode
    into stored usage (budget-check-e probes); garbage
    reads 0 here (dispatch fallback still counts 1 call).
    """
    if type(value) is int:
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    if type(value) is float and value.is_integer():
        return int(value) if 0 <= value <= MAX_SNAPSHOT_COUNT else 0
    return 0


def stored_count_or_none(value: Any) -> Optional[int]:
    """Stored usage count, else None (caller poisons).

    A stored "5" or 10**40 used to count at face value;
    only true int / integral float within the snapshot
    cap is a count we could have written.
    """
    if value is None or (type(value) is str and value == ""):
        return 0
    if type(value) is int:
        return value if 0 <= value <= MAX_SNAPSHOT_COUNT else None
    if type(value) is float and value.is_integer():
        return int(value) if 0 <= value <= MAX_SNAPSHOT_COUNT else None
    return None


def judged_release_row(row: Any) -> Optional[Dict[str, Any]]:
    """Cleaned stored release row for views, else None.

    Raw rows echoed into the budget view carried extra
    keys (api_key included) verbatim (budget-check-e).
    """
    if type(row) is not dict:
        return None
    # Shadow field spellings are the same fields; an
    # exact+shadow conflict refuses the row, and fake
    # timestamps never present as a release
    # (budget-check-h).
    fields = shadow_fields_or_none(row, {
        "extra_cost", "extra_calls", "extra_tokens", "reason",
        "granted_at", "expires_at", "id"})
    if fields is None:
        return None

    def _stamp(value: Any):
        text = text_or_empty(value, 64)
        if not text:
            return "", None
        from datetime import datetime, timezone

        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            return "", None
        # Far-future stamps (9999) are corruption, not a
        # release window (redteam-check-j).  ci35: 2999 is the
        # permanent-release sentinel budget-check-h/i write;
        # the 2100 band refused it and dropped the whole row.
        if parsed.year < 2000 or parsed.year > 2999:
            return "", None
        instant = parsed
        if instant.tzinfo is not None:
            instant = instant.astimezone(timezone.utc) \
                .replace(tzinfo=None)
        return text, instant

    expires, expires_at = _stamp(fields.get("expires_at"))
    if not expires:
        return None
    granted, granted_at = _stamp(fields.get("granted_at"))
    if granted_at is not None and granted_at > expires_at:
        granted = ""
    elif granted_at is not None:
        # A future-granted row is not yet effective; it
        # presented and counted active on its expiry window
        # alone (redteam-check-o).  No scheduled-release
        # feature writes one, so refuse the row.
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if granted_at > now + timedelta(seconds=300):
            return None

    def _extra(key: str, cap: float) -> float:
        value = fields.get(key)
        if type(value) is int:
            return float(min(max(value, 0), int(cap)))
        if type(value) is not float or not math.isfinite(value):
            return 0.0
        # Fractional calls/tokens truncated into a smaller
        # grant the writer never made (release_grant is
        # strict); non-integral counts read zero.
        if key != "extra_cost" and not value.is_integer():
            return 0.0
        return min(max(value, 0.0), cap) + 0.0

    def _count(key: str, cap: float) -> int:
        # Non-integral stored counts presented truncated
        # (1.9 calls -> 1) as a grant never written; only
        # integral counts present (budget-check-j, mirroring
        # stored_count_or_none).
        value = fields.get(key)
        if type(value) is float and not value.is_integer():
            return 0
        return int(_extra(key, cap))

    judged = {
        "extra_cost": _extra("extra_cost", MAX_BUDGET_COST),
        "extra_calls": _count("extra_calls", MAX_BUDGET_CALLS),
        "extra_tokens": _count("extra_tokens", MAX_BUDGET_TOKENS),
        "reason": text_or_empty(fields.get("reason"),
                                MAX_RELEASE_REASON_CHARS),
        "granted_at": granted,
        "expires_at": expires,
    }
    row_id = task_id_or_none(fields.get("id")) or ""
    if row_id:
        judged["id"] = row_id
    return judged


MAX_SUMMARY_ROWS = 10_000


def backup_path_or_none(store_path: Any, backup_path: Any) -> Optional[str]:
    """Own-backup path judgement for budget rollback.

    Rollback used to copy any file over the budget store
    (/etc/passwd probe, budget-check-f); only a sibling
    ``<store>.bak-*`` regular file (never a symlink) that
    this store's own backfill could have written counts.
    """
    import os

    if type(store_path) is not str or type(backup_path) is not str:
        return None
    if not store_path.strip() or not backup_path.strip():
        return None
    if len(store_path) > 4096 or len(backup_path) > 4096:
        return None
    if _shadow_unsafe(store_path) or _shadow_unsafe(backup_path):
        return None
    store_abs = os.path.abspath(store_path)
    backup_abs = os.path.abspath(backup_path)
    if os.path.dirname(backup_abs) != os.path.dirname(store_abs):
        return None
    prefix = os.path.basename(store_abs) + ".bak-"
    if not os.path.basename(backup_abs).startswith(prefix):
        return None
    suffix = os.path.basename(backup_abs)[len(prefix):]
    from src.common.principal_names import shadow_fold_text

    # Windows alias suffixes (trailing dot/space, ADS colon,
    # reserved placeholder) are not own-backup names (i).
    from src.common.catalog_value import _leet_reserved_refused
    if not _has_substance(suffix) or _split_secret(suffix) \
            or suffix != suffix.strip() or suffix.endswith(".") \
            or ":" in suffix or _reserved_identity(suffix) \
            or _leet_reserved_refused(suffix) \
            or shadow_fold_text(suffix.strip().rstrip(".")).split(".")[0] in (
                "con", "prn", "aux", "nul",
                *(f"com{n}" for n in range(1, 10)),
                *(f"lpt{n}" for n in range(1, 10))):
        return None
    if os.path.islink(backup_abs) or not os.path.isfile(backup_abs):
        return None
    try:
        stat = os.stat(backup_abs)
        # A hardlink is the same arbitrary-file rollback as
        # the refused symlink, wearing a sibling name; an
        # own backup is a single-link regular file
        # (budget-check-j).
        if stat.st_nlink != 1 \
                or stat.st_size > MAX_BUDGET_STORE_BYTES:
            return None
    except OSError:
        return None
    return backup_abs
