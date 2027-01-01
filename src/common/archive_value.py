"""Release-archive shape judgement sole authority (archive-check 20261227).

A release archive is untrusted input, yet its member names crossed
unjudged: ``src/./a.txt`` duplicated ``src/a.txt`` past the duplicate
check, ``src/x.txt:evil`` (Windows ADS), reserved device names and
trailing-dot segments were accepted, container/None names crashed
with the raw value echoed, a bare-string ``install_roots="src"``
split into per-char roots ``s``/``r``/``c``, a NaN size ceiling
disabled the zip-bomb cap, FIFO members passed as regular files,
extraction trusted pre-validated relpaths (``../evil`` wrote
outside the root, a symlinked parent directory redirected writes
outside), the copy stream was unbounded against the declared
member size, and the package version marker accepted duplicate
JSON keys plus unbounded control-laden version text. Garbage now
fails closed here; callers raise neutral errors, nothing echoes.
restore/backup/scan judged faces not redone; exact text
delegates path_value.

archive-check-b: NFC/NFD duplicates bypassed, Zs-edged and
Windows-illegal or >255-byte segments passed validation only to
fail mid-extract (partial install), roots/patterns kept
normalised duplicates, garbage ``allow_empty``/cap ceilings
crashed or widened, and the marker accepted deep/huge/secret/
non-finite/normalised-duplicate shapes.

zip-check-b: fullwidth spellings were second member/root/
pattern/label identities beside the canonical one, mixed-script
homoglyph, invisible-filler, noncharacter, pure-punctuation and
joiner-edged segments rode, and the marker accepted shadow
duplicate/sensitive keys, filler/noncharacter text and -0.0.
Fullwidth now canonicalises (NFKC) to the one identity; the
shadow shapes refuse.  Shadow folding delegates
``principal_names.shadow_fold_text`` (sole shadow authority).

archive-check-e: entity-encoded spellings were second member/
pattern/marker-key identities, wrapped/edge marker keys rode,
sensitive synonyms (authorization/privatekey/clientsecret/
mnemonic/dsn/plurals) were not sensitive, and leading-zero or
giant numeric version segments were second version identities.

archive-check-f: variant/wrapped/overlay spellings were second
member/pattern identities, synonym/leet sensitive marker keys
(magic_link/passw0rd) rode while token_count was refused, leet
shadow duplicate marker keys (4uthor beside author) coexisted,
and labelled PII rode member names.  Variant delegates catalog,
overlay delegates principal, sensitive keys delegate privacy,
PII delegates redaction.

archive-check-g: non-ASCII namespace (human+CJK+alice) and
leet-reserved (nu11) spellings were second member/pattern
identities, bank/pin/ssh labelled values rode member/pattern/
marker text, synonym-namespace marker keys (account:author)
coexisted beside the bare key, and a bare-email marker value
was refused.  Namespace delegates compliance, leet-reserved
delegates mascot, labelled text delegates mascot.

archive-check-h: pipe/box variant separators and the
remaining CJK wraps (double angle / tortoise variants) were
second member/pattern identities, variant/wrapped spellings
rode marker values/keys beside the member face that refused
them, and a dotted shadow duplicate marker key (a.uthor
beside author) coexisted.  Spaced prose separators keep.

archive-check-d: percent-encoded spellings were second member/
root/pattern/label/marker-key identities, separator-split secrets
rode member/pattern/marker text and a secret-shaped version,
CONIN$/CONOUT$/CLOCK$ and PUA/leading-mark segments rode, and
jwt/csrf/signature/pass_word marker keys were not sensitive.
Encoded/split-secret judgement delegates ``grant_value``.
"""
from __future__ import annotations

from src.common.policy_value import WINDOWS_RESERVED_STEMS, EMPTY_OR_DOT_SEGMENTS, JOINER_CHARS
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import ABSOLUTE_PATH_PREFIXES

import json
import math
import re
import unicodedata
from typing import Any, Optional, Tuple

from src.common.path_value import (
    filler_or_noncharacter as _filler_or_noncharacter,
    glob_pattern_or_none,
    glob_relpath_or_none,
    mixed_homoglyph as _mixed_homoglyph,
)
from src.common.principal_names import shadow_fold_text

