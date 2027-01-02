"""Audit shape judgement sole authority (audit-check-b 2026-12-26).

The authoritative evidence chain is ``src.kernels.audit``; this
module judges shapes crossing the remaining audit surfaces
(legacy ``src.audit``, security trail/policy/crypto loggers and
audit export) so garbage cannot rewrite history, read as
success, widen a query, delete everything, or leak credentials.

Probes before this module: a duplicate legacy event id silently
rewrote the stored event; a corrupt legacy store read empty and
the next emit overwrote the prior file; ``success="false"``
recorded a successful low-severity auth event; trail hash
canonical form excluded actor_type/resource/ip/user_agent so
tampering those fields still verified; ``cleanup(NaN)`` deleted
every event; empty-string query filters matched everything;
export leaked cookie/otp/pin/dsn/x-api-key values.

Generic epoch/text/JSON judgement delegates to
``retention_value`` / ``policy_value``; credential redaction
delegates to ``redaction``.  Identity text is refused when
overlong or control-bearing, never truncated into a collision.
"""
from __future__ import annotations
from .enum_value import canonical_enum_or_none, enum_raw_or_none

import copy
import re
import unicodedata
from enum import Enum
from typing import Any, Optional

from src.common.policy_value import (
    JOINER_CHARS, bounded_value_ok, int_in_range_or_none, strict_int, CONCRETE_PATH_TYPE_NAMES)
from src.common.redaction import contains_secret, redact_text
from src.common.retention_value import epoch_or_none
from src.common.distill_value import bare_email_text as _bare_email
from src.common.redaction import _is_secret_key  # noqa: E402
from src.common.policy_value import true_bool as _true_bool

MAX_ID = 256
MAX_TOKEN = 128
MAX_TEXT = 1024
MAX_MESSAGE = 8192
MAX_EVENTS_CAP = 1_000_000

_FORMAT_KEEP = frozenset(JOINER_CHARS)


def _unsafe(char: str, *, body: bool = False) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    # Noncharacters and invisible fillers (braille blank, Hangul
    # filler, object replacement) split one visual identity into
    # shadow spellings (audit-check-e); filler set delegates to
    # the principal shadow authority.
    if 0xFDD0 <= code <= 0xFDEF or (code & 0xFFFE) == 0xFFFE:
        return True
    from src.common.principal_names import _INVISIBLE_FILLERS
    if char in _INVISIBLE_FILLERS:
        return True
    if body is True and char in "\n\t\r":
        return False
    category = unicodedata.category(char)
    if category in ("Cc", "Co"):
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def _shadow_spelling(text: str) -> bool:
    """Homoglyph/filler spelling of another identity (label shape)."""
    from src.common.principal_names import shadow_fold_text
    demarked = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.category(ch).startswith("M")
        and ch not in _FORMAT_KEEP).casefold()
    return shadow_fold_text(text) != demarked


def _exact_view(value: Any) -> Optional[dict]:
    """Dict view with exact-str keys only; evil key hooks never run."""
    if type(value) is not dict:
        return None
    out = {}
    for key, item in value.items():
        if not isinstance(key, str):
            continue
        name = str.__str__(key)
        if name in out:
            return None
        out[name] = item
    return out


def _strip_redacted_placeholders(text: str) -> str:
    """Drop credential assignments whose value is already a
    redaction placeholder: they are evidence of redaction,
    not a labelled secret, and must not mask the surrounding
    command (authority G5). A placeholder glued to a real
    value is not stripped."""
    # Exact gate: cannot match without a redacted marker; the
    # scan hung >300s on long tokens (ci53033426177 feed/
    # deadletter timeouts).
    lowered = text.lower()
    if "redacted" not in lowered and "***" not in text:
        return text
    return re.sub(
        r"(?i)(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{0,64}?(?:password|passwd|token|secret|api-?key"
        r"|otp|pin|cookie|dsn|credential|session|private-?key"
        r"|access-?key)\s*[=:]\s*"
        r"(?:\*\*\*REDACTED\*\*\*|\*\*\*|<redacted>|\[redacted\])"
        r"(?=$|[\s\"'])", " ", text)


def _split_secret(text: str) -> bool:
    """Split-secret judgement delegates to grant authority.

    Local separator table missed dot splits (``s.k-<token>``
    rode text/details/stats, audit-check-g); grant judges
    every separator spelling.
    """
    from src.common.grant_value import _split_secret as _grant_split
    from src.common.session_value import secret_shaped_text
    judged = _strip_redacted_placeholders(text)
    return secret_shaped_text(judged) or _grant_split(judged)


# Hot audit path re-judges the same plain ids (action /
# principal / outcome / rule) on every event; cache only
# negative results for plain tokens, following the session
# authority precedent -- labelled/secret text is never
# retained (ci48: policy.evaluate ~1.38s in CI).
_PLAIN_TOKEN_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_LABELLED_NEGATIVE_CACHE: set = set()


def _labelled_bad(text: str) -> bool:
    plain = _PLAIN_TOKEN_RE.match(text) is not None
    if plain and text in _LABELLED_NEGATIVE_CACHE:
        return False
    from src.common.redaction import memoised_judgement
    result = memoised_judgement(
        "audit.labelled", text, _labelled_bad_uncached)
    if plain and not result:
        if len(_LABELLED_NEGATIVE_CACHE) >= 8192:
            _LABELLED_NEGATIVE_CACHE.clear()
        _LABELLED_NEGATIVE_CACHE.add(text)
    return result


def _labelled_bad_uncached(text: str) -> bool:
    """Labelled PII/secret text delegates to mascot authority
    (audit-check-k: bank_account-/pin code/magic_link-/
    credit-score/passw0rd rode text/message/details/export
    while mascot/grant/gdpr faces already refused them;
    token count/password manager prose keeps)."""
    text = _strip_redacted_placeholders(text)
    if text.strip() == "global_legacy":
        # Exact sentinel keeps (space id定版); mascot labelled
        # judgement refuses it as a reserved spelling, which
        # broke the audit token keep comment below.
        return False
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    # Space-token second identity (audit-check-l:
    # teacher account:alice / team nu11 rode text/message/
    # details/export/projection while mascot/log faces
    # already refused them; prose keeps).
    if _labelled_bad_text(text) \
            or _space_token_identity_refused(text):
        return True
    return any(_labelled_bad_text(line)
               or _space_token_identity_refused(line)
               for line in text.splitlines() if line.strip())


def _variant_identity(text: str) -> bool:
    """Pipe/box variant separator or wrapped second identity.

    Delegates archive authority (audit-check-l: alice|bob /
    alice\u2022bob rode token/hash-chain beside the bare
    name, 《author》 rode details/export keys, while archive
    members already refused them; spaced prose keeps).
    """
    from src.common.archive_value import _variant_wrapped_overlay
    return _variant_wrapped_overlay(text)


