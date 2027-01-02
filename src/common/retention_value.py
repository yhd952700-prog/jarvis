"""Retention shape judgement sole authority (retention-check 20261226).

Retention surfaces are destructive-adjacent: a garbage shape must
never widen what gets deleted, lift a legal hold, or reclassify an
immutable original.  Probes before this module: ``max_delete=-1``
reached SQLite as ``LIMIT -1`` (unlimited), an infinite cutoff
deleted future rows, a briefs verdict index of ``-1`` deleted the
last (future) file, a list-scoped legal hold never matched any
record, and a derivative registration overwrote an original.

Generic text/number/bounded-JSON judgement delegates to
``policy_value``; retention verdict judgement itself stays with
the TS cores (``retention.policy`` / ``retention.planning`` /
``data-retention``).  This module only judges shapes crossing
Python surfaces.
"""
from __future__ import annotations

import copy
import datetime
import re
import unicodedata
from typing import Any, Optional

from src.common.policy_value import (
    JOINER_CHARS,
    bounded_value_ok,
    finite_number,
    int_in_range_or_none,
    single_line_text,
    strict_int,
)
from src.common.policy_value import bytes_or_none
from src.common.distill_value import pii_shaped as _pii
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.policy_value import BLACK_LENTICULAR_BRACKET_PAIR
from src.common.policy_value import CORNER_BRACKET_PAIR
from src.common.policy_value import CURLY_BRACKET_PAIR
from src.common.policy_value import GUILLEMET_PAIR
from src.common.policy_value import PARENTHESIS_PAIR
from src.common.policy_value import SQUARE_BRACKET_PAIR
from src.common.policy_value import WHITE_CORNER_BRACKET_PAIR
judged_retention_method = _failure_method_or_none

MAX_RECORD_ID = 256
MAX_TEXT = 512
MAX_HOLDS = 10_000
MAX_RECORDS = 100_000
MAX_DELETE_CAP = 1_000_000
#: 9999-12-31 epoch; an infinite/far-future cutoff is garbage, not
#: a licence to delete everything including future rows.
MAX_EPOCH = 253_402_300_799.0
MAX_TTL_DAYS = 36_500.0

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ ]\d{2}:\d{2}:\d{2}$")

# --- retention-check-e: shadow/second identities + split secret ---
# Probes: a fullwidth ``global`` legal-hold scope stored as a record
# scope and protected nothing else (fail-open), namespace/ADS/
# encoded/Windows record ids posed as second identities beside the
# bare one, split-secret/shadow text rode reason/warnings/anchor
# kind (PUA was stripped to a clean-looking identity), encoded/
# Windows/ADS archive segments and secret hashes rode the witness,
# sensitive-synonym extra keys rode metadata, and evil str/list/
# dict hooks crashed judgement with secret text.  Shadow/split-
# secret judgement delegates to the grant authority, sensitive keys
# to auth, Windows stems to path; no second copy here.


def _shadow_or_split(text: str) -> bool:
    from src.common.grant_value import (
        _leading_mark, _shadow_glyph, _split_secret)
    if _leading_mark(text) or _shadow_glyph(text) \
            or _split_secret(text):
        return True
    if text and (text[0] in JOINER_CHARS
                 or text[-1] in JOINER_CHARS):
        return True
    return any(
        unicodedata.category(ch) in ("Me", "Cf")
        and ch not in JOINER_CHARS
        or ch == "\u034f"
        for ch in text)


# ci48: negative-only memo (see grant_value._split_secret):
# exact short benign text re-judged thousands of times on hot
# paths; secret-shaped text is never retained.
_JOINED_SECRET_NEGATIVE_CACHE: set = set()


def _joined_secret(text: str) -> bool:
    if type(text) is str and len(text) <= 256:
        if text in _JOINED_SECRET_NEGATIVE_CACHE:
            return False
        result = _joined_secret_scan(text)
        if not result:
            if len(_JOINED_SECRET_NEGATIVE_CACHE) >= 8192:
                _JOINED_SECRET_NEGATIVE_CACHE.clear()
            _JOINED_SECRET_NEGATIVE_CACHE.add(text)
        return result
    return _joined_secret_scan(text)