__all__ = [
    "archive_relpath_or_none",
    "judged_archive_cap_or_none",
    "judged_archive_patterns_or_none",
    "judged_archive_roots_or_none",
    "package_marker_or_none",
    "package_version_or_none",
]

_MAX_SEGMENTS = 128
_MAX_SEGMENT_CHARS = 255
_RESERVED = WINDOWS_RESERVED_STEMS
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_ILLEGAL_SEGMENT = frozenset('<>:"|?*')
_SUPERSCRIPT = {"\u00b9": "1", "\u00b2": "2", "\u00b3": "3"}
_SENSITIVE_SEGMENTS = frozenset({
    "api", "auth", "bearer", "cookie", "credential", "credentials",
    "csrf", "jwt", "key", "otp", "passwd", "password", "private",
    "secret", "session", "sessionid", "signature", "token",
})
_VERSION = re.compile(
    r"[A-Za-z0-9]+(?:[._+\-][A-Za-z0-9]+)*\Z")
_WORD_RUN = re.compile(r"[^\W_]+", re.UNICODE)
_MULTI_SPACE = re.compile(r" {2,}")
_ENTITY = re.compile(r"&(?:#\d+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]+);")
_SENSITIVE_SQUASHED = frozenset({
    "accesskey", "apikey", "clientsecret", "privatekey",
    "secretkey", "seedphrase",
})


def _has_substance(text: str) -> bool:
    return any(ch.isalnum()
               or unicodedata.category(ch).startswith("S")
               for ch in text)


def _encoded_or_split_secret(text: str) -> bool:
    """Percent-encoded / separator-split secret shadow (grant)."""
    from src.common.grant_value import _encoded_shadow, _split_secret
    from src.common.session_value import secret_shaped_text

    if _encoded_shadow(text) or _split_secret(text):
        return True
    # A split secret hiding in one path segment behind an
    # extension (``src/s.k-<token>.txt``) is the same secret.
    for part in re.split(r"[\s/]+", text):
        # Judge the stem behind an extension, not the whole
        # part: a prose stem (bank-account-explained) must not
        # read secret-shaped only from its .txt tail (h).
        variants = [part.rsplit(".", 1)[0] if "." in part
                    else part]
        if any(_split_secret(v) or secret_shaped_text(v)
               for v in variants if v):
            return True
    return False


_WRAP_OPEN = "([{\u00ab\u2039\u300c\u300e\u3008\u300a\u3010\u3014\u3016\u3018\u301a"
_WRAP_CLOSE = ")]}\u00bb\u203a\u300d\u300f\u3009\u300b\u3011\u3015\u3017\u3019\u301b"
_VARIANT_TAIL = "\u2022\u00b7\u3002\uff0e\u2219\u22c5"


def _variant_wrapped_overlay(text: str) -> bool:
    """Variant/wrapped/overlay second spelling (archive-f).

    Variant punctuation delegates the catalog authority,
    overlay marks delegate principal; a wrapped stem
    (``[alice].txt``) or variant tail (``a\\u2022.txt``) is the
    same second identity beside the bare member.
    """
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import overlay_mark_refused

    if overlay_mark_refused(text):
        return True
    # Pipe/box variant separators (archive-h): an unspaced
    # ``alice|bob``-shaped spelling is a second identity;
    # spaced prose (``a | b``) keeps.
    if re.search(r"[^\s|\u00a6\u2016\u2502\u2503\u2758]"
                 r"[|\u00a6\u2016\u2502\u2503\u2758]"
                 r"[^\s|\u00a6\u2016\u2502\u2503\u2758]",
                 text):
        return True
    for part in re.split(r"[/\s]+", text):
        if not part or part in ("*", "**") or len(part) == 1:
            continue
        if _encoded_variant_refused(part):
            return True
        stem = part.split(".", 1)[0]
        if len(stem) > 2 and stem[0] in _WRAP_OPEN \
                and stem[-1] in _WRAP_CLOSE:
            return True
        if stem and stem[-1] in _VARIANT_TAIL:
            return True
    return False