_SHADOW_FOLDS_CACHE: dict = {}


def _shadow_fields(value: Any, known) -> Optional[dict]:
    """Known fields by exact or shadow spelling; conflicts garbage.

    A fullwidth ``data_eq_app``/``session_id`` is that field,
    never an absent/unknown one beside it (audit-check-e).
    Unknown keys are dropped here; callers that refuse unknown
    keys check the raw key set themselves.
    """
    view = _exact_view(value)
    if view is None or type(known) not in (
            tuple, list, set, frozenset, dict):
        return None
    from src.common.principal_names import shadow_fold_text
    from src.common.retention_value import shadow_word
    # shard19: folds are a pure function of ``known``; the
    # budget store re-judges every record on every lookup,
    # so rebuilding both fold tables per record made each
    # lookup O(records x fields) judgement calls serialised
    # behind the write lock (300s closure timeout). Cache
    # the tables for plain known-field tuples, bounded;
    # semantics unchanged (tables are read-only here).
    cache_key = None
    if type(known) in (tuple, list) and len(known) <= 64 \
            and all(type(k) is str and len(k) <= 128
                    for k in known):
        cache_key = tuple(known)
        hit = _SHADOW_FOLDS_CACHE.get(cache_key)
        if hit is not None:
            folds, word_folds = hit
        else:
            folds = {shadow_fold_text(k): k for k in known}
            word_folds = {shadow_word(k): k for k in known}
            if len(_SHADOW_FOLDS_CACHE) >= 512:
                _SHADOW_FOLDS_CACHE.clear()
            _SHADOW_FOLDS_CACHE[cache_key] = (folds, word_folds)
    else:
        folds = {shadow_fold_text(k): k for k in known}
        # Wrapped/leet field spellings are that field too
        # (audit-check-l: 【total_events】 beside total_events
        # was ignored as unknown, a second dataset hiding the
        # real count; shadow delegates to retention).
        word_folds = {shadow_word(k): k for k in known}
    out = {}
    for key, item in view.items():
        if len(key) > 4096:
            return None
        name = key if key in known else (
            folds.get(shadow_fold_text(key))
            or word_folds.get(shadow_word(key)))
        if name is None:
            continue
        if name in out:
            return None
        out[name] = item
    return out


def _plain_copy_or_none(value: Any) -> Any:
    """Bounded exact-JSON copy; alias refill after judgement
    never changes the accepted envelope (envelope-check-c).
    Returns (True, copy) or (False, None)."""
    import math
    budget = [100_000]

    def copy(item: Any, depth: int) -> Any:
        budget[0] -= 1
        if budget[0] < 0 or depth > 64:
            raise ValueError
        kind = type(item)
        if kind is dict:
            out = {}
            for key, sub in dict.items(item):
                if type(key) is not str or len(key) > 4096:
                    raise ValueError
                out[key] = copy(sub, depth + 1)
            return out
        if kind is list:
            return [copy(sub, depth + 1) for sub in item]
        if kind is str:
            if len(item) > 1_000_000:
                raise ValueError
            return item
        if kind is float:
            if not math.isfinite(item):
                raise ValueError
            return item + 0.0
        if kind is int:
            if item.bit_length() > 8192:
                raise ValueError
            return item
        if item is None or kind is bool:
            return item
        raise ValueError

    try:
        return True, copy(value, 0)
    except (ValueError, RecursionError):
        return False, None


def judged_envelope_fields(value: Any, known) -> Optional[dict]:
    """Producer envelope fields, one identity per field.

    envelope-check-c: an encoded ``%65rror`` beside ``ok``
    was dropped as unknown, so success hid the refusal;
    unknown keys rode as a second payload, a missing
    ``ok``/``result`` read as an empty success, and the
    result was a live alias refillable after judgement.
    Shadow spellings still read as their field; encoded
    spellings and unknown keys refuse. Values are bounded
    plain copies.
    """
    view = _exact_view(value)
    if view is None or type(known) not in (
            tuple, list, set, frozenset, dict):
        return None
    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import _decoded_fold_key
    folds = {shadow_fold_text(k): k for k in known}
    out = {}
    for key, item in view.items():
        if len(key) > 4096:
            return None
        name = key if key in known else folds.get(
            shadow_fold_text(key))
        if name is None:
            return None
        if _decoded_fold_key(key) != shadow_fold_text(name):
            return None
        if name in out:
            return None
        ok, copied = _plain_copy_or_none(item)
        if not ok:
            return None
        out[name] = copied
    return out


_exact_int = strict_int  # sole authority (ci-other-cluster-a18)


def token_or_none(value: Any, cap: int = MAX_TOKEN) -> Optional[str]:
    """One bounded single-token identity/type, else None.

    Fullwidth/NFD spellings are the canonical token, never a
    second identity beside it; homoglyph/filler/noncharacter
    spellings and pure punctuation are garbage (audit-check-e).
    """
    if type(cap) is not int:
        return None
    if type(value) is not str or len(value) > 4096:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or len(text) > cap:
        return None
    if any(char.isspace() or _unsafe(char) for char in text):
        return None
    if text != "*" and not any(
            char.isalnum()
            or unicodedata.category(char).startswith("S")
            for char in text):
        return None
    if _shadow_spelling(text) or _labelled_bad(text) \
            or _variant_identity(text) \
            or (not _bare_email(text) and _split_secret(text)):
        return None
    # Synonym/non-ASCII namespace, leet reserved and wrapped/
    # edge spellings are second identities beside the bare
    # name (audit-check-k: account:/person:/human+CJK+alice/
    # nu11/[alice]/alice• rode token/principal while grant/
    # mascot/principal faces already refused them);
    # read:docs/llama3:8b/café/auth.login keep.  Leet/edge
    # judgement delegates to mascot/principal authorities.
    from src.common.mascot_value import _leet_reserved
    from src.common.principal_names import identity_edge_refused
    # Exact reserved words are legit audit tokens
    # (global_legacy space id); only leet spellings refuse.
    # Path tokens (/api/v1) keep; wrapped/edge spellings refuse.
    if (any(ch.isdigit() for ch in text)
            and _leet_reserved(text)) or (
            text != "*" and not text.startswith("/")
            and identity_edge_refused(text)):
        return None
    import re as _re_ns
    if _re_ns.match(
            r"(?i)(?:account|person|identity|contact|operator|"
            r"sender|author|creator|approver|reviewer|manager|"
            r"leader|staff|worker|guest|viewer|assistant|"
            r"subject|login|principal|system|space|owner|bot|"
            r"session|chief)[:/]", text) or _re_ns.match(
            r"(?i)(?:role|principal|subject|login|chief|human|"
            r"agent|bot|space|owner|system|session|guest|"
            r"viewer|assistant|account|person|identity|contact|"
            r"operator|sender|author|creator|approver|reviewer|"
            r"manager|leader|staff|worker)"
            r"[^\x00-\x7f]+[A-Za-z0-9]", text):
        return None
    # Second identities (audit-check-g): percent-encoded, ADS,
    # principal-namespace, Windows device and edge/traversal
    # spellings are not a second actor/action beside the bare
    # one.  Encoded/colon judgement delegates to grant, device
    # stems to path.
    from src.common.grant_value import _colon_shadow, _encoded_shadow
    from src.common.path_value import _windows_alias_stem
    lowered = text.casefold()
    if _encoded_shadow(text) or _colon_shadow(text) \
            or lowered.endswith((":ads", "::$data")) \
            or ":ads:" in lowered or "::$data:" in lowered \
            or lowered.startswith(("agent:", "human:", "role:",
                                   "agent/", "human/", "role/")) \
            or text[0] in ".-@" or text[-1] in ".-@" \
            or ".." in text or "//" in text or "/./" in text \
            or text.startswith("../") or text.endswith("/..") \
            or any(_windows_alias_stem(seg)
                   for seg in text.replace("\\", "/").split("/")):
        return None
    return text