def _joined_secret_scan(text: str) -> bool:
    """Synonym/leet/QP secret in retention text (legalhold-c).

    ``magic_link <v>`` / ``invite_code <v>`` / ``reset_code <v>``
    rode hold reason into snapshots and lifecycle extra while
    compliance/payload faces already refused them; judgement
    delegates the compliance joined-secret authority.
    ``password manager`` / ``token count is 3`` prose keeps.
    """
    from src.common.compliance_value import _contains_secret_joined
    return _contains_secret_joined(text)


_WRAPPED_PAIRS = (BLACK_LENTICULAR_BRACKET_PAIR, SQUARE_BRACKET_PAIR, PARENTHESIS_PAIR,
                  CURLY_BRACKET_PAIR, ("<", ">"), CORNER_BRACKET_PAIR,
                  WHITE_CORNER_BRACKET_PAIR, GUILLEMET_PAIR)


def _variant_or_wrapped_identity(text: str) -> bool:
    """Variant/wrapped single-token identity (legalhold-e).

    ``alice•bob`` / ``【alice】`` / ``[alice]`` rode placed_by,
    origin_hash, extra keys, anchor kind and the retention
    Space beside the bare identity, while executor/member
    label faces already refused them.  Whole-text only:
    bracketed prose (``【litigation】 hold``) keeps.
    """
    if not text or any(ch.isspace() for ch in text):
        return False
    if any(sep in text for sep in ("•", "·", "⁄", "‧", "・")):
        return True
    return len(text) > 2 and any(
        text.startswith(open_) and text.endswith(close)
        for open_, close in _WRAPPED_PAIRS)


def _space_or_labelled(text: str) -> bool:
    """Space-token second identity / labelled text (h).

    ``teacher account:alice`` / ``team nu11`` /
    ``lead human\u5bc6alice`` rode reason/warnings/extra/
    anchor kind and posed as record/hold-scope identities
    beside the bare one, while report/member/executor faces
    already refused them; judgement delegates to the mascot
    authority.  Prose (``token count 5`` / ``bank account
    explained`` / ``password manager notes``) keeps.
    """
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    return _space_token_identity_refused(text) \
        or _labelled_bad_text(text) \
        or _variant_or_wrapped_identity(text)


_LEET_WORD = str.maketrans({
    "0": "o", "1": "l", "3": "e", "4": "a", "5": "s",
    "7": "t", "@": "a", "$": "s"})


_SHADOW_WORD_CACHE: dict = {}
_PLAIN_WORD_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def shadow_word(value: Any) -> str:
    """Reserved-word judgement spelling (legalhold-check-c).

    Encoded/wrapped/variant/leet spellings of a reserved word
    (``h=65ld`` / ``[held]`` / ``held。`` / ``h31d`` /
    ``g1obal`` / ``glob=61l``) read as unknown/record scope and
    the hold silently narrowed or vanished.  Decoding/squashing
    delegates to the catalog authority; leet only respells.
    Judgement only -- stored text is never rewritten by this.
    """
    if type(value) is not str or len(value) > 512:
        return ""
    # shard19: pure judgement re-run on the same plain field
    # names for every record of every budget-store scan
    # (20-concurrent x 10-round closure timed out at 300s).
    # Cache plain tokens only, bounded; encoded/wrapped/
    # secret-shaped spellings are never retained.
    plain = _PLAIN_WORD_RE.match(value) is not None
    if plain:
        hit = _SHADOW_WORD_CACHE.get(value)
        if hit is not None:
            return hit
    from src.common.catalog_value import decoded_squashed_key
    result = decoded_squashed_key(value, _LEET_WORD)
    if plain:
        if len(_SHADOW_WORD_CACHE) >= 8192:
            _SHADOW_WORD_CACHE.clear()
        _SHADOW_WORD_CACHE[value] = result
    return result


_RESERVED_SPLIT_RE = re.compile(r"[:\s•·⁄/\\|.]+")


def reserved_word_is(value: Any, word: str) -> bool:
    """Reserved vocabulary under namespace/space spelling (e).

    ``account:held`` / ``team held`` / ``held•x`` state read
    ACTIVE and ``account:global`` / ``team global`` scope
    narrowed/refused, while the bare/encoded spellings
    already read their true word (legalhold-c).  Any segment
    of the spelling reading as the reserved word counts --
    for HELD/global that fails closed; judgement only.
    """
    if shadow_word(value) == word:
        return True
    if type(value) is not str or len(value) > 512:
        return False
    return any(
        shadow_word(segment) == word
        for segment in _RESERVED_SPLIT_RE.split(value) if segment)


