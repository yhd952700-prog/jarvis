"""Residual context shape judgement sole authority (context-check 2026-12-27).

Judges the remaining context faces only: request-origin context
(``request_context``; origin-check covered HTTP Origin, not this) and
personal-profile context (``personal_context``). Before this, a
container IP crashed ``mask_ip`` while ``999.999.999.999``/``a.b.c.d``
masked as if real, an unknown channel plus a container device id
(secret included) rode into audit details, a garbage origin object
crashed ``origin_details``, container principal/key crashed profile
writes with ProgrammingError, secret-dict and 100k-char values rode
``summarize`` into the system prompt, garbage limits crashed or
sliced backwards, an empty suggest query matched everything, and one
bad-JSON stock row crashed the whole profile. Nested-value cleaning
delegates to ``log_value.judged_jsonable``.

Profile-check-b 2026-12-27: string values kept newlines/bidi
verbatim into ``summarize`` (the system-prompt text, so a fact
value could forge a fake system line), lone surrogates crashed
sqlite encoding, and judged text accepted bidi/surrogates.
Single-line judgement delegates to ``profile_value`` (sole
authority); profile values are prompt-safe single lines.

Context-check-c 2026-12-27: evil subclass hooks crashed the
channel/IP/limit/epoch faces, secret-shaped device/principal/
key/value text rode audit and the system prompt, giant ints
crashed epoch conversion, stock JSON duplicate keys/NaN
revived, superscript digits crashed verdict parsing, and
huge padded text was strip-scanned unbounded. Exact copies,
raw-length-first, secret-shape refusal (delegated to
``session_value``) and strict stock JSON close the residue.

Context-check-d 2026-12-27: ``human:``/NFD principal
spellings split one owner into shadow profiles, ``role:``
stored, CGJ/VS shadow ids passed, normalised-duplicate
keys second-won, cookie/session/otp/bearer nested keys
rode, and far-future timestamps rendered as real.

Context-check-e 2026-12-27: fullwidth spellings split
key/principal/space identities, homoglyph/filler/
noncharacter/pure-punctuation and shadow reserved
spellings stored, shadow channel vocabulary read the
wrong channel, fullwidth-duplicate profile keys
second-won, passphrase/pin/jwt/seed/mnemonic keys rode,
evil keys ran eq hooks, -0.0/1e308 rode rendering, and
giant/evil original timestamps crashed the TTL check.

Personal-check 2026-12-27: reserved spellings stored as
key/who/display identities, joiner-suffix and Mongolian-VS
shadow principals, separator-split secret keys, garbage
source provenance, and stock shadow key/kind/status rows
invisible or unresolvable in the personal profile.

Context-check-f 2026-12-28: entity/encoded/injection and
edge/traversal/ADS identity spellings stored beside the
bare principal/key/device, encoded channel/source shadow
vocabulary read the wrong word, a garbage prefix hid real
profile entries past the raw slice, backup/access/master
key and code synonyms rode, and percent/entity-encoded
secrets rode the system prompt.

Context-check-g 2026-12-28: variant/overlay/namespace
identity spellings stored beside the bare principal/key/
device, a bare email identity was refused as a secret,
wrapped/leet channel/source vocabulary read the wrong
word, synonym/leet sensitive keys rode profile values
while token_count dropped, a garbage list prefix hid
real entries, and case-duplicate profile keys coexisted.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import finite_number_or_none

import ipaddress
import json
import math
import re
import time
import unicodedata
from typing import Any, Optional

from .log_value import judged_jsonable
from .profile_value import judge_single_line, single_line_for_prompt
from .session_value import secret_shaped_text

MAX_PRINCIPAL_CHARS = 256
MAX_KEY_CHARS = 256
MAX_ITEM_CHARS = 512
MAX_VALUE_CHARS = 2000
MAX_DEVICE_CHARS = 64
_CHANNELS = frozenset({"local", "lan"})


_FILLERS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5"
    "\u180b\u180c\u180d\u180f")


def _joiner_shadow(text: str) -> bool:
    # A joiner only shapes between two letters/symbols
    # (Persian ZWNJ, emoji ZWJ); an edge or punct-adjacent
    # joiner is an invisible shadow suffix/prefix splitting
    # one identity in two (personal-check).
    for index, ch in enumerate(text):
        if ch not in JOINER_CHARS:
            continue
        neighbours = text[index - 1:index] + text[index + 1:index + 2]
        if len(neighbours) != 2 or not all(
                unicodedata.category(c)[0] in "LS"
                for c in neighbours):
            return True
    return False


def _invisible_identity(text: str) -> bool:
    # CGJ / variation selectors (Mn) split one visual identity
    # into shadow spellings (context-check-d); filler and
    # noncharacter suffixes did the same (e).
    return any(
        ch in _FILLERS or ch == "\u034f"
        or "\ufe00" <= ch <= "\ufe0f"
        or "\U000e0100" <= ch <= "\U000e01ef"
        or 0xFDD0 <= ord(ch) <= 0xFDEF
        or (ord(ch) & 0xFFFE) == 0xFFFE
        or unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
        and ch not in JOINER_CHARS
        for ch in text)


def _squashed_shadow(text: str) -> str:
    from .principal_names import shadow_fold_text
    return "".join(shadow_fold_text(text).split())


def _reserved_identity(text: str) -> bool:
    # Shadow/namespace spellings are the reserved identity
    # (e/g): subject:/login:/human\u2022 beside the bare name
    # is a second principal; judgement delegates to the
    # principal authority, no local prefix copy.
    from .principal_names import reserved_principal_identity
    return reserved_principal_identity(text)


def _mixed_homoglyph(text: str) -> bool:
    # Latin mixed with Cyrillic/Greek lookalikes is a shadow
    # of the Latin identity; pure non-Latin names stay (e).
    has_latin = any(ch.isascii() and ch.isalpha() for ch in text)
    has_lookalike = any(
        0x0370 <= ord(ch) <= 0x03FF or 0x0400 <= ord(ch) <= 0x04FF
        for ch in text)
    return has_latin and has_lookalike


def _has_substance(text: str) -> bool:
    return any(unicodedata.category(ch)[0] in "LNS"
               and ch not in _FILLERS for ch in text)


def _canonical_identity(text: str) -> str:
    # NFKC + Zs folding + space collapse: fullwidth/NBSP
    # spellings are one identity, not shadow rows (e).
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in folded)
    return " ".join(folded.split())


def _identity_shape_refused(text: str) -> bool:
    # Entity/encoded/injection and edge/traversal/ADS
    # spellings pose beside the bare identity (f); shape
    # and edge judgement delegate to the principal
    # authority, named entities to the grant authority.
    from .catalog_value import _encoded_variant_refused
    from .grant_value import _named_entity_shadow
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        overlay_mark_refused)
    return identity_shape_refused(text) \
        or identity_edge_refused(text) \
        or _named_entity_shadow(text) \
        or overlay_mark_refused(text) \
        or _encoded_variant_refused(text) \
        or any(ch in text for ch in ";|<>?#,")


def _decoded_text(text: str) -> str:
    # Bounded entity/percent/escape decoding for judgement
    # only: an encoded spelling is the same word/secret.
    if not any(ch in text for ch in "&%\\"):
        return text
    import html
    from urllib.parse import unquote
    decoded = text
    for _ in range(3):
        nxt = unquote(html.unescape(decoded))
        nxt = re.sub(
            r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))",
            lambda m: chr(int(m.group(1) or m.group(2), 16)), nxt)
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


def _secret_shaped(text: str) -> bool:
    # A bare email is an identity, not a credential (g;
    # principal-check-o keep); labelled email still refuses
    # through the secret authority below.
    if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    if secret_shaped_text(text):
        return True
    # Percent/entity-encoded secret is the same secret (f).
    decoded = _decoded_text(text)
    if decoded != text and secret_shaped_text(decoded):
        return True
    # Separator-split spellings compact back to the plain
    # secret (e); judgement delegates to the session
    # authority on both spellings, no second pattern copy.
    compact = re.sub(r"[.|_]+", "", text)
    if compact != text and secret_shaped_text(compact):
        return True
    # Separator inside the prefix itself (``s-k-<token>``)
    # compacts to no known prefix; it is the same secret
    # (personal-check).
    return bool(re.search(
        r"(?i)(?:\bs[.|_-]k[.|_-]|\bg[.|_-]h[.|_-][po][.|_-])"
        r"[A-Za-z0-9]{16,}", text))


def judged_text_or_none(value: Any, limit: int) -> Optional[str]:
    """Bounded single-line true text; garbage/empty reads None.

    Delegates to ``profile_value.judge_single_line`` so control,
    bidi-format and lone-surrogate text is refused everywhere
    (surrogates crashed sqlite encoding; bidi reorders labels).
    """
    if type(limit) is not int or not 1 <= limit <= 100_000:
        return None
    if not isinstance(value, str):
        return None
    # Raw length first: huge padding was strip-scanned
    # unbounded before the cap applied (c).
    text = str.__str__(value)
    if type(text) is not str or len(text) > limit + 1024:
        return None
    judged = judge_single_line(text, limit)
    if not judged or _secret_shaped(judged) \
            or _mixed_homoglyph(judged):
        return None
    # NFKC fold: NFD/NFC/fullwidth spellings of one key/name
    # are one identity, not two shadow rows (d/e).
    canonical = _canonical_identity(judged)
    if not canonical or len(canonical) > limit \
            or not _has_substance(canonical) \
            or _joiner_shadow(canonical):
        return None
    return canonical


def require_text(value: Any, limit: int, what: str) -> str:
    judged = judged_text_or_none(value, limit)
    if judged is None:
        raise ValueError(f"invalid {what}")
    return judged


def judged_identity_or_none(value: Any, limit: int) -> Optional[str]:
    """Identity-face text: reserved spellings are not a key,
    who, display name or pending id beside the real identity
    (personal-check); descriptive text keeps judged_text."""
    judged = judged_text_or_none(value, limit)
    if judged is None or _reserved_identity(judged) \
            or _identity_shape_refused(judged):
        return None
    return judged


def require_identity(value: Any, limit: int, what: str) -> str:
    judged = judged_identity_or_none(value, limit)
    if judged is None:
        raise ValueError(f"invalid {what}")
    return judged


_SOURCES = frozenset({"explicit", "inferred", "assistant", "confirmed"})


def judged_source(value: Any, default: str = "explicit") -> str:
    """Profile provenance vocabulary; garbage/shadow source
    read as real provenance (personal-check). Shadow
    spellings of a true source read that source."""
    fallback = default if type(default) is str \
        and default in _SOURCES else "explicit"
    judged = judged_text_or_none(value, 64)
    if judged is None:
        return fallback
    # Encoded/wrapped/leet shadow vocabulary reads the
    # true source (f/g); judgement delegates to retention.
    from .retention_value import shadow_word
    folded = shadow_word(judged)
    return folded if folded in _SOURCES else fallback


def judged_principal_id(value: Any) -> str:
    """Canonical principal for context stores; garbage reads "".

    Delegates folding to ``principal_names`` (sole authority):
    ``human:alice``/``alice`` and NFD/NFC are one principal,
    reserved ``role:``/``principal:``/``__unassigned__`` and
    secret/invisible spellings never store (context-check-d:
    personal context split one owner into shadow profiles and
    stored ``role:admin``). Cap stays the context 256.
    """
    if not isinstance(value, str):
        return ""
    text = str.__str__(value)
    if type(text) is not str or len(text) > 4096:
        return ""
    # Variant/overlay namespace spellings refuse before
    # normalisation folds human\u2022alice to alice (g);
    # the colon human: spelling keeps its canonical fold.
    from .catalog_value import _encoded_variant_refused
    from .principal_names import (
        normalize_principal, overlay_mark_refused)
    if overlay_mark_refused(text) \
            or _encoded_variant_refused(
                _canonical_identity(text)):
        return ""
    canonical = _canonical_identity(normalize_principal(text))
    if not canonical or len(canonical) > MAX_PRINCIPAL_CHARS:
        return ""
    if _invisible_identity(canonical) \
            or _reserved_identity(canonical) \
            or _mixed_homoglyph(canonical) \
            or _joiner_shadow(canonical) \
            or _identity_shape_refused(canonical) \
            or not _has_substance(canonical):
        return ""
    if _secret_shaped(canonical):
        return ""
    return canonical


def require_principal_id(value: Any) -> str:
    judged = judged_principal_id(value)
    if not judged:
        raise ValueError("invalid principal")
    return judged


def judged_channel(value: Any) -> str:
    # Exact copy first: evil hash/eq hooks crashed the set
    # membership test (c). Shadow spellings read the true
    # channel, never silently the other one (e).
    if not isinstance(value, str):
        return "local"
    text = str.__str__(value)
    if type(text) is not str or len(text) > 64:
        return "local"
    # Encoded/wrapped/leet shadow vocabulary reads the
    # true channel, never silently the other one (f/g);
    # judgement delegates to retention shadow_word.
    from .retention_value import shadow_word
    folded = shadow_word(text)
    return folded if folded in _CHANNELS else "local"


def judged_device_id(value: Any) -> str:
    return judged_identity_or_none(value, MAX_DEVICE_CHARS) or ""


def masked_ipv4(value: Any) -> str:
    """Audit mask for a true IPv4 only; anything else reads empty."""
    if not isinstance(value, str):
        return ""
    text = str.__str__(value)
    if type(text) is not str or len(text) > 64:
        return ""
    try:
        addr = ipaddress.IPv4Address(text.strip())
    except ValueError:
        return ""
    parts = str(addr).split(".")
    return ".".join(parts[:3] + ["*"])


def judged_limit(value: Any, default: int, cap: int = 100) -> int:
    """True-int limit clamped [0, cap]; garbage reads the default.

    Exact int values only (subclass comparison hooks never
    run); garbage default/cap read bounded defaults (c)."""
    fallback = int.__int__(default) if isinstance(default, int) \
        and not isinstance(default, bool) else 0
    fallback = max(0, min(fallback, 1_000_000))
    if not isinstance(cap, int) or isinstance(cap, bool):
        return fallback
    cap = max(0, min(int.__int__(cap), 1_000_000))
    fallback = min(fallback, cap)
    if not isinstance(value, int) or isinstance(value, bool):
        return fallback
    return max(0, min(int.__int__(value), cap))


_PROFILE_SENSITIVE_SEGMENTS = frozenset({
    "cookie", "session", "otp", "bearer", "passwd", "password",
    "passphrase", "passcode", "pin", "jwt", "seed", "mnemonic",
    "private", "secret", "token", "apikey"})


def _profile_sensitive_key(key: str) -> bool:
    # Synonym/leet plaintext fields (magic_link/invite_code/
    # passw0rd) are that field (g); judgement delegates to
    # the privacy authority. token_count is a count, kept.
    from .privacy_value import _is_plaintext_field
    if _is_plaintext_field(key):
        return True
    if _canonical_identity(key).casefold() in (
            "token_count", "tokencount"):
        return False
    # Shadow-fold first: fullwidth/homoglyph/separated
    # spellings of a sensitive key are that key (e).
    folded = _canonical_identity(key)
    segments = [seg.lower() for seg in re.split(
        r"[^A-Za-z0-9]+|(?<=[a-z0-9])(?=[A-Z])", folded) if seg]
    if any(seg in _PROFILE_SENSITIVE_SEGMENTS for seg in segments):
        return True
    squashed = "".join(segments)
    if squashed in _PROFILE_SENSITIVE_SEGMENTS:
        return True
    # Key/code synonyms rode beside the judged names (f);
    # ordinary code fields (country_code) keep.
    if squashed in ("backupcode", "accesskey", "masterkey",
                    "recoverykey", "authcode",
                    "verificationcode", "onetimecode"):
        return True
    return bool(re.fullmatch(
        r"(?:apikey|password|passwd|secret|token)[0-9]+",
        squashed))


def _profile_pre_clean(value: Any, depth: int = 0) -> Any:
    """Exact-container pre-clean: normalised-duplicate keys
    first-wins and cookie/session/otp/bearer variants drop
    before ``judged_jsonable`` (which kept ``cookie`` and let
    ``"a "``/``"a"`` second-wins; context-check-d). Evil/other
    shapes pass through for the log authority to judge."""
    if depth > 8:
        return value
    if type(value) is dict:
        out = {}
        seen_folded = set()
        # Scan past a garbage/sensitive/duplicate prefix to
        # the output cap; the raw slice hid real entries (f).
        for key, item in list(dict.items(value))[:10000]:
            if len(out) >= 1000:
                break
            # Exact-str keys only: an evil subclass key ran
            # its eq hook in the duplicate check (e).
            if type(key) is not str:
                continue
            canonical = _canonical_identity(str.__str__(key))
            # Case-duplicate keys are one identity (g):
            # Author/author coexisted as two rows.
            if not canonical or canonical in out \
                    or canonical.casefold() in seen_folded \
                    or _invisible_identity(canonical) \
                    or _mixed_homoglyph(canonical):
                continue
            if _profile_sensitive_key(canonical):
                continue
            # Non-token keys the log authority drops must
            # not eat the output cap either (f).
            from .journal_value import log_field_key_or_none
            if log_field_key_or_none(canonical) is None:
                continue
            seen_folded.add(canonical.casefold())
            out[canonical] = _profile_pre_clean(item, depth + 1)
        return out
    if type(value) in (list, tuple):
        # Scan past a garbage prefix to the output cap (g):
        # 1000 pure-punctuation strings hid the real entry.
        # Judged-empty strings do not eat the cap; other
        # shapes (None/numbers/containers) keep position.
        out = []
        for item in value[:10000]:
            if len(out) >= 1000:
                break
            cleaned = _profile_pre_clean(item, depth + 1)
            if type(item) is str and (
                    not isinstance(cleaned, str)
                    or not _has_substance(
                        _canonical_identity(cleaned))
                    or _secret_shaped(cleaned)):
                continue
            out.append(cleaned)
        return out
    if isinstance(value, float) and not isinstance(value, bool):
        # -0.0 is not a second zero; unbounded floats rode
        # rendering as real facts (e).
        number = float.__float__(value)
        if not math.isfinite(number) or abs(number) > 1e15:
            return None
        return number + 0.0
    return value


def judged_profile_value(value: Any) -> Any:
    """Bounded JSON-safe profile value: secret keys drop, strings and
    containers bounded, NaN/Inf/cycles/non-JSON read None.

    Strings are prompt-safe single lines (profile values are
    injected into the system prompt by ``summarize``): newline /
    control / bidi / surrogate chars cannot forge prompt lines
    or crash sqlite encoding, stock rows included.
    """
    if isinstance(value, str):
        # Exact copy + pre-slice: evil iteration hooks and
        # megabyte values were cleaned whole before the cap;
        # secret-shaped values never ride storage/prompt (c).
        text = str.__str__(value)
        if type(text) is not str:
            return ""
        text = text[:MAX_VALUE_CHARS * 4]
        if _secret_shaped(text):
            return ""
        return single_line_for_prompt(text, MAX_VALUE_CHARS)
    pre = _profile_pre_clean(value)
    judged = judged_jsonable(
        pre,
        redact=lambda s: "" if _secret_shaped(s)
        else single_line_for_prompt(s, MAX_VALUE_CHARS))
    return _blank_judged_none(pre, judged)


def _blank_judged_none(original: Any, judged: Any,
                       depth: int = 0) -> Any:
    """Profile strings judged secret read '' with key kept.

    judged_jsonable turns secret text into None before the
    redact callback (ci-cluster shard25), leaving {'note': None}
    shells; original None/numbers keep their shape.
    """
    if depth > 64:
        return judged
    if type(original) is str and judged is None:
        return ""
    if type(original) is dict and type(judged) is dict:
        return {key: _blank_judged_none(original.get(key), sub,
                                        depth + 1)
                for key, sub in judged.items()}
    if type(original) is list and type(judged) is list \
            and len(original) == len(judged):
        return [_blank_judged_none(item, sub, depth + 1)
                for item, sub in zip(original, judged)]
    return judged


def render_profile_value(value: Any) -> str:
    """System-prompt rendering: judged scalar text or compact judged
    JSON, never a container repr (stock secret rows included)."""
    judged = judged_profile_value(value)
    if judged is None:
        return ""
    if isinstance(judged, str):
        return judged
    if isinstance(judged, bool):
        return "true" if judged else "false"
    if isinstance(judged, int):
        number = int.__int__(judged)
        return str(number) if abs(number) <= 10 ** 18 else ""
    if isinstance(judged, float):
        number = float.__float__(judged)
        return repr(number) if math.isfinite(number) else ""
    try:
        return json.dumps(judged, ensure_ascii=False)[:MAX_VALUE_CHARS]
    except (TypeError, ValueError, RecursionError):
        return ""


def judged_epoch(value: Any) -> float:
    if type(value) not in (int, float):
        return 0.0
    # Exact numeric value first: giant ints crashed float()
    # and evil float hooks threw their secret (c).
    # Past + 300s skew only: a far-future updated_at rode
    # rendering as a real timestamp (context-check-d).
    ceiling = min(4102444800.0, time.time() + 300)
    if isinstance(value, int):
        number = int.__int__(value)
        return float(number) if 0 <= number <= ceiling else 0.0
    number = float.__float__(value)
    # +0.0: -0.0 is not a second epoch spelling (e).
    return number + 0.0 if math.isfinite(number) \
        and 0 <= number <= ceiling else 0.0


MAX_STOCK_JSON_CHARS = 1_000_000


def loads_or_none(raw: Any) -> Any:
    """Stock JSON cell; bad/non-text reads the sentinel None pair.

    Strict parse (duplicate keys/NaN refused, delegated to
    ``atomic_value``) and bounded: a tampered duplicate-key
    cell revived the later value, NaN rode rendering (c)."""
    if not isinstance(raw, str):
        return None, False
    text = str.__str__(raw)
    if type(text) is not str or len(text) > MAX_STOCK_JSON_CHARS:
        return None, False
    from .atomic_value import strict_json_loads
    ok, parsed = strict_json_loads(text)
    return (parsed, True) if ok else (None, False)


# --- context-check-b 2026-12-27: compression/budget residual ---
# classify/estimate ran evil str-subclass hooks (secret out);
# engine-result evil property crashed compress (promised never
# raise); audit ids rode 100k; original store followed symlinks
# outside, duplicate keys revived expired entries, unbounded
# put/get; budget verdict backfill unjudged (bogus env source
# returned (None, "env"), index -1 wrapped to another message,
# garbage window echoed in ValueError).

MAX_ID_CHARS = 256
MAX_ORIGINAL_CHARS = 1_000_000
MAX_ORIGINAL_FILE_BYTES = 4 * 1024 * 1024


def exact_text(value: Any, limit: Optional[int] = None) -> Optional[str]:
    """Exact copy of true text; subclass hooks never run."""
    if not isinstance(value, str):
        return None
    text = str.__str__(value)
    if type(text) is not str:
        return None
    if limit is not None and (type(limit) is not int or limit < 0
                              or len(text) > limit):
        return None
    return text


def bounded_id(value: Any, limit: int = MAX_ID_CHARS) -> str:
    if type(limit) is not int or not 1 <= limit <= 4096:
        return ""
    text = exact_text(value, limit + 64)
    if text is None:
        return ""
    # Canonical identity: padded/fullwidth variants split
    # one Space/principal into two; secret/unsafe ids rode
    # audit (c/e).
    text = _canonical_identity(text)
    if not text or len(text) > limit or _secret_shaped(text):
        return ""
    if _invisible_identity(text) or _reserved_identity(text) \
            or _mixed_homoglyph(text) or _joiner_shadow(text) \
            or _identity_shape_refused(text) \
            or not _has_substance(text):
        return ""
    return text


def verdict_int(value: Any, low: int, high: int) -> Optional[int]:
    """TS verdict integer: exact int or bounded digit text."""
    if type(low) is not int or type(high) is not int or low > high:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = int.__int__(value)
    elif isinstance(value, str):
        text = exact_text(value, 20)
        # ASCII digits only: superscript isdigit() crashed
        # int(), Arabic-Indic digits silently parsed (c).
        digits = text[1:] if text and text.startswith("-") else text
        if not digits or not all("0" <= ch <= "9" for ch in digits):
            return None
        number = int(text)
    else:
        return None
    return number if low <= number <= high else None


def verdict_indices(value: Any, count: int) -> Optional[list]:
    """Verdict index list: exact ints in range, no wrap/dupes."""
    if type(count) is not int or not 0 <= count <= 10_000_000:
        return None
    if type(value) is not list or len(value) > count:
        return None
    out = []
    seen = set()
    for item in value:
        index = verdict_int(item, 0, max(count - 1, 0)) \
            if count else None
        if index is None or index in seen:
            return None
        seen.add(index)
        out.append(index)
    return out


def original_entry_times_ok(data: Any, now: Optional[float] = None) -> bool:
    """Stored-original time consistency (context-check-d).

    A tampered far-future ``created_at``/``expires_at`` made
    an original immortal and eviction-proof. True entries:
    created in the past (+300s skew), expiry after creation
    and within the 30-day TTL ceiling.
    """
    if type(data) is not dict:
        return False
    moment = time.time() if now is None else now
    if type(moment) not in (int, float):
        return False
    moment = float.__float__(moment) \
        if isinstance(moment, float) else int.__int__(moment)
    if finite_number_or_none(moment) is None:
        return False

    def exact_epoch(value: Any) -> Optional[float]:
        # Exact numeric value first: giant ints crashed
        # float() and evil float hooks ran (e).
        if type(value) not in (int, float):
            return None
        if isinstance(value, int):
            number = int.__int__(value)
            return float(number) if abs(number) <= 4102444800 \
                else None
        number = float.__float__(value)
        return number + 0.0 if math.isfinite(number) else None

    created = exact_epoch(data.get("created_at"))
    expires = exact_epoch(data.get("expires_at"))
    if created is None or expires is None:
        return False
    return (0 <= created <= moment + 300
            and created < expires
            <= created + 30 * 24 * 3600)


def strict_json_object(raw: Any) -> Optional[dict]:
    """Stored original entry: strict JSON object, duplicate keys
    and NaN refused (delegates atomic_value sole authority)."""
    text = exact_text(raw, MAX_ORIGINAL_FILE_BYTES)
    if text is None:
        return None
    from .atomic_value import strict_json_loads
    ok, parsed = strict_json_loads(text)
    return parsed if ok and type(parsed) is dict else None


# --- caveman audit 2026-12-29: compression fidelity judgement ---
# Design learned from JuliusBrussee/caveman (Apache-2.0 from 3.0.0,
# LICENSE/NOTICE/LICENSING verified verbatim; no code copied):
# shrink what the agent reads/says, but code/commands/paths/
# numbers/negations stay exact and the original stays retrievable.
# Jarvis had compression mechanics but no fidelity authority: a
# summary dropping "not" or changing 42.5 to 43 could ride as if
# faithful. Sole authority here; garbage never passes.

_PROTECTED_RE = re.compile(
    r"`[^`\n]{1,500}`"                       # code spans verbatim
    r"|~?/[\w.\-]+(?:/[\w.\-]+)+"            # paths
    r"|\d+(?:\.\d+)?%?"                      # numbers / percents
    r"|\b(?:not|no|never|none|without|don'?t|doesn'?t|isn'?t|"
    r"aren'?t|won'?t|can'?t|cannot|mustn'?t|shouldn'?t)\b"
    r"|绝不|禁止|不得|不要|没有|未|无|不",
    re.IGNORECASE)


def judged_compression(original: Any, compressed: Any,
                       original_retrievable: Any) -> Optional[dict]:
    """Faithful-compression verdict or None.

    Usable only when: both exact bounded text, compressed strictly
    shorter, original retrievable is exact True, and every
    protected token (code span, path, number, negation) in the
    original survives verbatim at least as many times in the
    compressed text. Anything else reads None, never a guess.
    """
    orig = exact_text(original, MAX_ORIGINAL_CHARS)
    comp = exact_text(compressed, MAX_ORIGINAL_CHARS)
    if orig is None or comp is None or not orig or not comp:
        return None
    if original_retrievable is not True:
        return None
    if len(comp) >= len(orig):
        return None
    from collections import Counter
    need = Counter(m.group(0).lower()
                   for m in _PROTECTED_RE.finditer(orig))
    have = Counter(m.group(0).lower()
                   for m in _PROTECTED_RE.finditer(comp))
    # Code spans/paths/numbers must match case-exact too: recount
    # non-negation tokens without folding.
    need_exact = Counter(
        m.group(0) for m in _PROTECTED_RE.finditer(orig)
        if m.group(0)[0] in "`~/0123456789")
    have_exact = Counter(
        m.group(0) for m in _PROTECTED_RE.finditer(comp)
        if m.group(0)[0] in "`~/0123456789")
    if any(have_exact[t] < n for t, n in need_exact.items()):
        return None
    if any(have[t] < n for t, n in need.items()):
        return None
    return {"original_chars": len(orig), "compressed_chars": len(comp),
            "protected_tokens": sum(need.values())}


def compression_may_use(original: Any, compressed: Any,
                        original_retrievable: Any) -> bool:
    """True only for a judged-faithful compression."""
    return judged_compression(original, compressed,
                              original_retrievable) is not None


# OpenViking audit 2026-12-29 (AGPL-3.0 core, design only, no code
# copied): read the summary before the source. Directory context
# loads in tiers -- a one-sentence abstract for relevance, an
# overview for planning, full detail only on explicit need.
# Jarvis had compression fidelity but no tiered-load authority:
# full detail could ride into context by default and an over-long
# "abstract" could pass as the cheap tier. Sole authority here;
# over-cap reads None, never silently truncated-as-complete.

_CONTEXT_TIER_CAPS = {"abstract": 256, "overview": 4000,
                      "detail": MAX_ORIGINAL_CHARS}


def judged_context_load(tier: Any, chars: Any, budget: Any,
                        need_detail: Any) -> Optional[dict]:
    """Tiered context-load verdict or None.

    Usable only when: tier is an exact spelling, chars/budget are
    exact bounded ints (bool is not an int), the tier fits both
    its cap (abstract 256, overview 4000, detail bounded) and the
    budget, and detail additionally carries exact True need --
    full content never loads by default. Anything else None.
    """
    if type(tier) is not str or tier not in _CONTEXT_TIER_CAPS:
        return None
    if type(chars) is not int or type(budget) is not int:
        return None
    if not 1 <= chars <= _CONTEXT_TIER_CAPS[tier]:
        return None
    if not 1 <= budget <= MAX_ORIGINAL_CHARS or chars > budget:
        return None
    if tier == "detail" and need_detail is not True:
        return None
    return {"tier": tier, "chars": chars, "budget": budget}


def context_load_may(tier: Any, chars: Any, budget: Any,
                     need_detail: Any) -> bool:
    """True only for a judged tiered context load."""
    return judged_context_load(tier, chars, budget,
                               need_detail) is not None


# Context Mode audit 2026-12-29 (Elastic License 2.0, restricted,
# design only, no code copied): bulky tool output stays out of the
# context window -- the full text is indexed locally and only a
# small summary/search result enters. Jarvis had tiered context
# load and compression fidelity but no tool-output admission
# authority: a 56 KB snapshot could inline whole. Sole authority
# here; large output without an indexed, retrievable original and
# a bounded summary reads None, never truncated-as-complete.

_TOOL_OUTPUT_INLINE_CAP = 4096
_TOOL_OUTPUT_SUMMARY_CAP = 2048


def judged_tool_output_admission(raw_chars: Any, indexed: Any,
                                 summary_chars: Any) -> Optional[str]:
    """Tool-output context admission verdict or None.

    "inline" only when raw output fits the inline cap.
    "summary_only" only when larger output is indexed (exact True,
    original retrievable) and carries a summary within its cap and
    at most a quarter of the raw size. Garbage (bool is not an
    int, non-bool indexed, out-of-range) reads None.
    """
    if type(raw_chars) is not int or type(summary_chars) is not int:
        return None
    if type(indexed) is not bool:
        return None
    if not 1 <= raw_chars <= MAX_ORIGINAL_CHARS:
        return None
    if not 0 <= summary_chars <= _TOOL_OUTPUT_SUMMARY_CAP:
        return None
    if raw_chars <= _TOOL_OUTPUT_INLINE_CAP:
        return "inline"
    if indexed is not True or summary_chars < 1:
        return None
    if summary_chars * 4 > raw_chars:
        return None
    return "summary_only"


def tool_output_may_enter_context(raw_chars: Any, indexed: Any,
                                  summary_chars: Any) -> bool:
    """True only for a judged tool-output admission."""
    return judged_tool_output_admission(
        raw_chars, indexed, summary_chars) is not None


# RTK audit 2026-12-29 (queue 139; rtk-ai/rtk CLI/filters
# Apache-2.0, engine/ and proxy/ BUSL-1.1 not taken; design
# only, no code copied): a CLI proxy compresses command output
# before the agent reads it -- failures only with assertions,
# passing collapsed to counts, grouped/deduplicated, hook
# rewrites shell commands, raw recall/bypass, gain measured in
# output bytes (bytes/4 estimate), not bill reduction. Jarvis
# had compression fidelity, tiered load and tool-output
# admission but no command-output filter authority: a lossy
# filter could hide failures, change the exit code, print more
# than raw, or a command rewrite could dodge approval of the
# original command. Sole authority here; garbage reads None,
# never filtered-as-complete.


_COMMAND_FILTER_KINDS = frozenset({
    "git_status", "git_diff", "git_log", "pytest", "cargo_test",
    "npm_test", "go_test", "ruff", "eslint", "clippy", "ls",
    "tree", "grep", "docker_ps", "kubectl_get",
})


def judged_command_output_filter(space_id: Any, command_kind: Any,
                                 raw_chars: Any,
                                 filtered_chars: Any,
                                 exit_code_preserved: Any,
                                 failures_shown: Any,
                                 raw_retrievable: Any,
                                 approval_on_original: Any,
                                 savings_basis: Any) -> Optional[str]:
    """Command-output filter verdict or None.

    "filter" only when: named Space (wildcard refused), the
    filter is registered for that command kind, sizes are exact
    bounded ints with filtered never larger than raw, the exit
    code is preserved, failures are shown, the raw output stays
    retrievable, approval was judged on the original command
    (a rewrite never bypasses it), and any savings claim is
    labelled an output-bytes estimate. Named refusals for
    well-typed violations; garbage (bool is not an int, non-bool
    flags, unknown spellings) reads None, never filters.
    """
    if type(space_id) is not str or type(command_kind) is not str:
        return None
    if type(raw_chars) is not int or type(filtered_chars) is not int:
        return None
    for flag in (exit_code_preserved, failures_shown,
                 raw_retrievable, approval_on_original):
        if type(flag) is not bool:
            return None
    if type(savings_basis) is not str:
        return None
    if space_id == "*" or not space_id.strip():
        return "refuse_wildcard_space"
    if command_kind not in _COMMAND_FILTER_KINDS:
        return "refuse_unregistered_filter"
    if not 1 <= raw_chars <= MAX_ORIGINAL_CHARS:
        return "refuse_size_unbounded"
    if not 1 <= filtered_chars <= MAX_ORIGINAL_CHARS:
        return "refuse_size_unbounded"
    if filtered_chars > raw_chars:
        return "refuse_filtered_larger_than_raw"
    if exit_code_preserved is not True:
        return "refuse_exit_code_changed"
    if failures_shown is not True:
        return "refuse_failures_hidden"
    if raw_retrievable is not True:
        return "refuse_raw_not_retrievable"
    if approval_on_original is not True:
        return "refuse_rewrite_bypasses_approval"
    if savings_basis != "output_bytes_estimate":
        return "refuse_savings_claim_unlabelled"
    return "filter"


def command_output_filter_may_apply(**kwargs: Any) -> bool:
    """True only for a judged command-output filter."""
    return judged_command_output_filter(**kwargs) == "filter"