def audit_principal_or_none(value: Any, cap: int = MAX_TOKEN):
    """Audit principal column identity, else None.

    The canonical actor identity is ``human:<id>`` / ``bot:<id>``
    (actor_identity_id in details); judging the column with the
    bare-token rule read every human actor as "unknown" and
    broke principal/actor keyspace convergence (ci39
    sovereignty). The prefixed form keeps only when the bare
    id itself is a judged token with no further namespace.
    """
    if type(cap) is not int:
        return None
    if type(value) is str:
        for prefix in ("human:", "bot:"):
            if value.startswith(prefix):
                bare = token_or_none(value[len(prefix):], cap)
                if bare is not None and ":" not in bare \
                        and len(prefix) + len(bare) <= cap:
                    return prefix + bare
                return None
    return token_or_none(value, cap)


def optional_token_or_none(value: Any, cap: int = MAX_TOKEN):
    """None stays None; a present value must be one token.

    Returns ``(ok, value)`` so garbage is distinguishable from
    an absent optional field.
    """
    if type(cap) is not int:
        return False, None
    if value is None:
        return True, None
    text = token_or_none(value, cap)
    return (text is not None), text


def text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Bounded single-line text (may be empty), else None."""
    if type(cap) is not int:
        return None
    if type(value) is not str or len(value) > cap:
        return None
    if any(_unsafe(char) or char in "\n\r" for char in value):
        return None
    if value.strip() and unicodedata.category(
            value.strip()[0]).startswith("M"):
        return None
    if _labelled_bad(value) or (
            not _bare_email(value.strip())
            and _split_secret(value)):
        return None
    # NFC + Zs variants read as plain spaces: one text identity,
    # never an NBSP shadow beside the spaced spelling.
    text = "".join(
        " " if unicodedata.category(char) == "Zs" else char
        for char in unicodedata.normalize("NFC", value))
    return text.strip()


def optional_text_or_none(value: Any, cap: int = MAX_TEXT):
    if type(cap) is not int:
        return False, None
    if value is None:
        return True, None
    text = text_or_none(value, cap)
    return (text is not None), text


def message_or_none(value: Any) -> Optional[str]:
    """Bounded multiline message verbatim, else None."""
    if value is None:
        return ""
    if type(value) is not str or len(value) > MAX_MESSAGE:
        return None
    if any(_unsafe(char, body=True) for char in value):
        return None
    if value.strip() and unicodedata.category(
            value.strip()[0]).startswith("M"):
        return None
    # A split secret (``sk- <token>``) rode the chain verbatim:
    # redact_text alone cannot see it.  Benign messages stay
    # verbatim; secret-shaped ones redact, and a shape redaction
    # cannot mask reads the placeholder, never the credential.
    if _labelled_bad(value):
        return "[redacted]"
    if _split_secret(value):
        cleaned = redact_text(value)
        return cleaned if not _split_secret(cleaned) else "[redacted]"
    return value


def vocab_or_none(value: Any, vocab) -> Optional[str]:
    """Exact vocabulary word (enum members read as their value)."""
    return canonical_enum_or_none(value, vocab)


def enum_or_none(value: Any, enum_cls):
    """Enum member, or exact value string normalized to member."""
    if isinstance(value, enum_cls):
        return value
    if type(value) is str:
        try:
            return enum_cls(value)
        except ValueError:
            return None
    return None


_NORMALIZE_MAX_DEPTH = 32


def _normalize_json(value: Any, _depth: int = 0, _seen=None) -> Any:
    """Enum-normalizing copy; cycles/over-deep read None (garbage).

    Trail-check residual 2026-12-27: a cyclic details dict recursed
    until RecursionError inside ``details_copy_or_none`` instead of
    reading garbage, so one bad caller could crash the trail write.
    """
    if _depth > _NORMALIZE_MAX_DEPTH:
        return None
    if isinstance(value, Enum):
        inner = enum_raw_or_none(value)
        return inner if type(inner) in (str, int, float, bool) \
            or inner is None else None
    if type(value) in (dict, list, tuple):
        if _seen is None:
            _seen = set()
        marker = id(value)
        if marker in _seen:
            return None
        _seen = _seen | {marker}
        if type(value) is dict:
            out = {}
            for key, item in value.items():
                if type(key) is not str or len(key) > 4096 \
                        or any(_unsafe(c) for c in key) \
                        or ((_labelled_bad(key)
                             or _variant_identity(key))
                            and not _sensitive_key(key, item)):
                    return None
                # Fullwidth key is the canonical key, never a
                # second field beside it; shadow duplicates of
                # one field are garbage, not last-wins.
                name = unicodedata.normalize("NFKC", key)
                # Leet/case shadow duplicate keys are one field
                # twice (audit-check-k: 4uthor beside author
                # rode details as a second author); shadow
                # judgement delegates to retention shadow_word.
                from src.common.retention_value import shadow_word
                fold = shadow_word(name)
                if name in out or _shadow_spelling(name) or (
                        fold and any(shadow_word(k) == fold
                                     for k in out)):
                    return None
                cleaned = _normalize_json(item, _depth + 1, _seen)
                if cleaned is None and item is not None:
                    return None
                out[name] = cleaned
            return out
        out_list = []
        for item in value:
            cleaned = _normalize_json(item, _depth + 1, _seen)
            if cleaned is None and item is not None:
                return None
            out_list.append(cleaned)
        return out_list
    if type(value) is float:
        return value + 0.0  # -0.0 reads canonical 0.0
    if type(value) is str:
        if any(_unsafe(c, body=True) for c in value):
            return None
        if value.strip() and unicodedata.category(
                value.strip()[0]).startswith("M"):
            return None
        # Split secret rides details verbatim otherwise; trail
        # details redact after normalize, so mask here only
        # when the caller is not redacting is impossible to
        # know -- mask to placeholder, evidence shape kept.
        if _labelled_bad(value):
            return "[redacted]"
        if _split_secret(value):
            cleaned = redact_text(value)
            return cleaned if not _split_secret(cleaned) \
                else "[redacted]"
        return value
    if type(value) in (int, bool) or value is None:
        return value
    return None


def details_copy_or_none(value: Any, max_string: int = 4096) -> Optional[dict]:
    """Bounded JSON-like details dict, deep-copied, else None.

    ``None`` reads unset ``{}``.  Enum values normalize to their
    value (detector alerts carry severity enums); sets, bytes,
    non-finite numbers and other non-JSON shapes are garbage,
    never ``default=str`` repr-ified into the hash canonical form.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None

    def _has_split(node, depth=0):
        if depth > 32:
            return True
        if type(node) is str:
            return _split_secret(node) or _labelled_bad(node)
        if type(node) is dict:
            return any(_has_split(k, depth + 1)
                       or _has_split(v, depth + 1)
                       for k, v in node.items())
        if type(node) in (list, tuple):
            return any(_has_split(v, depth + 1) for v in node)
        return False
    if _has_split(value):
        return None
    normalized = _normalize_json(value)
    if normalized is None or not bounded_value_ok(
            normalized, max_string=max_string):
        return None
    return copy.deepcopy(normalized)