def record_id_or_none(value: Any) -> Optional[str]:
    """One bounded record/hold identity, canonical, else None.

    Identity judgement delegates to the grant authority
    (namespace/ADS/encoded/Windows/shadow/split-secret second
    spellings refused, fullwidth folds to the one identity);
    edge punctuation / double dots are label shadows beside the
    bare record (retention-check-e).
    """
    from src.common.grant_value import grant_id_or_none
    text = grant_id_or_none(value)
    if text is None or len(text) > MAX_RECORD_ID \
            or _space_or_labelled(text):
        return None
    if not text[0].isalnum() or not text[-1].isalnum() \
            or ".." in text:
        return None
    return text


def text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Bounded single-line text (reason/placed_by/note), else None.

    Split-secret/shadow text is refused, never stripped into a
    clean-looking line (retention-check-e); cafe/Chinese keep.
    """
    if type(value) is not str or type(cap) is not int \
            or len(value) > cap or _shadow_or_split(value) \
            or _joined_secret(value) or _pii(value) \
            or _space_or_labelled(value):
        return None
    text = single_line_text(value, cap)
    if text:
        return text
    # Empty description is a shape; secret/control-only text is not.
    return "" if not value.strip() else None


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in [0, MAX_EPOCH], else None."""
    num = finite_number(value)
    if num is None or not 0.0 <= num <= MAX_EPOCH:
        return None
    return num


def ttl_days_or_none(value: Any) -> Optional[float]:
    """Legal-hold TTL: finite, positive, bounded; else None.

    A negative/NaN TTL previously produced a hold that was already
    inactive the moment it was placed -- protection that silently
    never existed.
    """
    num = finite_number(value)
    if num is None or not 0.0 < num <= MAX_TTL_DAYS:
        return None
    return num


def max_delete_or_none(value: Any) -> Optional[int]:
    """Per-round delete cap: strict int in [1, MAX_DELETE_CAP].

    ``-1``/``0``/``True``/``"x"`` are garbage: SQLite reads
    ``LIMIT -1`` as unlimited.
    """
    return int_in_range_or_none(value, 1, MAX_DELETE_CAP)


def cutoff_epoch_or_none(value: Any) -> Optional[float]:
    """Deletion cutoff epoch; infinite/NaN cutoffs are garbage."""
    return epoch_or_none(value)


def cutoff_text_or_none(value: Any) -> Optional[str]:
    """``YYYY-MM-DD`` or ``YYYY-MM-DD HH:MM:SS`` real date, else None."""
    if not isinstance(value, str):
        return None
    # Fullwidth digits (retention-check-f): ``\d``/strptime
    # accepted ``２０２６-01-01`` and returned it verbatim, so
    # string comparison read a 2027 row as before the cutoff.
    # Fold to the canonical ASCII spelling judgement returns.
    text = unicodedata.normalize("NFKC", value.strip())
    fmt = None
    if _DATE_RE.match(text):
        fmt = "%Y-%m-%d"
    elif _DATETIME_RE.match(text):
        fmt = "%Y-%m-%d %H:%M:%S"
    if fmt is None:
        return None
    try:
        datetime.datetime.strptime(text, fmt)
    except ValueError:
        return None
    return text


def index_list_or_none(value: Any, length: int) -> Optional[list]:
    """Verdict indexes: list of strict ints inside [0, length).

    A negative index previously deleted the last file; an
    out-of-range index crashed mid-deletion after earlier files
    were already gone.  Duplicates collapse, order is kept.
    """
    if type(value) not in (list, tuple) or len(value) > length:
        return None
    out = []
    seen = set()
    for item in value:
        num = strict_int(item)
        if num is None or not 0 <= num < length:
            return None
        if num not in seen:
            seen.add(num)
            out.append(num)
    return out


