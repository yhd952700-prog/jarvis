"""Spend (usage-spend) judgement shapes; sole authority.

spend-check 2026-12-27: the usage-spend dual-engine adapter
stringified a container space (secret fields included) into
the IPC envelope and let a huge space ride, crashed on an
unhashable method, echoed an unknown method, crashed on
bare-string params, let secret params ride, crashed or
echoed container repr on a non-mapping response/error,
echoed transport/sidecar exceptions raw, let a garbage
envelope reach the sidecar, crashed on a non-mapping
outcome, and decoded a tampered verdict raw (container
calls, "false" cost_complete, negative unpriced, container
error, out-of-range group index, evil pricing_status).
Judge inputs char-split a bare string, a container model /
assignee stringified (secret included) into the refill,
and conversion error messages carried the raw value.
Garbage now fails closed; envelope/params/error judgement
delegates to failure_value. Budget/economy/billing/
metering/usage/cost surfaces are not redone.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import labelled_error_parts as _labelled_error_parts
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import WINDOWS_ADS_SUFFIXES, NONFINITE_CLASS_NAMES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import FORMAT_PRIVATE_UNASSIGNED_CATEGORIES
judged_spend_method = _failure_method_or_none
spend_error_parts = _labelled_error_parts

_MAX_COUNT = 10 ** 15
# ASCII digits only: \d also matches fullwidth/Arabic shadow
# digits float()/int() silently accept (spend-check-c).
_MONEY_RE = re.compile(
    r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_TOKEN_RE = re.compile(r"-?(?:0|[1-9][0-9]{0,18})")

SPEND_ERROR_CLASSES = {
    "ValueError": ValueError,
    "TypeError": TypeError,
    "OverflowError": OverflowError,
    "AttributeError": AttributeError,
    "ZeroDivisionError": ZeroDivisionError,
    "IndexError": IndexError,
    "KeyError": KeyError,
}


_NAMESPACE_PREFIXES = (
    "agent:", "human:", "principal:", "role:", "bot:", "user:",
    "system:", "subject:", "login:", "chief:", "account:",
    "person:", "customer:", "member:", "employee:", "owner:",
    "guest:", "viewer:", "assistant:", "session:",
    # Synonym namespace heads (spend-check-e; grant/gdpr/device
    # faces already refused them beside the bare name).
    "identity:", "contact:", "operator:", "sender:", "author:",
    "creator:", "approver:", "reviewer:", "manager:",
    "leader:", "staff:", "worker:")


def _shadow_identity(text: str, *,
                     allow_global: bool = False) -> bool:
    """Wrapped/tail-variant, overlay, variant-separator,
    non-ASCII-namespace, synonym-namespace, leet-reserved
    and labelled PII/secret identity beside the bare name
    (spend-check-d; member/budget/tag faces already refused
    them).  Edge/overlay judgement delegates to
    principal_names, leet-reserved to catalog, namespace
    copies to grant, labelled shape to budget; a bare email
    and phrase text (``[draft] report``) keep, as does the
    ``global_legacy`` Space sentinel where allowed."""
    if allow_global is True and text == "global_legacy":
        return False
    from src.common.budget_value import _labelled_or_secret
    from src.common.catalog_value import _leet_reserved_refused
    from src.common.grant_value import _nonascii_separator_copies
    from src.common.mascot_value import (
        _labelled_bad_text as _mascot_labelled)
    from src.common.path_value import mixed_homoglyph
    from src.common.principal_names import (
        _VARIANT_SEPARATORS, identity_edge_refused,
        overlay_mark_refused, reserved_principal_identity)
    squashed = "".join(text.split()).casefold()
    # Bank/pin labelled text and mixed-script homoglyphs rode
    # spend identity beside the mascot/critique faces that
    # already refused them, and a format/variation glyph stuck
    # to an ASCII identity rode the envelope Space
    # (spend-check-e); a real emoji ZWJ sequence and a
    # pure-script name keep.  Delegates to the mascot/path
    # authorities, no second table.
    format_shadow = any(
        (unicodedata.category(ch) == "Cf"
         or "\ufe00" <= ch <= "\ufe0f")
        and ((i > 0 and text[i - 1].isascii()
              and text[i - 1].isalnum())
             or (i + 1 < len(text) and text[i + 1].isascii()
                 and text[i + 1].isalnum()))
        for i, ch in enumerate(text))
    return overlay_mark_refused(text) \
        or _leet_reserved_refused(text) \
        or _labelled_or_secret(text) \
        or _mascot_labelled(text) \
        or mixed_homoglyph(text) \
        or format_shadow \
        or any(ch in _VARIANT_SEPARATORS and ch not in "/\\"
               for ch in text) \
        or squashed.startswith(_NAMESPACE_PREFIXES) \
        or any(reserved_principal_identity(copy)
               for copy in _nonascii_separator_copies(text)) \
        or (" " not in text and identity_edge_refused(text))


def judged_spend_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    space = failure_space_or_none(value)
    if space is None:
        # A bare-email Space was refused by the secret shape
        # while space/registry faces keep it (spend-check-d);
        # labelled email still refuses via _shadow_identity.
        from src.common.member_value import _bare_email
        if type(value) is str and _bare_email(value.strip()) \
                and not _shadow_identity(value.strip()):
            return value.strip()
        return None
    if _shadow_identity(space, allow_global=True):
        return None
    return space


def judged_spend_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    params = failure_params_or_none(value)
    if params is None:
        return None
    # Synonym/leet secret and PII keys rode params beside the
    # dropped exact secret names, and shadow duplicate keys
    # (4uthor/[author] beside author) presented a second
    # identity (spend-check-d).  Plaintext/PII judgement
    # delegates to privacy/redaction, shadow identity to
    # retention; author/token_count keep, first key wins.
    from src.common.mascot_value import _secret_key
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key
    from src.common.retention_value import shadow_word
    out = {}
    seen = set()
    for key, item in params.items():
        # Bank/pin/ssh keys rode params beside the payload/
        # detail faces that already dropped them
        # (spend-check-e); judgement delegates to the mascot
        # sensitive-key authority.
        if type(key) is not str or _is_plaintext_field(key) \
                or _is_pii_key(key) or _secret_key(key, item):
            continue
        identity = shadow_word(key) or key.casefold()
        if identity in seen:
            continue
        seen.add(identity)
        out[key] = item
    return out


def spend_rows_or_raise(value: Any, name: str) -> Any:
    """Row sequence judgement: a bare string/dict/None/non-iterable
    is a neutral ValueError (never char/keys iteration); list,
    tuple and real iterators keep their legacy semantics."""
    if value is None or type(value) in (str, bytes, dict) \
            or isinstance(value, (str, bytes, dict)):
        raise ValueError(f"{name} must be a sequence of row dicts")
    try:
        iter(value)
    except (TypeError, RuntimeError):
        raise ValueError(
            f"{name} must be a sequence of row dicts") from None
    return value


def judged_spend_key(value: Any) -> str:
    """Model/assignee/status/date key: bounded real text only,
    a container never stringifies into the refill."""
    if type(value) is not str or len(value) > 512:
        return ""
    # Fullwidth/decomposed spellings presented a second key
    # beside the canonical one (spend-check-e); judgement and
    # display share the NFKC spelling, as spend_id already did.
    value = unicodedata.normalize("NFKC", value)
    if _display_shadow(value):
        return ""
    return value


def _display_shadow(text: str) -> bool:
    """Secret / split-secret / shadow-glyph / bidi / leading
    mark display text (spend-check-c: a secret or its
    separator-split spelling rode the key status payload and
    the judge refill).  Delegates to the grant authority."""
    if any(ord(c) < 0x20 or ord(c) == 0x7F
           or unicodedata.category(c) in FORMAT_PRIVATE_UNASSIGNED_CATEGORIES
           for c in text):
        return True
    from src.common.grant_value import _leading_mark, _split_secret
    from src.common.redaction import contains_secret
    return _leading_mark(text) or contains_secret(text) \
        or _split_secret(text) or _shadow_identity(text)


def spend_error_fact_message(exc: BaseException) -> str:
    """Conversion refusal message without the raw value: the
    float()/int() messages embed the literal (secret included)."""
    try:
        text = str(exc)
    except Exception:
        return "conversion failed"
    for prefix in ("could not convert string to float",
                   "invalid literal for int() with base 10",
                   "invalid literal for int()"):
        if text.startswith(prefix):
            return prefix
    return "conversion failed"


def _count(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 0, _MAX_COUNT, None)


def _tokens(value: Any) -> Optional[int]:
    if isinstance(value, str):
        if not _TOKEN_RE.fullmatch(value):
            return None
        value = int(value)
    if type(value) is not int:
        return None
    return value if abs(value) <= _MAX_COUNT else None


def _money(value: Any) -> Optional[float]:
    """TS money string (decimal, or nan/inf/-inf) or real number."""
    if type(value) is str:
        if value in NONFINITE_CLASS_NAMES:
            return float(value)
        if not _MONEY_RE.fullmatch(value):
            return None
        return float(value) + 0.0
    if type(value) not in (int, float):
        return None
    try:
        return float(value) + 0.0
    except OverflowError:
        return None


def spend_bucket_or_none(row: Any) -> Optional[dict]:
    """Decoded spend bucket, only the TS core's real shape:
    counts are real ints, tokens/money are canonical strings,
    cost_complete is a real bool consistent with unpriced."""
    if type(row) is not dict:
        return None
    calls = _count(row.get("calls"))
    tokens_in = _tokens(row.get("tokens_in"))
    tokens_out = _tokens(row.get("tokens_out"))
    known = _money(row.get("cost_known_part"))
    unpriced = _count(row.get("unpriced_rows"))
    complete = row.get("cost_complete")
    if None in (calls, tokens_in, tokens_out, known, unpriced) \
            or type(complete) is not bool or unpriced > calls \
            or complete is not (unpriced == 0) \
            or tokens_in < 0 or tokens_out < 0 \
            or not math.isfinite(known) or known < 0:
        return None
    if complete:
        cost = _money(row.get("cost"))
        if cost is None or not math.isfinite(cost) or cost < 0 \
                or not _same_money(cost, known):
            return None
    else:
        if row.get("cost") is not None:
            return None
        cost = None
    return {
        "calls": calls, "tokens_in": tokens_in,
        "tokens_out": tokens_out, "cost_known_part": known,
        "cost": cost, "cost_complete": complete,
        "unpriced_rows": unpriced,
    }


def _same_money(a: float, b: float) -> bool:
    return a == b or (math.isnan(a) and math.isnan(b))


def spend_index_or_none(value: Any, size: int,
                        seen: set) -> Optional[int]:
    index = _count(value)
    if index is None or type(size) is not int \
            or index >= size or index in seen:
        return None
    seen.add(index)
    return index


def spend_grouped_or_none(rows: Any, names: list) -> Optional[list]:
    """Grouped bucket rows with in-range unique indices."""
    if type(rows) is not list or len(rows) > 10000:
        return None
    seen: set = set()
    out = []
    for row in rows:
        if type(row) is not dict:
            return None
        index = spend_index_or_none(row.get("index"), len(names), seen)
        bucket = spend_bucket_or_none(row)
        if index is None or bucket is None:
            return None
        out.append((index, bucket))
    return out


def spend_model_rows_or_none(rows: Any, names: list) -> Optional[list]:
    grouped = spend_grouped_or_none(rows, names)
    if grouped is None:
        return None
    out = []
    for (index, bucket), row in zip(grouped, rows, strict=True):
        status = row.get("pricing_status")
        if status not in ("priced", "unknown_price") \
                or (status == "priced") is not bucket["cost_complete"]:
            return None
        share_raw = row.get("share_pct")
        share = None if share_raw is None else _money(share_raw)
        if share_raw is not None and (share is None
                                      or not math.isfinite(share)
                                      or not 0 <= share <= 100):
            return None
        out.append((index, bucket, share, status))
    return out


def spend_employee_rows_or_none(rows: Any,
                                names: list) -> Optional[list]:
    if type(rows) is not list or len(rows) > 10000:
        return None
    seen: set = set()
    out = []
    for row in rows:
        if type(row) is not dict:
            return None
        index = spend_index_or_none(row.get("index"), len(names), seen)
        counts = {key: _count(row.get(key)) for key in (
            "open", "running", "completed", "failed", "total_tasks",
            "usage_calls", "usage_unpriced_rows")}
        tokens = _tokens(row.get("usage_tokens"))
        known = _money(row.get("usage_cost_known_part"))
        if index is None or tokens is None or known is None \
                or any(v is None for v in counts.values()) \
                or counts["usage_unpriced_rows"] > counts["usage_calls"] \
                or tokens < 0 or not math.isfinite(known) \
                or known < 0:
            return None
        out.append((index, counts, tokens, known))
    return out


def raise_spend_verdict_error(verdict: Any) -> dict:
    """Judged verdict envelope: a real dict whose error is null
    or a known conversion class with a bounded message; a
    tampered verdict fails closed, nothing echoes."""
    if type(verdict) is not dict:
        raise RuntimeError("usage spend verdict malformed")
    error = verdict.get("error")
    if error is None:
        return verdict
    cls = SPEND_ERROR_CLASSES.get(error) \
        if type(error) is str else None
    if cls is None:
        raise RuntimeError("usage spend verdict malformed")
    from src.common.failure_value import failure_text_or_empty
    message = failure_text_or_empty(verdict.get("message"))
    raise cls(message or f"usage spend failed: {error}")


def spend_count_or_none(value: Any) -> Optional[int]:
    return _count(value)


def spend_tokens_or_none(value: Any) -> Optional[int]:
    return _tokens(value)


def spend_money_or_none(value: Any) -> Optional[float]:
    return _money(value)


# --- spend-check-b: key spend verdict / status shapes ---


def spend_id_or_none(value: Any, max_chars: int = 512):
    """Exact bounded id/model text; None/empty reads "", garbage
    (container/evil subclass/overlong/control) reads None so a
    garbage id never stringifies into an unrestricted lookup."""
    if type(max_chars) is not int:
        return None
    if value is None:
        return ""
    if type(value) is not str or len(value) > max_chars:
        return None
    judged = unicodedata.normalize("NFKC", value.strip())
    if not judged:
        return ""
    # Shadow identity beside the bare config/model name
    # (spend-check-c): namespace/ADS/encoded/PUA/leading-mark/
    # secret/split-secret/Windows/traversal spellings never
    # hold spend or dodge the cap; llama3:8b, openai/gpt-4,
    # café and Chinese model names keep.  Delegates to the
    # grant/path authorities, no second table.
    from src.common.grant_value import (
        _colon_shadow, _encoded_shadow, _leading_mark,
        _split_secret)
    from src.common.path_value import _windows_alias_stem
    from src.common.redaction import contains_secret
    squashed = "".join(judged.split()).casefold()
    segments = judged.replace("\\", "/").split("/")
    if _display_shadow(judged) or _colon_shadow(judged) \
            or _encoded_shadow(judged) or _leading_mark(judged) \
            or contains_secret(judged) or _split_secret(judged) \
            or _shadow_identity(judged) \
            or squashed.startswith(_NAMESPACE_PREFIXES) \
            or _windows_alias_stem(segments[0].split(":")[0]) \
            or any(seg in EMPTY_DOT_SEGMENTS for seg in segments) \
            or judged.startswith((".", "-")) \
            or squashed.endswith(WINDOWS_ADS_SUFFIXES) \
            or judged.endswith("."):
        return None
    return judged


def spend_cost_fact(value: Any):
    """(ok, cost): ledger cost fact for the key-limit core.
    None is unknown price (never 0); exact finite non-negative
    numbers only -- bool/container/negative/NaN is not ok."""
    if value is None:
        return True, None
    if type(value) not in (int, float):
        return False, None
    try:
        cost = float(value)
    except OverflowError:
        return False, None
    if not math.isfinite(cost) or cost < 0:
        return False, None
    return True, cost + 0.0


def key_limit_verdict_or_none(verdict: Any, facts: dict,
                              phase: int, cost: Any = None):
    """Key-limit verdict, only the TS core's real shapes,
    reconciled with the staged facts: a tampered verdict
    (below-cap/NaN limit block, transition="false", revoked
    on an active key, phase-one allow despite a cap, extra
    secret keys) reads None and the caller fails closed --
    it never crashes outside the fail-closed path and never
    persists limit_exceeded."""
    if type(verdict) is not dict:
        return None
    status = facts.get("status")
    allowed = facts.get("allowed_models") or []
    model = facts.get("model") or ""
    cap = facts.get("spend_cap")
    revoked = status == "revoked"
    out_of_scope = bool(allowed) and bool(model) \
        and model not in allowed
    keys = set(verdict)
    vstatus = verdict.get("status")
    if type(vstatus) is not str:
        return None
    if vstatus == "allow" and keys == {"status"}:
        if revoked or out_of_scope:
            return None
        if cap is not None and (phase == 1
                                or (cost is not None
                                    and cost >= cap)):
            return None
        return verdict
    if vstatus == "need_spend" and keys == {"status"}:
        if phase != 1 or revoked or out_of_scope or cap is None:
            return None
        return verdict
    if vstatus != "block":
        return None
    code = verdict.get("code")
    if type(code) is not str:
        return None
    if code == "KEY_REVOKED" and keys == {"status", "code"}:
        return verdict if revoked else None
    if code == "KEY_MODEL_OUT_OF_SCOPE" \
            and keys == {"status", "code"}:
        return verdict if (not revoked and out_of_scope) else None
    if code != "KEY_SPEND_LIMIT_EXCEEDED" or keys != {
            "status", "code", "cost", "spend_cap",
            "period_days", "transition"}:
        return None
    if revoked or out_of_scope or phase != 2 or cap is None \
            or cost is None or cost < cap:
        return None
    ok, vcost = spend_cost_fact(verdict.get("cost"))
    ok_cap, vcap = spend_cost_fact(verdict.get("spend_cap"))
    if not ok or not ok_cap or vcost != cost or vcap != cap:
        return None
    if verdict.get("period_days") != facts.get("period_days") \
            or type(verdict.get("period_days")) is not int:
        return None
    if verdict.get("transition") is not (
            status != "limit_exceeded"):
        return None
    return {**verdict, "cost": vcost, "spend_cap": vcap}


def spend_view_or_empty(value: Any) -> dict:
    """Key spend summary view: garbage cost/pricing/counts
    read honest unknown/0, container secret never rides."""
    view = {"cost": None, "pricing_status": "unknown",
            "calls": 0, "total_tokens": 0}
    if type(value) is not dict:
        return view
    ok, cost = spend_cost_fact(value.get("cost"))
    if ok and cost is not None:
        view["cost"] = cost
        view["pricing_status"] = "priced"
    for key in ("calls", "total_tokens"):
        count = _count(value.get(key))
        if count is not None:
            view[key] = count
    return view


def spend_text_or_none(value: Any, max_chars: int = 512):
    """Bounded exact display text or None (status payload)."""
    if type(max_chars) is not int:
        return None
    if type(value) is not str or len(value) > max_chars:
        return None
    value = unicodedata.normalize("NFKC", value)
    if _display_shadow(value):
        return None
    return value