def epoch_filter_or_none(value: Any):
    """Optional epoch filter: ``(ok, value)``, 0 honoured."""
    if value is None:
        return True, None
    epoch = epoch_or_none(value)
    return (epoch is not None), (epoch + 0.0 if epoch is not None else None)


def count_cap_or_none(value: Any, cap: int = MAX_EVENTS_CAP) -> Optional[int]:
    """Strict int capacity in [1, cap], else None."""
    return int_in_range_or_none(value, 1, cap)


def limit_or_none(value: Any, cap: int = MAX_EVENTS_CAP) -> Optional[int]:
    """Strict int limit in [0, cap] (0 means none), else None."""
    return int_in_range_or_none(value, 0, cap)


def duration_ms_or_none(value: Any):
    """Optional finite non-negative duration: ``(ok, value)``."""
    if value is None:
        return True, None
    if type(value) not in (int, float):
        return False, None
    if type(value) is int and not 0 <= value <= 86_400_000:
        return False, None
    num = float(value)
    if num != num or num in (float("inf"), float("-inf")) \
            or not 0.0 <= num <= 86_400_000.0:
        return False, None
    return True, num + 0.0


# Credential-field judgement delegates to redaction's token
# vocabulary; export must not truncate non-secret evidence the
# way redact_secrets (log surface, 512-char cap) does, so the
# walk lives here over the shared key judgement + redact_text.
flag_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

_SENSITIVE_SYNONYMS = frozenset(
    {"csrf", "jwt", "signature", "pass_word", "pass-word"})


_DISPLAY_KEYS = frozenset({"name", "username", "employee_id"})


_POLICY_DECISIONS = frozenset(
    {"allow", "deny", "defer", "reject", "unadjudicated"})
_POLICY_RULE_KEYS = frozenset(
    {"policy_rule", "policy_traceability",
     "policy_unapplied_deny_rules",
     "policy_unresolved_operands"})


def _policy_fact_keeps(folded: str, value: Any) -> bool:
    # A policy verdict fact is not an insurance policy number
    # (ci46 GuardrailsExt: redaction's PII vocabulary carries
    # the bare token ``policy``, so policy_decision=deny/allow
    # and policy_enforced=False were masked to "[redacted]"
    # in the audit chain and verify_audit_truthfulness could
    # no longer read its own verdict).  Only the exact typed
    # facts keep: the decision enum, a real bool, and bounded
    # rule-id spellings; any other value under these keys
    # still masks, and policy_id/policy_number stay PII.
    if folded == "policy_decision":
        return type(value) is str and value in _POLICY_DECISIONS
    if folded == "policy_enforced":
        return type(value) is bool
    if folded in _POLICY_RULE_KEYS:
        rows = value if type(value) is list else [value]
        if len(rows) > 64:
            return False
        # ci732626: the real producer (kernels/policy
        # _record_decision) emits traceability rows as
        # "RULE:<rule_id>:<allow|deny|abstain>" and unresolved
        # operands as dotted context paths ("action.name");
        # the ci46 keep-shape only accepted bare lowercase ids,
        # so every real DENY trace was masked in the chain and
        # the decisive rule was unreadable. Accept exactly the
        # producer shapes (plus the bare-id legacy spelling);
        # prose/garbage under these keys still masks.

        def _rule_id(row: Any) -> bool:
            return type(row) is str and 0 < len(row) <= 64 \
                and row[0].islower() \
                and all(c.islower() or c.isdigit() or c in "_.-"
                        for c in row)

        def _trace_row(row: Any) -> bool:
            if _rule_id(row):
                return True
            if type(row) is not str:
                return False
            parts = row.split(":")
            return len(parts) == 3 and parts[0] == "RULE" \
                and _rule_id(parts[1]) \
                and parts[2] in ("allow", "deny", "abstain")

        def _operand(row: Any) -> bool:
            return type(row) is str and 0 < len(row) <= 128 \
                and all(_rule_id(seg) for seg in row.split("."))

        if folded == "policy_traceability":
            return all(_trace_row(row) for row in rows)
        if folded == "policy_unresolved_operands":
            return all(_operand(row) for row in rows)
        return all(_rule_id(row) for row in rows)
    return False