def hold_ids_or_none(value: Any) -> Optional[list]:
    """Legal-hold id list; a bare string is one hold, never chars."""
    if value is None:
        return []
    if type(value) is str:
        one = record_id_or_none(value)
        return [one] if one else None
    if type(value) not in (list, tuple) or len(value) > MAX_HOLDS:
        return None
    out = []
    for item in value:
        one = record_id_or_none(item)
        if one is None:
            return None
        if one not in out:
            out.append(one)
    return out


def _extra_clean(value: Any) -> bool:
    """No sensitive-synonym/shadow-duplicate keys, no split secret.

    ``csrf``/nested ``jwt`` keys and separator-split secret values
    rode lifecycle metadata past the bounded-JSON scan, and a
    fullwidth ``Author`` beside ``author`` was a second key
    (retention-check-e).  Sensitive judgement delegates to auth.
    """
    from src.common.auth_value import _sensitive_key
    if type(value) is str:
        return not _shadow_or_split(value) \
            and not _joined_secret(value) and not _pii(value) \
            and not _space_or_labelled(value)
    if type(value) in (list, tuple, set, frozenset):
        return all(_extra_clean(item) for item in value)
    if type(value) is dict:
        # Shadow-duplicate keys (retention-check-f):
        # ``author。`` / QP ``=61uthor`` beside ``author`` was a
        # second key identity; key identity delegates the
        # catalog decoded-squashed authority.
        seen = set()
        for key, item in value.items():
            # token_count is a clean fact (report parity), not
            # a secret, despite the token stem (h).
            if type(key) is not str or (
                    _sensitive_key(key)
                    and key != "token_count") \
                    or _shadow_or_split(key) \
                    or _space_or_labelled(key):
                return False
            # Leet shadow duplicate (h): ``4uthor`` beside
            # ``author`` was a second key; shadow_word folds
            # decoded/leet spellings to the one identity.
            folded = shadow_word(key)
            if folded in seen:
                return False
            seen.add(folded)
            if not _extra_clean(item):
                return False
    return True


def extra_copy_or_none(value: Any) -> Optional[dict]:
    """Bounded JSON-like metadata dict, deep-copied, else None."""
    if value is None:
        return {}
    if type(value) is not dict or not bounded_value_ok(value) \
            or not _extra_clean(value):
        return None
    return copy.deepcopy(value)


def count_or_none(value: Any, cap: int = 10 ** 15) -> Optional[int]:
    return int_in_range_or_none(value, 0, cap)


def ratio_or_none(value: Any) -> Optional[float]:
    num = finite_number(value)
    if num is None or not 0.0 <= num <= 1.0:
        return None
    return num


def warnings_or_none(value: Any) -> Optional[list]:
    """Warning list; a bare string is one warning, never chars."""
    if value is None:
        return []
    if type(value) is str:
        one = text_or_none(value)
        return [one] if one is not None else None
    if type(value) not in (list, tuple) or len(value) > 1000:
        return None
    out = []
    for item in value:
        one = text_or_none(item)
        if one is None:
            return None
        out.append(one)
    return out


payload_bytes_or_none = bytes_or_none


MAX_RETENTION_DAYS = 36_500


def retention_days_or_none(value: Any) -> Optional[int]:
    """Retention horizon: strict int days in [0, MAX_RETENTION_DAYS].

    A negative horizon previously made every record -- including
    future ones -- due for deletion; bool/float/str/huge values
    crashed or silently shortened the horizon.
    """
    return int_in_range_or_none(value, 0, MAX_RETENTION_DAYS)


def hold_scope_or_none(value: Any) -> Optional[str]:
    """Legal-hold scope: ``global`` (any case) or one record id.

    ``scope="GLOBAL"`` previously protected only a record literally
    named GLOBAL -- a global hold that silently protected nothing
    else.  Case variants of the reserved word normalize to it; a
    record actually named e.g. ``Global`` cannot be singled out,
    which fails closed (held) rather than open.
    """
    # Leet/wrapped/QP global (legalhold-check-c): ``g1obal``
    # stored as a record scope and protected nothing else --
    # a global hold that silently narrowed.  A record actually
    # named e.g. ``g1obal`` cannot be singled out; that fails
    # closed (held), same as the ``Global`` precedent above.
    if reserved_word_is(value, "global"):
        return "global"
    one = record_id_or_none(value)
    if one is None:
        return None
    return "global" if one.casefold() == "global" else one