def _labelled_pii(text: str) -> bool:
    from src.common.redaction import pii_violations
    # Filename separators hide the label colon/space the PII
    # authority keys on; judge a separator-folded copy too.
    folded = re.sub(r"[-_/.]+", " ", text)
    return bool(pii_violations(text) or pii_violations(folded))


_BARE_EMAIL = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\Z")


def _namespace_leet_labelled(text: str, *, labelled: bool = True) -> bool:
    """Namespace/leet-reserved/labelled second identity (g).

    ``human``+CJK+``alice`` / ``nu11`` member and pattern
    spellings, bank/pin/ssh labelled values
    (``bank_account-<digits>`` / ``my-pin-is-<digits>`` /
    dot/leet label copies) rode beside the faces that
    already refused them; namespace judgement delegates
    compliance, leet-reserved mascot, labelled text profile.
    Ordinary names (agent/null/cafe/password-manager) keep.
    """
    from src.common.compliance_value import _namespace_rest
    from src.common.mascot_value import (
        _labelled_bad_text, _leet_reserved)

    # Judge the whole member with separators folded to spaces:
    # the raw slash form fabricates a labelled value across
    # segments (sidecar/src/name-clean-judgement.ts read as
    # ``name`` + a long alpha value), while a genuinely
    # cross-segment labelled value (bank_account/123456)
    # still refuses in the folded copy.
    if labelled is not False and _labelled_bad_text(
            text.replace("/", " ")):
        return True
    for part in re.split(r"[/\s]+", text):
        if not part or part in ("*", "**"):
            continue
        stem = part.rsplit(".", 1)[0] if "." in part else part
        for cand in {part, stem}:
            # Bare reserved stems (null.txt) are ordinary
            # filenames; only the leet spelling is a second
            # identity beside them.
            if _namespace_rest(cand) is not None or (
                    any(ch.isdigit() for ch in cand)
                    and _leet_reserved(cand)):
                return True
        # Labelled judgement on the stem: an extension tail
        # must not lengthen a prose tail into a value
        # (bank-account-explained.txt keeps).
        if labelled is not False and (_labelled_bad_text(stem)
                                      or _labelled_bad_text(
                                      re.sub(r"[-_]+", " ", stem))):
            return True
    return False


def _joiner_edge(text: str) -> bool:
    return text[:1] in JOINER_CHARS \
        or text[-1:] in JOINER_CHARS


def archive_relpath_or_none(value: Any) -> Optional[str]:
    """Normalised safe relative archive path; garbage None.

    Exact bounded text only (evil ``str`` hooks never run).
    Backslashes normalise to ``/``; empty and ``.`` segments drop
    (so duplicates compare equal); absolute/drive/``~``/``..``
    forms, ``:`` anywhere (ADS), control characters, trailing
    dot/space segments and Windows reserved device names refuse.
    """
    text = glob_relpath_or_none(value)
    if text is None:
        return None
    if any(ch != " " and unicodedata.category(ch) == "Zs"
           for ch in text) or "\uff0f" in text or "\uff3c" in text \
            or _ENTITY.search(text):
        return None
    raw = unicodedata.normalize(
        "NFKC", text).replace("\\", "/").strip()
    if not raw or raw.startswith(ABSOLUTE_PATH_PREFIXES) or _CONTROL.search(raw) \
            or _encoded_or_split_secret(raw) \
            or _variant_wrapped_overlay(raw) \
            or _namespace_leet_labelled(raw) \
            or _labelled_pii(raw):
        return None
    parts = []
    for part in raw.split("/"):
        part = _MULTI_SPACE.sub(" ", part)
        if part in EMPTY_OR_DOT_SEGMENTS:
            continue
        if _filler_or_noncharacter(part) or _mixed_homoglyph(part) \
                or _joiner_edge(part) or not _has_substance(part) \
                or unicodedata.category(part[0]).startswith("M") \
                or any(unicodedata.category(ch) in UNASSIGNED_PRIVATE_CATEGORIES
                       for ch in part):
            return None
        if part == ".." or len(part) > _MAX_SEGMENT_CHARS \
                or len(part.encode("utf-8")) > _MAX_SEGMENT_CHARS \
                or _ILLEGAL_SEGMENT.intersection(part):
            return None
        # Windows strips trailing dot/space and cannot create
        # Zs/space-edged or illegal-char names: passing them here
        # only fails mid-extract, leaving a partial install.
        if part[0].isspace() or part[-1].isspace() \
                or part.endswith(".") \
                or any(ch != " " and unicodedata.category(ch) == "Zs"
                       for ch in part):
            return None
        if all(unicodedata.category(ch) in ("Mn", "Me", "Zs")
               for ch in part):
            return None
        stem = part.split(".", 1)[0].rstrip(". ").upper()
        stem = "".join(_SUPERSCRIPT.get(ch, ch) for ch in stem)
        if stem in _RESERVED:
            return None
        parts.append(part)
    if not parts or len(parts) > _MAX_SEGMENTS:
        return None
    return "/".join(parts)