def _sensitive_key(key: str, value: Any = None) -> bool:
    folded = unicodedata.normalize("NFKC", key).casefold()
    if _policy_fact_keeps(folded, value):
        return False
    # A boolean key-handling fact is not the key (batch3 windows
    # run 53263890531: key_reentered/stored_key_resent booleans
    # in key.base_url_changed were masked to "[redacted]", so
    # the audit chain could not prove re-entry vs stored resend).
    # Only the exact typed bool under these exact keys keeps;
    # string values under them still mask.
    if folded in ("key_reentered", "stored_key_resent") \
            and type(value) is bool:
        return False
    # A count is not a credential (audit-check-k: token_count
    # masked by the secret vocabulary while mascot/privacy
    # faces keep it); string values under a count key still
    # mask, only a real int count keeps.
    if folded.endswith("_count") and type(value) is int:
        return False
    # A digest record {len, sha256} is evidence about a
    # sensitive value, not the value (automation session /
    # target_ref digests, ci45): masking it destroyed replay
    # correlation.  Only the exact digest shape keeps.
    if type(value) is dict and set(value) == {"len", "sha256"} \
            and type(value.get("len")) is int \
            and 0 <= value["len"] <= 10 ** 9 \
            and type(value.get("sha256")) is str \
            and len(value["sha256"]) == 64 \
            and all(c in "0123456789abcdef"
                    for c in value["sha256"]):
        return False
    if _is_secret_key(key) or folded in _SENSITIVE_SYNONYMS:
        return True
    # Bank/pin/PII/synonym keys delegate to privacy/redaction
    # authorities (audit-check-k: bank_account/voter_id/
    # credit_score/magic_link/passw0rd rode export/projection
    # in clear while mascot/gdpr faces already dropped them;
    # author/token_count/country_code and known display keys
    # name/username/employee_id keep).
    if folded in _DISPLAY_KEYS:
        return False
    from src.common.privacy_value import _is_plaintext_field
    from src.common.redaction import _is_pii_key
    return _is_plaintext_field(key) or _is_pii_key(key)


_EXPORT_MAX_DEPTH = 32


def export_redact_or_none(obj: Any, _depth: int = 0):
    """Export-safe copy: credential fields masked, quoted
    secrets in string values masked, other evidence verbatim.

    Garbage shapes (non-string keys, non-finite numbers,
    unexportable values, excessive nesting) read None so the
    caller refuses instead of exporting a partial record.
    """
    if _depth > _EXPORT_MAX_DEPTH:
        return None
    if type(obj) is dict:
        if len(obj) > 10000:
            return None
        out = {}
        seen_names = set()
        for key, value in obj.items():
            if type(key) is not str or len(key) > 1024 \
                    or any(_unsafe(c) for c in key) \
                    or contains_secret(key) \
                    or ((_labelled_bad(key)
                         or _variant_identity(key))
                        and not _sensitive_key(key, value)):
                return None
            name = unicodedata.normalize("NFKC", key)
            from src.common.retention_value import shadow_word
            fold = shadow_word(name)
            if name in seen_names or (fold and fold in seen_names):
                return None
            seen_names.add(name)
            if fold:
                seen_names.add(fold)
            if _sensitive_key(key, value):
                out[key] = "[redacted]"
                continue
            cleaned = export_redact_or_none(value, _depth + 1)
            if cleaned is None and value is not None:
                return None
            out[key] = cleaned
        return out
    if type(obj) in (list, tuple):
        if len(obj) > 10000:
            return None
        out = []
        for value in obj:
            cleaned = export_redact_or_none(value, _depth + 1)
            if cleaned is None and value is not None:
                return None
            out.append(cleaned)
        return out
    if type(obj) is float:
        if obj != obj or obj in (float("inf"), float("-inf")):
            return None
        return obj + 0.0
    if type(obj) is str:
        if len(obj) > 1_000_000 or any(
                _unsafe(c, body=True) for c in obj):
            return None
        if _labelled_bad(obj):
            return "[redacted]"
        cleaned = redact_text(obj)
        # Split/separator secrets survive redact_text; mask whole.
        return "[redacted]" if _split_secret(cleaned) else cleaned
    if obj is None or type(obj) is bool:
        return obj
    if type(obj) is int:
        return obj if abs(obj) <= 10 ** 18 else None
    return None


# --- trail-check 2026-12-26: remaining trail surfaces ---------------------
# Gateway projection, capability/state/automation/authority writers,
# permission audit report, audit metrics and approval reconciliation
# previously kept local shape/redaction judgements.  Probes: gateway
# projection leaked otp/pin/dsn/x-api-key/auth_token and list details
# bypassed it entirely; capability/state details could forge the
# reserved action/layer and carried plain credential values into the
# chain; automation sanitize recursed forever on cycles and recorded
# target plaintext; authority command redaction leaked env-assignment,
# URL-userinfo, otp/cookie/dsn/pin forms.


def trail_details_or_none(details: Any, reserved=(),
                          max_string: int = 4096) -> Optional[dict]:
    from src.common.redaction import judgement_scope
    with judgement_scope():
        return _trail_details_or_none_scoped(
            details, reserved=reserved, max_string=max_string)


def _trail_details_or_none_scoped(
        details: Any, reserved=(),
        max_string: int = 4096) -> Optional[dict]:
    """Bounded JSON details copy for a trail write, else None.

    Reserved keys are dropped (the writer's own action/module/layer
    wins, a caller detail can never forge them); credential fields
    are masked and quoted secrets in string values redacted, so a
    plain ``password=...`` value never enters the chain in clear.
    """
    # Redact before the bounded/secret check: details_copy's
    # secret-shaped rejection dropped the WHOLE details dict
    # (plain evidence included) whenever a quoted secret rode
    # in a string, instead of masking that string (trail test).
    if details is None:
        return {}
    if type(details) is not dict \
            or type(reserved) not in (list, tuple, set, frozenset):
        return None
    normalized = _normalize_json(details)
    if normalized is None:
        return None
    redacted = export_redact_or_none(normalized)
    if not isinstance(redacted, dict):
        return None
    # The policy bounded check refuses sensitive keys outright
    # (registration face); audit details legitimately carry
    # credential fields already masked to "[redacted]" above.
    # Check bounds on a copy with masked credential entries
    # removed, keep them masked in the output (ci43: a numeric
    # otp dropped the whole details, plain evidence included).

    def _strip_masked(node, depth=0):
        if depth > 32:
            return node
        if type(node) is dict:
            return {k: _strip_masked(v, depth + 1)
                    for k, v in node.items()
                    if not ((_sensitive_key(k, v)
                             and v == "[redacted]")
                            or (type(v) is dict
                                and set(v) == {"len", "sha256"}
                                and not _sensitive_key(k, v)
                                and _sensitive_key(k)))}
        if type(node) is list:
            return [_strip_masked(v, depth + 1) for v in node]
        if type(node) is str:
            # Bounds copy only: an already-redacted placeholder
            # assignment is not a secret shape (authority G5
            # command evidence); output keeps the placeholder.
            return _strip_redacted_placeholders(node)
        return node

    if not bounded_value_ok(_strip_masked(redacted),
                            max_string=max_string):
        return None
    from src.common.principal_names import shadow_fold_text
    reserved_folds = {shadow_fold_text(k) for k in reserved
                      if type(k) is str}
    for key in list(redacted):
        if shadow_fold_text(key) in reserved_folds:
            redacted.pop(key, None)
    return redacted