def nonempty_text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Bounded single-line text that must say something."""
    text = text_or_none(value, cap)
    return text if text else None


MAX_SEQ = 10 ** 15
MAX_HASH = 512
_ANCHOR_KEYS = frozenset({
    "kind", "pruned_through_seq", "pruned_through_hash",
    "pruned_through_link_hash", "tail_seq", "tail_hash", "ts"})


def seq_or_none(value: Any) -> Optional[int]:
    """Chain seq: strict int in [0, MAX_SEQ], else None."""
    return int_in_range_or_none(value, 0, MAX_SEQ)


def hash_text_or_none(value: Any) -> Optional[str]:
    """One bounded hash token, canonical, else None.

    A secret/split-secret hash rode the anchor witness file and a
    fullwidth spelling was a second hash identity
    (retention-check-e); fullwidth folds to the one token.
    """
    if type(value) is not str or not value or len(value) > MAX_HASH:
        return None
    # Exact digest shape (ci40266): a sha256/md5/sha1 hex digest is
    # the legitimate hash form itself, yet the joined-secret scan
    # refused ~1% of random digests (leet-folded label shapes),
    # which read a healthy audit chain's tail hash as a corrupt
    # external anchor. Hex digests carry no label/secret spelling
    # to judge; non-hex tokens keep the full scan below.
    if len(value) in (32, 40, 64, 128) and all(
            ch in "0123456789abcdef" for ch in value):
        return value
    text = unicodedata.normalize("NFKC", value)
    # Secret/variant/homoglyph hash (retention-check-f): a
    # secret-shaped token rode the anchor witness and variant/
    # QP/homoglyph spellings were second hash identities.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.path_value import mixed_homoglyph
    if text != text.strip() or _shadow_or_split(text) \
            or _joined_secret(text) \
            or _encoded_variant_refused(text) \
            or mixed_homoglyph(text) or any(
            ch.isspace() or not ch.isprintable() for ch in text):
        return None
    return text


def anchor_record_or_none(value: Any, *, require_ts: bool = False
                          ) -> Optional[dict]:
    """Retention-anchor witness record, cleaned, else None.

    Only the witnessed fields may ride into the anchor file: an
    extra secret field, a bool/negative seq, an empty/giant hash or
    a NaN ts previously poisoned the witness corrupt-forever (or
    read back as valid).  Unknown keys are garbage, not history.
    """
    if type(value) is not dict \
            or any(type(k) is not str for k in value) \
            or set(value) - _ANCHOR_KEYS:
        return None
    floor = seq_or_none(value.get("pruned_through_seq"))
    tail = seq_or_none(value.get("tail_seq"))
    if floor is None or tail is None or floor > tail:
        return None
    out: dict = {"pruned_through_seq": floor, "tail_seq": tail}
    if "kind" in value:
        kind = nonempty_text_or_none(value.get("kind"), 64)
        if kind is None or kind != value.get("kind"):
            return None
        out["kind"] = kind
    for key in ("pruned_through_hash", "pruned_through_link_hash",
                "tail_hash"):
        raw = value.get(key)
        judged = hash_text_or_none(raw) if raw is not None else None
        if raw is not None and judged is None:
            return None
        out[key] = judged
    if "ts" in value or require_ts:
        ts = epoch_or_none(value.get("ts"))
        if ts is None:
            return None
        out["ts"] = ts
    return out


def archive_segment_or_none(value: Any) -> Optional[str]:
    """One dated-archive file segment: no traversal, no repr names.

    ``../escape`` previously wrote/read outside the archive root
    and a container date became a repr filename.
    """
    if type(value) is not str:
        return None
    text = unicodedata.normalize("NFKC", value)
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.grant_value import _encoded_shadow
    from src.common.path_value import _windows_alias_stem, mixed_homoglyph
    # Variant/QP/homoglyph segment (retention-check-f):
    # ``2026•01`` / trailing ``2026。`` / QP ``2026=2d01`` /
    # homoglyph ``аrchive`` were second archive identities
    # beside the canonical segment.  Only plain -._ separators
    # keep; cafe/Chinese letters keep.
    stem = text.rsplit(".", 1)[0] if "." in text else text
    if (not text or len(text) > 128 or text != text.strip()
            or _space_or_labelled(text)
            or _space_or_labelled(stem)
            or text.startswith(".") or text.endswith(".")
            or "/" in text or "\\" in text or ":" in text
            or "\x00" in text or _shadow_or_split(text)
            or _encoded_shadow(text) or _windows_alias_stem(text)
            or _encoded_variant_refused(text)
            or mixed_homoglyph(text)
            or any(unicodedata.category(ch).startswith("P")
                   and ch not in "-._" for ch in text)
            or any(not ch.isprintable() for ch in text)):
        return None
    return text


def judged_retention_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None.

    Retention-check-c: the hand-rolled retention planning / backup
    retention contracts stringified a container space (secret fields
    included) into the IPC envelope and accepted astronomic space.
    Delegates to failure_value, no second copy.
    """
    # Exact global_legacy sentinel keeps (envelope bucket
    # 定版, failure_value precedent): the labelled check
    # refuses it as a reserved spelling, which broke every
    # backup-retention call travelling under the bucket
    # (startup migration backup failed, ci48).
    if type(value) is str and value == "global_legacy":
        return "global_legacy"
    if type(value) is str and _space_or_labelled(value):
        return None
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_retention_params(value: Any) -> Optional[dict]:
    """Real mapping params, sensitive/shadow keys dropped.

    Bank/pin keys, leet shadow duplicates and space-token
    values rode retention IPC params while report params
    already dropped them (h); judgement delegates to the
    report params authority, author/token_count keep.
    """
    from src.common.report_value import judged_report_params
    return judged_report_params(value)


