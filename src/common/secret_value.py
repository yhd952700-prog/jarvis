"""Sole authority for secret-store name/value/space shape judging.

Garbage shapes fail closed: write surfaces raise a neutral ValueError,
read surfaces return None/False. Nothing here echoes the rejected
value back to the caller.
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_PREFIXES

import re
import unicodedata
from typing import Optional

from .session_value import secret_shaped_text
from src.common.policy_value import JOINER_CHARS, TRUTHY_WORDS as _TRUE_FLAGS
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES
from src.common.policy_value import EMPTY_DOT_SEGMENTS
from src.common.policy_value import TRAILING_DOT_OR_SPACE
from src.common.policy_value import SMALL_SEGMENT_WIDTHS

_OWNERSHIP_SUFFIX = ".__ownership__"
_MAX_NAME = 512
_MAX_VALUE = 1_000_000
_MAX_SPACE = 200
# Raw-length slack: judge the raw length before any strip/scan, so a
# multi-megabyte padded string is refused without scanning it whole.
_SLACK = 1024


def _exact_text(value, cap: int) -> Optional[str]:
    """Exact str within cap+slack and without surrogates, or None.

    Subclasses are refused whole: overridden strip/encode/endswith
    hooks must never decide a name, identity or value, and surrogate
    text crashes utf-8 encoding downstream (filenames, AAD, JSON).
    The raw length is judged first: scanning a giant padded string
    for surrogates before the cap applied was an unbounded scan (d).
    """
    if type(value) is not str or len(value) > cap + _SLACK:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    return value


def _invisible(ch: str) -> bool:
    """Format/invisible characters that split one visual identity
    into shadow spellings (Cf/Zl/Zp, CGJ, variation selectors, tag
    characters, noncharacters). ZWNJ/ZWJ keep legitimate name use."""
    if ch in JOINER_CHARS:
        return False
    code = ord(ch)
    if code == 0x034F or 0x20D0 <= code <= 0x20F0 \
            or 0xFE20 <= code <= 0xFE2F \
            or 0xFE00 <= code <= 0xFE0F \
            or 0xE0100 <= code <= 0xE01EF \
            or 0xE0000 <= code <= 0xE007F \
            or 0xFDD0 <= code <= 0xFDEF \
            or code & 0xFFFE == 0xFFFE:
        return True
    # Enclosing marks / private-use / unassigned code points are
    # shadow spellings beside the bare identity (secret-check-f;
    # approval face already refused Me/Co/Cn).
    # Invisible fillers (Khmer/Hangul/braille/object replacement)
    # delegate to the principal authority (secret-check-g).
    from .principal_names import _INVISIBLE_FILLERS
    return ch in _INVISIBLE_FILLERS or unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_MARK_CATEGORIES


def _identity_text(value, cap: int) -> Optional[str]:
    """Canonical identity text: exact, bounded, NFC-folded, no
    whitespace/invisible/secret-shaped spelling, with visible
    substance. NFD and NFC spellings are one identity, not shadows;
    a credential-shaped name must never ride list/UI surfaces."""
    value = _exact_text(value, cap)
    if value is None:
        return None
    value = unicodedata.normalize("NFC", value)
    if not value or len(value) > cap:
        return None
    if any(ch.isspace() or _invisible(ch) for ch in value):
        return None
    if not any(unicodedata.category(ch)[0] in "LNS" for ch in value):
        return None
    # Bare email is an identity, not a credential (secret-check-i;
    # principal/label faces keep it, labelled email still judges).
    from .member_value import _bare_email
    if not _bare_email(value) and secret_shaped_text(value):
        return None
    # Entity/injection/variant/QP/percent spellings are a second
    # identity beside the bare name (secret-check-g); judgement
    # delegates to principal/catalog authorities, no local copy.
    # a#0 index names keep (# is not an injection separator here).
    from .catalog_value import _encoded_variant_refused
    from .principal_names import identity_shape_refused
    if any(ch in value for ch in ";|,?") \
            or identity_shape_refused(value) \
            or _encoded_variant_refused(value):
        return None
    # Wrapped/tail-variant, overlay, non-ASCII namespace, leet
    # reserved and labelled-PII/synonym-secret spellings were a
    # second identity beside the bare name/Space while member/tag/
    # label faces already refused them (secret-check-i).
    # Judgement delegates to those authorities, no local copy.
    from .catalog_value import _leet_reserved_refused
    from .grant_value import _nonascii_separator_copies
    from .mascot_value import _synonym_namespace_refused
    from .principal_names import overlay_mark_refused
    from .tag_value import (
        _NAMESPACE_STEMS, _SYNONYM_STEMS, _wrapped_or_tail)
    if overlay_mark_refused(value) \
            or _leet_reserved_refused(value) \
            or _labelled_identity(value):
        return None
    # Chinese-bracket wrapped spelling and a synonym-namespace
    # segment (connctr/account:alice) were a second identity
    # beside the bare name while permission/org faces already
    # refused them (secret-check-j); stem judgement delegates
    # to the mascot authority.  model_hub:account:<id> and
    # read:docs keep: their head is no synonym stem.
    for segment in value.split("/"):
        if _wrapped_or_tail(segment) \
                or _leet_reserved_refused(segment) \
                or _synonym_namespace_refused(segment) \
                or (len(segment) > 2
                    and segment.startswith("【")
                    and segment.endswith("】")):
            return None
    for segment in value.replace(":", "/").split("/"):
        if _wrapped_or_tail(segment) \
                or _leet_reserved_refused(segment):
            return None
    for copy in _nonascii_separator_copies(value):
        stem, found, rest = copy.casefold().partition(":")
        if found and rest and stem in (
                _NAMESPACE_STEMS | _SYNONYM_STEMS):
            return None
    return value


def _labelled_identity(value: str) -> bool:
    """Labelled PII / synonym-secret value / leet sensitive
    spelling carried by a secret name or Space key
    (secret-check-i). Delegates to redaction/retention/privacy;
    bare email, bare topic words and prose names
    (password-manager, token_count) keep."""
    from .member_value import _bare_email
    if _bare_email(value):
        return False
    # Dot/slash/leet labelled spellings (magic.link.<value>,
    # credit.sc0re.750, magic_1ink-<value>, my.pin.is.1234)
    # rode name/Space while mascot/approval faces already
    # refused them (secret-check-j); judgement delegates to
    # the mascot labelled authority, and the dot/slash-folded
    # copy re-enters this same judgement.  connctr/github,
    # db/password and vault.db fold to no labelled shape.
    from .mascot_value import _labelled_bad_text
    if _labelled_bad_text(value):
        return True
    folded = value.replace(".", "-").replace("/", "-")
    if folded != value and _labelled_identity(folded):
        return True
    from .privacy_value import _is_plaintext_field
    from .redaction import _is_pii_key, pii_violations
    from .retention_value import _joined_secret
    digit_or_at = any(ch.isdigit() or ch == "@" for ch in value)
    if digit_or_at and _is_plaintext_field(value):
        return True
    copies = {value, value.replace("-", " ")}
    if digit_or_at:
        copies.add(value.replace("-", "\uff1a"))
    if any(pii_violations(copy) or _joined_secret(copy)
           for copy in copies):
        return True
    parts = value.replace("-", "_").split("_")
    for cut in range(1, len(parts)):
        prefix = "_".join(parts[:cut])
        remainder = "".join(parts[cut:])
        # Same single-tail / digit-run gate as the profile
        # authority (ci45): compound topic names with a lone
        # trailing digit (pytest tmp dirs) are not values.
        if len(parts[cut:]) != 1:
            continue
        if (_is_pii_key(prefix) or _is_plaintext_field(prefix)) \
                and (any(a.isdigit() and b.isdigit()
                         for a, b in zip(remainder, remainder[1:]))
                     or len(remainder) >= 12):
            return True
    return False


def _reserved_or_homoglyph(value: str) -> bool:
    """Namespace/reserved second identity or mixed homoglyph.

    Judgement delegates to the approval/path authorities, never a
    local copy: agent:/human/ prefixes and null/global_legacy
    placeholders rode secret names and Space keys beside the bare
    identity while approval/budget/member already refused them
    (secret-check-f)."""
    from .approval_value import _reserved_identity
    from .path_value import mixed_homoglyph

    return value.lower() in ("n/a",) \
        or _reserved_identity(value) or mixed_homoglyph(value)


def secret_name(value) -> Optional[str]:
    """A usable secret name (canonical NFC spelling), or None.

    Names are opaque ids that ride into Vault paths and list/UI
    surfaces: single-token segments joined by ``/`` (nested refs
    like ``connctr/github`` are legitimate), never traversal or
    empty segments escaping the Vault prefix, never ending in the
    ownership-record suffix (key collision with the binding record
    in the same namespace).
    """
    # Store-generated credential_ref keys are canonical: the full
    # identity battery randomly refused ~1.7% of UUID suffixes as
    # secret/PII-shaped (measured 5/300), so create_provider
    # intermittently died on its own generated key (CI shard 4).
    # Exact generated shape only, no widening (ci57 twin).
    if type(value) is str and re.fullmatch(
            r"model_hub:account:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}"
            r"-[0-9a-f]{4}-[0-9a-f]{12}|vault/entry/[0-9a-f]{32}"
            r"|model/[0-9a-f]{12}"
            r"|connctr/[a-z0-9][a-z0-9-]{0,63}/[0-9a-f]{32}"
            r"|connctr/oauth-pkce/[0-9a-f]{16}",
            value):
        # vault/entry/<uuid4hex> is the same generated shape
        # (gateway vault _store_key; CI shard19 setup died on it).
        # model/<uuid4hex[:12]> is ModelConfigStore._ref_for: an
        # all-digit suffix reads as PII-shaped and create died on
        # its own generated ref (CI 53191591048 shard 23,
        # measured 1/2000 refused locally).
        # connctr/<service>/<uuid4hex> is ConnectAppsService's
        # account credential ref and connctr/oauth-pkce/<16hex>
        # its pending-PKCE key: a bank-card-shaped digit
        # subsequence in the suffix refused ~1/1000 connects on
        # their own generated ref (CI 53200894096 shard 31;
        # credential_value.vault_name_or_empty twin).
        return value
    value = _identity_text(value, _MAX_NAME)
    if value is None:
        return None
    if value.endswith(_OWNERSHIP_SUFFIX) or "\\" in value:
        return None
    if _reserved_or_homoglyph(value):
        return None
    # Windows device-alias segments (CON/con.txt/COM1, 8.3 alias)
    # and trailing dots were second spellings beside the bare name
    # on Windows (secret-check-f); judgement delegates to the path
    # authority.  Colon refs (model_hub:account:<id>) are the
    # legitimate internal key shape and stay.
    from .path_value import _windows_alias_stem

    if any(seg in EMPTY_DOT_SEGMENTS or _windows_alias_stem(seg)
           or seg.endswith(".") for seg in value.split("/")):
        return None
    return value


def reject_ownership_suffix_name(value) -> None:
    """Raise for a name colliding with an ownership record key.

    Read/delete surfaces otherwise fail closed quietly for garbage
    names, but the ownership-suffix shape is a namespace-collision
    attempt against the binding record and must be refused loudly
    (vault-sweep2), never read as the binding or deleted as a value.
    """
    if type(value) is str and len(value) <= _MAX_NAME + _SLACK \
            and unicodedata.normalize("NFC", value).endswith(
                _OWNERSHIP_SUFFIX):
        raise ValueError("invalid secret name")


def secret_name_or_raise(value) -> str:
    name = secret_name(value)
    if name is None:
        raise ValueError("invalid secret name")
    return name


def secret_value(value, *, allow_empty: bool = False) -> Optional[str]:
    """A storable secret value (text only, bounded), or None.

    The value itself is owner content and is not shape-judged
    beyond exact text and the bound."""
    if type(value) is not str or len(value) > _MAX_VALUE:
        return None
    value = _exact_text(value, _MAX_VALUE)
    if value is None:
        return None
    if not value and allow_empty is not True:
        return None
    return value


def secret_value_or_raise(value) -> str:
    judged = secret_value(value)
    if judged is None:
        raise ValueError("invalid secret value")
    return judged


_RESERVED_SPACE_PREFIXES = RESERVED_SPACE_PREFIXES


def secret_space_key(value) -> Optional[str]:
    """A Space identity token (canonical NFC); "" means no Space.

    Containers/bools/numbers are not identities -- ``str()`` of them
    must never match a stored binding. Reserved spellings
    (``__unassigned__``, ``role:``/``principal:`` prefixes) are not
    Spaces and must never bind or match one.
    """
    if type(value) is str and value == "":
        return ""
    value = _identity_text(value, _MAX_SPACE)
    if value is None or value == "__unassigned__" \
            or value.startswith(_RESERVED_SPACE_PREFIXES):
        return None
    # Namespace/reserved/homoglyph spellings and Windows-alias or
    # path shapes (a/b, ../alice, CON, alice., alice:ads) were a
    # second Space beside the bare one (secret-check-f).
    from .path_value import component_or_none

    from .member_value import _bare_email
    if _reserved_or_homoglyph(value) or (
            not _bare_email(value)
            and component_or_none(value) != value):
        return None
    return value


_MAX_PATH = 4096
_MAX_PASSPHRASE = 4096
_MIN_NEW_PASSPHRASE = 8


def secret_path(value) -> Optional[str]:
    """A usable filesystem path text, or None for garbage shapes."""
    # Only exact text or a real pathlib path: an evil __fspath__
    # must never redirect where secret material is read/written.
    from pathlib import Path, PosixPath, WindowsPath
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    value = _exact_text(value, _MAX_PATH)
    if value is None or not value.strip() or len(value) > _MAX_PATH:
        return None
    if any(_invisible(ch) for ch in value):
        return None
    # Shadow path segments (secret-check-i): wrapped/variant/
    # labelled segment, ADS colon, trailing dot/space and
    # Windows device alias are a second spelling of the vault
    # path on Windows while manifest/company faces refuse them.
    from .catalog_value import _leet_reserved_refused
    from .grant_value import _nonascii_separator_copies
    from .mascot_value import _synonym_namespace_refused
    from .path_value import _windows_alias_stem
    from .principal_names import overlay_mark_refused
    from .tag_value import (
        _NAMESPACE_STEMS, _SYNONYM_STEMS, _wrapped_or_tail)
    for segment in value.replace("\\", "/").split("/"):
        if segment in EMPTY_DOT_SEGMENTS or (
                len(segment) == 2 and segment[1] == ":"
                and segment[0].isalpha()):
            continue
        stem = segment.rsplit(".", 1)[0]
        # Leet-reserved / non-ASCII-namespace / chinese-bracket
        # / variant-separator segment (nu11.txt,
        # human\u5bc6alice.txt, \u3010alice\u3011.txt,
        # alice\u00b7bob.txt) was a second spelling of the
        # vault path while manifest/company faces refuse them
        # (secret-check-j); judgement delegates to
        # catalog/grant/tag/mascot.  null.txt, cafe and
        # account-alice.txt keep.
        # Plain reserved filename (null.txt) keeps; only the
        # leet respelling is the shadow.
        shadow = (stem.casefold() not in (
            "null", "none", "undefined", "global_legacy",
            "unassigned")
            and (_leet_reserved_refused(segment)
                 or _leet_reserved_refused(stem))) \
            or _synonym_namespace_refused(segment) \
            or _synonym_namespace_refused(stem) \
            or (len(stem) > 2 and stem.startswith("\u3010")
                and stem.endswith("\u3011"))
        if not shadow:
            for copy in _nonascii_separator_copies(stem):
                cstem, found, rest = \
                    copy.casefold().partition(":")
                if found and rest and cstem in (
                        _NAMESPACE_STEMS | _SYNONYM_STEMS):
                    shadow = True
                    break
        if shadow or segment.endswith(TRAILING_DOT_OR_SPACE) \
                or ":" in segment \
                or _windows_alias_stem(segment) \
                or _wrapped_or_tail(segment) \
                or _wrapped_or_tail(stem) \
                or overlay_mark_refused(segment) \
                or any(ch in segment for ch in "\u2022\u2044\u00b7"):
            return None
        # ci49: a path segment naming a topic
        # (test_card_short_number_masked0) is a directory,
        # not a labelled credential; actual secret values
        # in a segment still refuse.
        from .grant_value import _split_secret
        from .redaction import contains_secret
        if contains_secret(segment) or _split_secret(segment):
            return None
        # ci-cluster-shard23: a segment starting with a
        # labelled value (身份证号-<digits>.txt /
        # magic.link.<value>.txt / credit.sc0re.750.txt)
        # rode secret_path while identity faces refused
        # it; anchored at the segment start so topic
        # directory names (test_card_short_number_masked0,
        # ci49) and password-manager/account-alice keep.
        import re as _re
        if _re.match(
                r"(?i)(?:身份证号|取件码|信用分"
                r"|magic[._\-]?[l1]ink|invite[._\-]?code"
                r"|reset[._\-]?code|ssh[._\-]?key"
                r"|credit[._\-]?sc[0o]re"
                r"|bank[._\-]?account|account[._\-]?number"
                r"|national[._\-]?id|id[._\-]?number"
                r"|pin[._\-]?code"
                r"|access[._\-]?key[._\-]?id)"
                r"[-_.][A-Za-z0-9]{3,}", segment):
            return None
    return value


def secret_passphrase(value, *, new: bool = False) -> Optional[str]:
    """Passphrase text; new passphrases need visible substance.

    Existing stores keep unlocking with their historical passphrase
    (``new=False`` only judges shape); creating/rotating to a
    trivial or invisible-only passphrase (eight ZWSP/spaces/combining
    marks read as length 8) is refused.
    """
    if value is None:
        return None
    value = _exact_text(value, _MAX_PASSPHRASE)
    if value is None or not value or len(value) > _MAX_PASSPHRASE:
        return None
    if new:
        if any(_invisible(ch) for ch in value):
            return None
        if _weak_new_passphrase(value):
            return None
        visible = [ch for ch in value
                   if not ch.isspace()
                   and not unicodedata.category(ch).startswith("M")]
        if len(visible) < _MIN_NEW_PASSPHRASE:
            return None
    return value


_WEAK_PASSPHRASES = frozenset({
    "password", "passw0rd", "12345678", "123456789", "qwertyui",
    "qwerty123", "abcd1234", "letmein1", "iloveyou", "admin123",
    "jarvis123", "changeme", "secret123"})


def _weak_new_passphrase(value: str) -> bool:
    """Predictable new passphrase (secret-check-f).

    Common words, one repeated character, short-period tiling and
    monotonic sequences read as length-8 substance but guess in
    seconds; historical unlock (new=False) is unchanged."""
    folded = value.strip().lower()
    if folded in _WEAK_PASSPHRASES or folded.startswith("jarvis"):
        return True
    compact = "".join(folded.split())
    if len(set(compact)) == 1:
        return True
    for period in SMALL_SEGMENT_WIDTHS:
        if len(compact) >= period * 2 and compact == (
                compact[:period] * (len(compact) // period + 1)
        )[:len(compact)]:
            return True
    codes = [ord(ch) for ch in compact]
    if len(codes) >= 8 and all(
            b - a == 1 for a, b in zip(codes, codes[1:])):
        return True
    # Reversed/column keyboard runs and homoglyph/reversed weak
    # words (secret-check-g): token placeholder authority for
    # long shapes, short-run table here for the 8-char floor.
    # Homoglyph/fullwidth weak word is the weak word; an umlaut
    # passphrase (paesswoerd-123 with diacritics) keeps -- only
    # lookalike/fullwidth spellings fold (secret-check-g).
    from .principal_names import shadow_fold_text
    folded_shadow = shadow_fold_text(compact)
    if any(0x370 <= ord(ch) <= 0x52F or 0xFF01 <= ord(ch) <= 0xFF5E
           for ch in compact) and any(
            word in folded_shadow or word[::-1] in folded_shadow
            for word in _WEAK_PASSPHRASES):
        return True
    if any(word[::-1] in compact for word in _WEAK_PASSPHRASES
           if len(word) >= 8):
        return True
    for seq in ("0123456789", "abcdefghijklmnopqrstuvwxyz",
                "qwertyuiop", "asdfghjkl", "zxcvbnm",
                "1qaz2wsx3edc4rfv", "qazwsxedcrfvtgb"):
        if len(compact) >= 8 and (compact in seq * 2
                                  or compact in seq[::-1] * 2):
            return True
    # Weak word + digits/year and leet weak word met the 8-char
    # floor (password123 / welcome1 / summer2024 / p@ssword,
    # secret-check-i); judgement delegates to the token
    # placeholder authority. ASCII only: an umlaut passphrase
    # keeps (secret-check-d), homoglyph/fullwidth already judge
    # above. A long passphrase merely mentioning a season keeps
    # via the placeholder length rules.
    if compact.isascii():
        from .token_value import _placeholder_secret
        if _placeholder_secret(compact):
            return True
    # Month + year is the season+year shape with a month word;
    # letter-run + digit-run and interleaved digit/keyboard
    # walks (abc12345 / 1q2w3e4r) are sequences, not substance.
    months = ("january", "february", "march", "april", "may",
              "june", "july", "august", "september", "october",
              "november", "december")
    if len(compact) <= 24 and any(
            month + year in compact or year + month in compact
            for month in months
            for year in (str(y) for y in range(1970, 2040))):
        return True
    import re
    match = re.fullmatch(r"([a-z]{3,})([0-9]{3,})", compact) or \
        re.fullmatch(r"([0-9]{3,})([a-z]{3,})", compact)
    if match:
        first, second = match.groups()
        letters = first if first.isalpha() else second
        digits = second if first.isalpha() else first
        if letters in "abcdefghijklmnopqrstuvwxyz" * 2 \
                and digits in "0123456789" * 2:
            return True
    for walk in ("1q2w3e4r5t6y7u8i9o0p",
                 "q1w2e3r4t5y6u7i8o9p0"):
        if len(compact) >= 8 and (compact in walk
                                  or compact in walk[::-1]):
            return True
    # Short letter frame around a digit sequence met the floor
    # (aa1234567 / lol12345 / 123456789a, secret-check-j): a
    # monotonic digit run is a sequence, not substance.
    match = re.fullmatch(r"([a-z]{1,3})([0-9]{5,})", compact) \
        or re.fullmatch(r"([0-9]{5,})([a-z]{1,3})", compact)
    if match:
        digits = match.group(2) if match.group(1).isalpha() \
            else match.group(1)
        if digits in "0123456789" * 2 \
                or digits in "9876543210" * 2:
            return True
    return False


def secret_kdf(value) -> Optional[str]:
    # Exact text only: an evil __eq__ must never read as a known KDF.
    # Encoded/case spellings read the true word (secret-check-g),
    # decoding delegates to the protocol authority.
    if type(value) is not str or len(value) > 64:
        return None
    from .protocol_value import decoded_identity_text
    judged = decoded_identity_text(value.strip(" \t")).lower()
    return judged if judged in ("argon2", "pbkdf2") else None


def secret_env_flag(value) -> bool:
    """An explicit opt-in env flag; only true spellings enable.

    ``"false"``/``"0"``/``"off"``/garbage are truthy strings -- for
    the dev-ephemeral plaintext backend that misreading silently
    downgrades secret storage to memory, so anything but an exact
    true spelling reads disabled.
    """
    if type(value) is not str or len(value) > 64:
        return False
    from .protocol_value import decoded_identity_text
    return decoded_identity_text(
        value.strip(" \t")).lower() in _TRUE_FLAGS


# --- Infisical audit 20261229: secret-sync judgement ---
# Infisical (MIT Expat outside ee/, ee/ enterprise licence
# learn-only; no code taken) syncs secrets per project/
# environment to GitHub/Vercel/AWS/Kubernetes/Terraform.
# Jarvis sole authority here: an outbound secret sync is an
# exfiltration surface, so it runs only with named
# destination + named environment, explicit owner approval
# (outbound always asks), Space-bound scope, bounded count
# and a named revocation path. Secret values never ride in
# the judgement. Garbage reads None and never syncs.
SECRET_SYNC_DESTINATIONS = (
    "github", "vercel", "aws", "kubernetes", "terraform")
SECRET_SYNC_ENVIRONMENTS = (
    "development", "staging", "production")
SECRET_SYNC_COUNT_MAX = 100


def judged_secret_sync(destination, environment, owner_approved,
                       space_bound, secret_count,
                       revocation_named) -> Optional[str]:
    if type(destination) is not str or destination not in SECRET_SYNC_DESTINATIONS:
        return None
    if type(environment) is not str or environment not in SECRET_SYNC_ENVIRONMENTS:
        return None
    for flag in (owner_approved, space_bound, revocation_named):
        if type(flag) is not bool:
            return None
    if type(secret_count) is not int:
        return None
    if not owner_approved:
        return "refuse_no_owner_approval"
    if not space_bound:
        return "refuse_unbound_space"
    if not revocation_named:
        return "refuse_no_revocation"
    if not 1 <= secret_count <= SECRET_SYNC_COUNT_MAX:
        return "refuse_unbounded_count"
    return "run_secret_sync"


def secret_sync_may_run(destination, environment, owner_approved,
                        space_bound, secret_count,
                        revocation_named) -> bool:
    return judged_secret_sync(
        destination, environment, owner_approved, space_bound,
        secret_count, revocation_named) == "run_secret_sync"