def projection_redact(value: Any, *, max_items: int = 20,
                      max_string: int = 256, max_depth: int = 4,
                      _depth: int = 0) -> Any:
    """Bounded HTTP projection of stored audit details.

    Credential fields (shared redaction vocabulary, any separator/
    case form) mask whole; string values go through ``redact_text``
    before truncation; non-finite/huge numbers and unsupported
    shapes read a placeholder, never repr, never crash.
    """
    if type(max_depth) is not int or type(max_items) is not int \
            or type(max_string) is not int or _depth > max_depth:
        return "[truncated]"
    if type(value) is dict:
        result: dict = {}
        total = len(value)
        ordered = list(value.items())
        if _depth == 0 and total > max_items:
            # Identity keys must survive truncation: stored details are
            # key-sorted, so a large payload (e.g. backup export) would
            # otherwise lose ``target`` past the item cap and the audit
            # projection could not say who did what to whom.
            priority = ("action", "actor", "target", "correlation_id")
            head = [kv for name in priority
                    for kv in ordered if kv[0] == name]
            ordered = head + [kv for kv in ordered
                              if kv[0] not in priority]
        items = ordered[:max_items]
        seen_names = set()
        for key, item in items:
            if type(key) is str:
                folded = unicodedata.normalize("NFKC", key)
                from src.common.retention_value import shadow_word
                fold = shadow_word(folded)
                if folded in seen_names or (
                        fold and fold in seen_names):
                    continue
                seen_names.add(folded)
                if fold:
                    seen_names.add(fold)
            if type(key) is str and (
                    _labelled_bad(key) or _variant_identity(key)) \
                    and not _sensitive_key(key, item):
                continue
            name = key if type(key) is str else "[non-string key]"
            if type(key) is str and _sensitive_key(key, item):
                result[name] = "[redacted]"
            else:
                result[name] = projection_redact(
                    item, max_items=max_items, max_string=max_string,
                    max_depth=max_depth, _depth=_depth + 1)
        if total > max_items:
            result["_truncated_keys"] = total - max_items
        return result
    if type(value) in (list, tuple):
        return [projection_redact(
                item, max_items=max_items, max_string=max_string,
                max_depth=max_depth, _depth=_depth + 1)
                for item in value[:max_items]]
    if type(value) is str:
        text = "[redacted]" if _labelled_bad(value) \
            else redact_text(value)
        if _split_secret(text):
            text = "[redacted]"
        if len(text) > max_string:
            return text[:max_string] + "...[truncated]"
        return text
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else "[truncated]"
    if type(value) is float:
        return value + 0.0 if value == value \
            and abs(value) != float("inf") else "[truncated]"
    return "[unsupported]"


# --- audit-chain residual (2026-12-26): durability shapes ---
_SYNC_LEVELS = ("OFF", "NORMAL", "FULL", "EXTRA")


def sync_level_or_none(value: Any) -> Optional[str]:
    """PRAGMA synchronous 等级只认真文本白名单，容器不回吐。

    Wrapped/leet spellings read the true level, never unknown
    (audit-check-k: [FULL]/fu11 read None); shadow judgement
    delegates to retention shadow_word.
    """
    if type(value) is str and value in _SYNC_LEVELS:
        return value
    if type(value) is str and len(value) <= 512:
        from src.common.retention_value import shadow_word
        folded = shadow_word(value.strip()).upper()
        if folded in _SYNC_LEVELS:
            return folded
    return None


def busy_timeout_or_none(value: Any) -> Optional[int]:
    """busy_timeout 只认真 int 0..600000，绝不拼进 PRAGMA 的垃圾。"""
    num = _exact_int(value)
    return num if num is not None and 0 <= num <= 600_000 else None


def _path_secret_shape(value: str) -> bool:
    """Path secret judgement is per component (ci49 precedent in
    path_value): a topic directory name such as the pytest tmp dir
    ``test_age_pruning_never_deletes0`` is a filename, not labelled
    secret text; judging the whole path as secret text refused the
    audit backup snapshot under it.  Credential-shaped components
    still refuse via path_value's component shape."""
    from src.common.path_value import _split_secret_shape
    return any(_split_secret_shape(seg)
               for seg in value.replace("\\", "/").split("/") if seg)


def db_path_or_none(value: Any) -> Optional[str]:
    """DB 路径只认非空文本/PathLike，容器/空串读 None 不回吐。"""
    import os
    if type(value) in (os.PathLike,) or type(value).__name__ in CONCRETE_PATH_TYPE_NAMES:
        value = os.fspath(value)
    if type(value) is not str or not value.strip() or "\x00" in value \
            or any(_unsafe(c) for c in value) \
            or _path_secret_shape(value):
        return None
    return value


# --- audit-check 20261227: reconciliation fact shapes ---
_APPROVAL_STATUSES = ("approved", "rejected", "pending", "expired")
_DECISIONS = ("approved", "rejected")


def judged_seq(value: Any) -> Optional[int]:
    """Chain seq: real non-negative int only, garbage reads None."""
    num = _exact_int(value)
    return num if num is not None and num >= 0 else None


def judged_epoch(value: Any) -> Optional[float]:
    """Finite epoch seconds only; NaN/inf/containers read None."""
    epoch = epoch_or_none(value)
    return epoch + 0.0 if epoch is not None else None


def _vocab_shadow_or_none(value: Any, vocab) -> Optional[str]:
    judged = vocab_or_none(value, vocab)
    if judged is not None:
        return judged
    # Wrapped/leet vocabulary reads the true word, never
    # unknown hiding the verdict (audit-check-k:
    # [approved]/appr0ved read None); shadow judgement
    # delegates to retention shadow_word.
    if type(value) is str and len(value) <= 512:
        from src.common.retention_value import shadow_word
        folded = shadow_word(value.strip())
        if folded in vocab:
            return folded
    return None


def approval_status_or_none(value: Any) -> Optional[str]:
    return _vocab_shadow_or_none(value, _APPROVAL_STATUSES)


def decision_or_none(value: Any) -> Optional[str]:
    return _vocab_shadow_or_none(value, _DECISIONS)


def judged_coverage(value: Any) -> Optional[dict]:
    """Verification coverage facts judged; garbage reads None."""
    value = _shadow_fields(value, (
        "coverage_ratio", "tail_seq", "covered_through",
        "uncovered_events", "checkpoint_count"))
    if value is None:
        return None
    ratio = value.get("coverage_ratio")
    if ratio is not None:
        if type(ratio) not in (int, float) \
                or (type(ratio) is int and not 0 <= ratio <= 1):
            return None
        ratio = float(ratio) + 0.0
        if ratio != ratio or ratio in (float("inf"), float("-inf")) \
                or not 0.0 <= ratio <= 1.0:
            return None
    out = {}
    for key in ("tail_seq", "covered_through", "uncovered_events",
                "checkpoint_count"):
        raw = value.get(key)
        out[key] = None if raw is None else judged_seq(raw)
        if raw is not None and out[key] is None:
            return None
    out["coverage_ratio"] = ratio
    return out