def retention_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    # ci54: the TS core prefixes spec errors with the env-var name
    # (``JARVIS_RETENTION_POLICY: unknown mode ...``); the labelled
    # judgement reads that as a labelled value and swallows the
    # whole diagnostic. Strip the exact known prefix before
    # judging -- the config adapter re-adds it for the operator.
    if type(error) is dict:
        message = error.get("message")
        prefix = "JARVIS_RETENTION_POLICY: "
        if type(message) is str and message.startswith(prefix):
            error = {**error, "message": message[len(prefix):]}
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


# --- retention-check-d: data-retention adapter verdict backfill ---
# Probes: a disabled settings dict still deleted, a tampered plan
# verdict (future cutoff / inflated cap / extra secret key) deleted
# current rows, a briefs verdict pointing at future files/runs
# deleted them, settings secret keys rode into the core params,
# enabled="false" read truthy in the core, and settings verdict
# values crossed back as "1_0"/"+10"/unicode digits via int().

_SETTINGS_KEYS = frozenset({
    "enabled", "conversation_days", "knowledge_days",
    "workflow_days", "brief_days", "max_delete"})
_DAY_KEYS = ("conversation_days", "knowledge_days",
             "workflow_days", "brief_days")
_PLAN_KEYS = frozenset({
    "enabled", "max_delete", "conversation_epoch_cutoff",
    "workflow_epoch_cutoff", "knowledge_text_cutoff",
    "brief_date_cutoff"})
_CANONICAL_INT_RE = re.compile(r"^(0|[1-9]\d{0,9})$")
_BRIEF_DATE_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def judged_retention_settings_input(value: Any) -> Optional[dict]:
    """Direct settings dict: exact known keys/shapes, else None.

    Only the judged copy crosses to the core, so a secret-named or
    unknown key never rides in params and ``enabled="false"`` can
    never read truthy.  Missing keys stay missing (core defaults).
    """
    if type(value) is not dict or set(value) - _SETTINGS_KEYS:
        return None
    out: dict = {}
    if "enabled" in value:
        if type(value["enabled"]) is not bool:
            return None
        out["enabled"] = value["enabled"]
    for key in _DAY_KEYS:
        if key in value:
            num = strict_int(value[key])
            if num is None or not 1 <= num <= MAX_RETENTION_DAYS:
                return None
            out[key] = num
    if "max_delete" in value:
        num = max_delete_or_none(value["max_delete"])
        if num is None:
            return None
        out["max_delete"] = num
    return out