def _judged_sequence(value: Any) -> Optional[list]:
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple):
        return list(value)
    return None


def judged_archive_roots_or_none(
    value: Any, *, allow_empty: bool = False
) -> Optional[Tuple[str, ...]]:
    """Install roots judged as archive relpaths; garbage None.

    A bare string is one root, never split per character.
    """
    if type(allow_empty) is not bool:
        return None
    items = _judged_sequence(value)
    if items is None or (not items and allow_empty is not True) or len(items) > 1024:
        return None
    roots = []
    seen = set()
    for item in items:
        root = archive_relpath_or_none(item)
        if root is None:
            return None
        folded = root.casefold()
        if folded not in seen:
            seen.add(folded)
            roots.append(root)
    return tuple(roots)


def judged_archive_patterns_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Protected patterns: exact bounded text; garbage None.

    A bare string is one pattern, never split per character.
    """
    items = _judged_sequence(value)
    if items is None or len(items) > 1024:
        return None
    patterns = []
    seen = set()
    for item in items:
        pattern = glob_pattern_or_none(item)
        if pattern is None or not pattern.strip() or _CONTROL.search(pattern):
            return None
        if any(ch != " " and unicodedata.category(ch) == "Zs"
               for ch in pattern) or _ENTITY.search(pattern):
            return None
        pattern = _MULTI_SPACE.sub(
            " ", unicodedata.normalize("NFKC", pattern.strip()))
        if _encoded_or_split_secret(pattern) \
                or _variant_wrapped_overlay(pattern) \
                or _namespace_leet_labelled(pattern):
            return None
        if _filler_or_noncharacter(pattern) \
                or _mixed_homoglyph(pattern) \
                or _joiner_edge(pattern) \
                or (pattern not in ("*", "**")
                    and not _has_substance(pattern)):
            return None
        folded = pattern.casefold()
        if folded not in seen:
            seen.add(folded)
            patterns.append(pattern)
    return tuple(patterns)


def judged_archive_cap_or_none(value: Any, ceiling: int) -> Optional[int]:
    """Exact int cap in ``[1, ceiling]``; bool/NaN/garbage None."""
    if type(ceiling) is not int or not 1 <= ceiling <= 2 ** 63 - 1:
        return None
    if type(value) is not int or not 1 <= value <= ceiling:
        return None
    return value


def package_marker_or_none(raw: Any) -> Optional[dict]:
    """Package marker JSON: plain bounded copy, garbage None.

    Duplicate (incl. normalised) keys, non-finite or oversized
    numbers, deep/huge shapes and secret-shaped or sensitive
    keys/values refuse; the returned dict is a judged copy.
    """
    from src.common.session_value import secret_shaped_text

    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None

    def _no_dup(pairs):
        out = {}
        seen = set()
        for key, value in pairs:
            # Leet shadow duplicates (4uthor beside author)
            # are one key identity (archive-f).
            folded = re.sub(
                r"[^a-z0-9]", "",
                "".join(shadow_fold_text(key).split())).translate(
                str.maketrans({"0": "o", "1": "l", "3": "e",
                               "4": "a", "5": "s", "7": "t",
                               "@": "a", "$": "s"}))
            if folded in seen:
                raise ValueError("duplicate marker key")
            seen.add(folded)
            out[key] = value
        return out

    def _no_constant(value):
        raise ValueError("non-finite marker constant")

    try:
        from src.common.json_codec import finite_parse_float
        parsed = json.loads(text, object_pairs_hook=_no_dup,
                            parse_constant=_no_constant, parse_float=finite_parse_float)
    except (ValueError, RecursionError):
        return None
    if type(parsed) is not dict or len(parsed) > 64:
        return None
    budget = [1000]

    def _judged(value, depth):
        budget[0] -= 1
        if budget[0] < 0 or depth > 8:
            return None, False
        if value is None or type(value) is bool:
            return value, True
        if type(value) is int:
            return (value, True) if value.bit_length() <= 63 \
                else (None, False)
        if type(value) is float:
            if not math.isfinite(value) or abs(value) > 1e15:
                return None, False
            return (0.0 if value == 0 else value), True
        if type(value) is str:
            bare_email = bool(_BARE_EMAIL.match(value))
            if len(value) > 4096 or _CONTROL.search(value) \
                    or _filler_or_noncharacter(value) \
                    or (not bare_email and (
                        secret_shaped_text(value)
                        or _encoded_or_split_secret(value)
                        or _variant_wrapped_overlay(value)
                        or _namespace_leet_labelled(value))):
                return None, False
            return unicodedata.normalize("NFC", value), True
        if type(value) is list:
            out = []
            for item in value:
                judged, ok = _judged(item, depth + 1)
                if not ok:
                    return None, False
                out.append(judged)
            return out, True
        if type(value) is dict:
            out = {}
            for key, item in value.items():
                if len(key) > 128 or _CONTROL.search(key) \
                        or _ENTITY.search(key) \
                        or not key[:1].isalnum() \
                        or not key[-1:].isalnum() \
                        or _filler_or_noncharacter(key) \
                        or _mixed_homoglyph(key) \
                        or _joiner_edge(key) \
                        or not _has_substance(key) \
                        or secret_shaped_text(key) \
                        or _encoded_or_split_secret(key) \
                        or _variant_wrapped_overlay(key) \
                        or _namespace_leet_labelled(key):
                    return None, False
                folded_key = shadow_fold_text(key)
                segments = {seg for seg in re.split(
                    r"[^A-Za-z0-9]+", folded_key) if seg}
                squashed = re.sub(r"[^a-z0-9]", "", folded_key)

                def _variants(word):
                    out = {word, word.rstrip("0123456789")}
                    out |= {w[:-1] for w in list(out)
                            if w.endswith("s") and len(w) > 1}
                    return out

                seg_variants = set()
                for seg in segments:
                    seg_variants |= _variants(seg)
                from src.common.privacy_value import (
                    _is_plaintext_field,
                )
                # Synonym/leet sensitive keys delegate the
                # privacy authority; token_count is a count,
                # not a credential (archive-f).
                if _is_plaintext_field(key) or (
                        squashed != "tokencount" and (
                            seg_variants & _SENSITIVE_SEGMENTS
                            or _variants(squashed)
                            & _SENSITIVE_SEGMENTS
                            or _variants(squashed)
                            & _SENSITIVE_SQUASHED
                            or seg_variants & {"authorization",
                                               "dsn",
                                               "mnemonic"})):
                    return None, False
                judged, ok = _judged(item, depth + 1)
                if not ok:
                    return None, False
                out[unicodedata.normalize("NFKC", key)] = judged
            return out, True
        return None, False

    judged, ok = _judged(parsed, 0)
    return judged if ok else None


def package_version_or_none(value: Any) -> Optional[str]:
    """Bounded single-token package version text; garbage None."""
    if type(value) is not str:
        return None
    from src.common.session_value import secret_shaped_text

    text = unicodedata.normalize("NFKC", value).strip()
    if len(text) > 128 or not _VERSION.match(text) \
            or secret_shaped_text(text) \
            or _encoded_or_split_secret(text):
        return None
    for segment in re.split(r"[._+\-]", text):
        if segment.isdigit() and (len(segment) > 10
                                  or (len(segment) > 1
                                      and segment.startswith("0"))):
            return None
    return text