def verdict_ok(value: Any) -> bool:
    """TS reconcile verdict shape: dict totals/counts/chain, list gaps,
    real non-negative int counts; garbage never reads as a report."""
    value = _shadow_fields(
        value, ("totals", "counts", "chain", "gaps"))
    if value is None:
        return False
    inner = {k: _exact_view(value.get(k))
             for k in ("totals", "counts", "chain")}
    counts = _shadow_fields(
        value.get("counts"), ("critical", "warning", "total"))
    if counts is None:
        return False
    inner["counts"] = counts
    if any(v is None for v in inner.values()):
        return False
    if type(value.get("gaps")) is not list or len(value["gaps"]) > 100000:
        return False
    for key in ("critical", "warning", "total"):
        num = strict_int(inner["counts"].get(key))
        if num is None or num < 0:
            return False
    for val in inner["totals"].values():
        num = strict_int(val)
        if num is None or num < 0:
            return False
    return all(type(g) is dict for g in value["gaps"])


def report_dir_or_none(value: Any) -> Optional[str]:
    """Report directory: bounded non-empty text, no NUL/control."""
    if type(value) is not str or not value.strip() \
            or len(value) > 4096 or "\x00" in value:
        return None
    if any(_unsafe(c) for c in value) or _path_secret_shape(value):
        return None
    return value


# --- audit-check-b 20261227: separation-audit residual shapes ---
_SEPARATION_FACTS = (
    "data_eq_app", "app_within_data", "data_within_app",
    "data_protected", "state_present", "state_within_app",
    "state_protected", "backup_present", "backup_within_app",
    "backup_protected")
_SEPARATION_LAYOUTS = ("separated", "portable", "invalid")
_SEPARATION_CODES = ("same", "app_inside_data", "outside",
                     "portable_protected", "inside_protected",
                     "inside_unprotected")
_SEPARATION_NAMES = ("data_dir", "state_dir", "backup_root")


def separation_facts_or_none(value: Any) -> Optional[dict]:
    """Typed separation facts crossing IPC, else None.

    Only the known boolean facts cross; unknown/secret keys are
    dropped, a present fact that is not a real bool is garbage
    (``"false"`` never reads as a fact), absent facts stay absent
    for the TS core to refuse.
    """
    if value is None:
        return {}
    fields = _shadow_fields(value, _SEPARATION_FACTS)
    if fields is None:
        return None
    out = {}
    for key in _SEPARATION_FACTS:
        if key not in fields:
            continue
        if fields[key] is not True and fields[key] is not False:
            return None
        out[key] = fields[key]
    # Consistency (separation-check 20261227): contradictory facts
    # fabricate a verdict the paths never had -- absent state/backup
    # cannot be within/protected, equal dirs are within each other,
    # mutual containment without equality is impossible, and
    # protection only applies inside the program dir.
    for prefix in ("state", "backup"):
        if out.get(f"{prefix}_present") is False and (
                out.get(f"{prefix}_within_app") is True
                or out.get(f"{prefix}_protected") is True):
            return None
        if out.get(f"{prefix}_within_app") is False and \
                out.get(f"{prefix}_protected") is True:
            return None
    if out.get("data_eq_app") is True and (
            out.get("app_within_data") is False
            or out.get("data_within_app") is False):
        return None
    if out.get("app_within_data") is True and \
            out.get("data_within_app") is True and \
            out.get("data_eq_app") is False:
        return None
    if out.get("data_within_app") is False and \
            out.get("data_protected") is True:
        return None
    return out


def separation_verdict_or_none(value: Any,
                               expected_names) -> Optional[dict]:
    """TS separation verdict shape, else None (never fake ok).

    Real bool ok consistent with every check, layout/code/name
    vocabularies, checks exactly the expected names in order;
    empty or ``ok="false"`` verdicts read garbage.
    """
    value = _exact_view(value)
    if value is None:
        return None
    if value.get("ok") is not True and value.get("ok") is not False:
        return None
    layout = _vocab_shadow_or_none(
        value.get("layout"), _SEPARATION_LAYOUTS)
    checks = value.get("checks")
    if layout is None or type(checks) is not list or not checks:
        return None
    # Expected names are an exact bounded canonical subsequence
    # starting at data_dir; duplicates/unknowns/evil containers
    # never widen or reorder the checks (separation-check).
    if type(expected_names) not in (list, tuple) \
            or not 1 <= len(expected_names) <= len(_SEPARATION_NAMES) \
            or any(type(n) is not str for n in expected_names):
        return None
    names = list(expected_names)
    order = [_SEPARATION_NAMES.index(n) if n in _SEPARATION_NAMES
             else -1 for n in names]
    if names[0] != "data_dir" or -1 in order \
            or order != sorted(set(order)):
        return None
    if len(checks) != len(names):
        return None
    # Code/ok/layout consistency mirrors the TS core exactly:
    # a fabricated ok=True beside code=same (or a portable layout
    # beside code=outside) is garbage, never a passing verdict.
    data_codes = {"same": (False, "invalid"),
                  "app_inside_data": (False, "invalid"),
                  "outside": (True, "separated"),
                  "portable_protected": (True, "portable"),
                  "inside_unprotected": (False, "invalid")}
    side_codes = {"outside": True, "inside_protected": True,
                  "inside_unprotected": False}
    out_checks = []
    for raw_check, name in zip(checks, names):
        check = _exact_view(raw_check)
        if check is None or check.get("name") != name:
            return None
        if check.get("ok") is not True and check.get("ok") is not False:
            return None
        code = _vocab_shadow_or_none(
            check.get("code"), _SEPARATION_CODES)
        if code is None:
            return None
        if name == "data_dir":
            want = data_codes.get(code)
            if want is None or check["ok"] is not want[0] \
                    or layout != want[1]:
                return None
        elif side_codes.get(code) is not check["ok"]:
            return None
        out_checks.append({"name": name, "ok": check["ok"],
                           "code": code})
    if value["ok"] is not all(c["ok"] for c in out_checks):
        return None
    return {"ok": value["ok"], "layout": layout,
            "checks": out_checks}


# --- audit-check-c 20261227: legacy audit residual shapes ---