def judged_retention_settings_verdict(value: Any) -> Optional[dict]:
    """Settings verdict: exact keys, canonical decimal strings.

    Day/cap values cross back as decimal strings by contract;
    ``int()`` also accepted ``1_0``/``+10``/surrounding space/
    unicode digits, and extra secret keys rode along unchecked.
    """
    if type(value) is not dict or set(value) != _SETTINGS_KEYS:
        return None
    if type(value["enabled"]) is not bool:
        return None
    out: dict = {"enabled": value["enabled"]}
    for key in _DAY_KEYS:
        raw = value[key]
        if type(raw) is not str or not _CANONICAL_INT_RE.match(raw):
            return None
        num = int(raw)
        if not 1 <= num <= MAX_RETENTION_DAYS:
            return None
        out[key] = num
    raw = value["max_delete"]
    if type(raw) is not str or not _CANONICAL_INT_RE.match(raw):
        return None
    cap = max_delete_or_none(int(raw))
    if cap is None:
        return None
    out["max_delete"] = cap
    return out


def judged_retention_plan_verdict(
        value: Any, settings: dict, now_epoch: float,
        wall: tuple) -> Optional[dict]:
    """Plan verdict reconciled exactly with staged facts.

    A tampered verdict previously widened the cutoff to the future
    (deleting current rows), inflated the cap, flipped enabled, or
    rode extra secret keys; bounds-only judgement accepted all of
    it.  Only the exact plan for the judged settings + moment is
    accepted; anything else deletes nothing.
    """
    if type(value) is not dict or set(value) != _PLAN_KEYS:
        return None
    enabled = settings.get("enabled", True)
    days = {key: settings.get(key, 365) for key in _DAY_KEYS}
    cap = settings.get("max_delete", 10_000)
    year, month, day, hour, minute, second = wall
    try:
        base = datetime.date(year, month, day)
        knowledge = base - datetime.timedelta(
            days=days["knowledge_days"])
        brief = base - datetime.timedelta(days=days["brief_days"])
    except (ValueError, OverflowError):
        return None
    expected = {
        "enabled": enabled,
        "max_delete": cap,
        "conversation_epoch_cutoff":
            now_epoch - days["conversation_days"] * 86400,
        "workflow_epoch_cutoff":
            now_epoch - days["workflow_days"] * 86400,
        "knowledge_text_cutoff":
            f"{knowledge.year:04d}-{knowledge.month:02d}-"
            f"{knowledge.day:02d} {hour:02d}:{minute:02d}:{second:02d}",
        "brief_date_cutoff":
            f"{brief.year:04d}-{brief.month:02d}-{brief.day:02d}",
    }
    for key, want in expected.items():
        got = value[key]
        if type(got) is not type(want) or got != want:
            # Epoch cutoffs may cross IPC as int when whole.
            if key.endswith("_epoch_cutoff") \
                    and type(got) in (int, float) \
                    and not isinstance(got, bool) \
                    and float(got) == float(want):
                continue
            return None
    return dict(expected)


def _brief_iso_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    match = _BRIEF_DATE_RE.match(value)
    if not match:
        return None
    try:
        return datetime.date(
            int(match.group(1)), int(match.group(2)),
            int(match.group(3))).isoformat()
    except ValueError:
        return None


def judged_briefs_verdict(
        value: Any, file_stems: list, run_dates: list,
        cutoff_date: str) -> Optional[tuple]:
    """Briefs verdict reconciled exactly with expiry facts.

    Index bounds alone let a tampered verdict delete future briefs
    and future run rows; only the exact expired index lists (file
    ISO form vs cutoff, run raw string vs cutoff, matching the TS
    core's comparison shape) are accepted.
    """
    if type(value) is not dict or set(value) != {
            "expired_file_indexes", "expired_run_indexes"}:
        return None
    want_files = [i for i, stem in enumerate(file_stems)
                  if (iso := _brief_iso_or_none(stem)) is not None
                  and iso < cutoff_date]
    want_runs = [i for i, raw in enumerate(run_dates)
                 if _brief_iso_or_none(raw) is not None
                 and raw < cutoff_date]
    if type(value["expired_file_indexes"]) is not list \
            or type(value["expired_run_indexes"]) is not list \
            or value["expired_file_indexes"] != want_files \
            or value["expired_run_indexes"] != want_runs:
        return None
    return want_files, want_runs