def event_kwargs_or_none(kwargs: Any, allowed) -> Optional[dict]:
    """Known event kwargs only; unknown keys are garbage.

    Previously emit_simple/auth_event silently dropped
    session_id/extra and any unknown kwarg, reporting success
    while losing audit fields.
    """
    if type(kwargs) is not dict or type(allowed) not in (
            tuple, list, set, frozenset, dict) \
            or any(type(k) is not str for k in kwargs):
        return None
    fields = _shadow_fields(kwargs, allowed)
    if fields is None or len(fields) != len(kwargs):
        return None
    return fields


def hash_chain_or_none(value: Any) -> Optional[list]:
    """Bounded hash-chain list of bounded tokens, else None."""
    if type(value) is not list or len(value) > MAX_EVENTS_CAP:
        return None
    out = []
    seen = set()
    from src.common.retention_value import shadow_word
    for item in value:
        judged = token_or_none(item, 128)
        fold = shadow_word(judged) if judged else ""
        if judged is None or judged in seen or (
                fold and fold in seen):
            return None
        seen.add(judged)
        if fold:
            seen.add(fold)
        out.append(judged)
    return out


# --- stats-check 20261227: audit-stats presentation shapes ---
# Dashboard previously passed the raw get_stats dict through (only
# db_path popped): absolute paths, segment/quarantine/anchor/backup
# shapes and secret-shaped writer/reason text rode into HTTP, garbage
# counts crashed int(), negative/bool totals read as real, a bare
# principal string was split into characters for the SQL scope.
MAX_STATS_COUNT = 10 ** 15
MAX_BREAKDOWN_ENTRIES = 1000
MAX_SCOPE_PRINCIPALS = 10000
_EVIDENCE_STATUSES = frozenset(
    {"available", "segmented", "evidence_gap", "unavailable"})


def stats_count(value: Any) -> int:
    """Exact non-negative count, else 0 (never bool/str/container)."""
    num = _exact_int(value)
    if num is None or not 0 <= num <= MAX_STATS_COUNT:
        return 0
    return num


def stats_breakdown(value: Any) -> dict:
    """Judged ``event_type:outcome -> count`` map, garbage dropped.

    Keys are bounded single-line text with no secret shape; counts
    are exact non-negative ints; entries are capped.
    """
    from src.common.redaction import contains_secret

    if type(value) is not dict:
        return {}
    out = {}
    # Scan past cheap garbage rows (bounded): 1000 invalid entries
    # previously shadowed every real row behind them.  Output
    # stays capped at MAX_BREAKDOWN_ENTRIES distinct rows.
    scanned = 0
    for key, count in value.items():
        scanned += 1
        if scanned > 100_000:
            break
        if type(key) is not str or len(key) > 8192:
            continue
        judged_key = text_or_none(
            unicodedata.normalize("NFKC", key), 8192)
        if judged_key is not None:
            # One whitespace identity: multi-space/NBSP spellings
            # are the same row, never a second one beside it.
            judged_key = " ".join(judged_key.split())
        if not judged_key or len(judged_key) > MAX_TOKEN \
                or contains_secret(judged_key) \
                or _split_secret(judged_key) \
                or _shadow_spelling(judged_key) \
                or _variant_identity(judged_key) \
                or not any(char.isalnum()
                           or unicodedata.category(char).startswith("S")
                           for char in judged_key):
            continue
        num = strict_int(count)
        if num is None or not 0 <= num <= MAX_STATS_COUNT:
            continue
        # Shadow spellings are one breakdown row; counts add
        # (audit-check-k: 4lice beside alice was a second row);
        # first spelling wins, shadow delegates to retention.
        from src.common.retention_value import shadow_word
        fold = shadow_word(judged_key)
        row = next((k for k in out
                    if shadow_word(k) == fold), None) \
            if fold else None
        if row is None and len(out) >= MAX_BREAKDOWN_ENTRIES:
            continue
        row = row or judged_key
        out[row] = min(MAX_STATS_COUNT, out.get(row, 0) + num)
    return out


def stats_principals(value: Any):
    """Scope principals: None stays None (all), a bare string is ONE
    principal (never its characters), garbage entries are dropped
    fail-closed, duplicates collapse, the list is capped."""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    from src.common.principal_names import principal_or_none
    out = []
    seen = set()
    # Scan past garbage entries (bounded); output stays capped.
    for item in list(value)[:100_000]:
        if len(out) >= MAX_SCOPE_PRINCIPALS:
            break
        # Principal authority first (principal-check-g: human:
        # spellings stayed split from the owner, role: reserved
        # names rode the scope), token shape second.
        canonical = principal_or_none(item)
        judged = token_or_none(canonical, MAX_ID) \
            if canonical is not None else None
        # Leet shadow spellings are one principal
        # (audit-check-k: 4lice beside alice rode scope as a
        # second principal); shadow delegates to retention.
        from src.common.retention_value import shadow_word
        fold = shadow_word(judged) if judged else ""
        if judged is None or judged in seen or (
                fold and fold in seen):
            continue
        seen.add(judged)
        if fold:
            seen.add(fold)
        out.append(judged)
    return out


def _evidence_status_or_unavailable(value: Any) -> str:
    judged = vocab_or_none(value, _EVIDENCE_STATUSES)
    if judged is not None:
        return judged
    # Shadow spelling of a status word reads the true status,
    # never "unavailable" hiding available evidence.
    if type(value) is str and len(value) <= 4096:
        from src.common.principal_names import shadow_fold_text
        folded = shadow_fold_text(value.strip())
        if folded in _EVIDENCE_STATUSES:
            return folded
    return "unavailable"


def stats_presentation(value: Any) -> dict:
    """Allowlisted audit-stats dict safe for HTTP presentation.

    Only judged scalars survive; paths, segment/quarantine/anchor/
    backup shapes and identity/reason text never ride along.
    """
    # Shadow spellings of known fields are those fields (a
    # fullwidth total_events previously read 0 beside the real
    # count); exact+shadow conflicts and evil keys fail closed.
    raw = _shadow_fields(value, (
        "total_events", "breakdown", "failures", "writer_epoch",
        "writer_fence_total", "evidence_status",
        "lease_identity_mode")) or {}
    breakdown = stats_breakdown(raw.get("breakdown"))
    total = stats_count(raw.get("total_events"))
    noise = min(total, sum(
        count for key, count in breakdown.items()
        if key.split(":", 1)[0] == "state_change"))
    out = {
        "total_events": total,
        "breakdown": breakdown,
        "noise_events": noise,
        "business_events": total - noise,
        "failures": stats_count(raw.get("failures")),
        "writer_epoch": stats_count(raw.get("writer_epoch")),
        "writer_fence_total": stats_count(raw.get("writer_fence_total")),
        "evidence_status": _evidence_status_or_unavailable(
            raw.get("evidence_status")),
    }
    mode = token_or_none(raw.get("lease_identity_mode"), 64)
    if mode is not None:
        out["lease_identity_mode"] = mode
    return out
