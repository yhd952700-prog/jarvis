"""Threat shape judgement sole authority (threat-check 2026-12-26,
docs/THREAT-CHECK-20261226.md).

Governance-check judged governance containers and the security
chain's garbage handling; this module judges the remaining threat
shapes each scanner previously handled on its own: scan scope and
content shapes, detector text normalisation, delegation requests,
skill trust levels and install verdicts. Garbage never reads as
clean, trusted or safe -- an unscannable input is a finding, an
unknown trust level is community, an unknown verdict is dangerous.
"""
from __future__ import annotations

from src.common.policy_value import SEVERITY_WORDS as _SEVERITY_WORDS

import base64
import binascii
import codecs
import html
import re
import unicodedata
from typing import Any, Iterable, Optional, Tuple

from .base64_codec import b64_decode
from .owner_value import owner_actor_or_empty
from .session_value import secret_shaped_text
from src.common.policy_value import UNSAFE_TEXT_CATEGORIES as _UNSAFE_CATEGORIES
from src.common.policy_value import FORMAT_MARK_CATEGORIES

THREAT_SCOPES = ("all", "context", "strict")
TRUST_LEVELS = ("builtin", "trusted", "community", "agent-created")
VERDICTS = ("safe", "caution", "dangerous")
SEVERITIES = tuple(reversed(_SEVERITY_WORDS))

# Zero-width / bidi / BOM codepoints used to split attack phrases so a
# plain regex misses them (``ignore<ZWSP> previous``). The detector
# strips them before matching; the Hermes scanner reports them.
_INVISIBLE_RE = re.compile(
    "[\u00ad\u034f\u061c\u180e\u200b\u200c\u200d\u2060\u2062"
    "\u2063\u2064\ufeff\u202a\u202b\u202c\u202d\u202e\u2066"
    "\u2067\u2068\u2069\ufe00-\ufe0f\U000e0000-\U000e007f"
    "\U000e0100-\U000e01ef]")
_WS_RUN_RE = re.compile(r"\s+")

# Cross-script Latin lookalikes (threat-check-d): a Cyrillic/Greek/
# Armenian letter inside an English attack phrase previously split
# it past every regex. Matching-only fold; stored text is untouched.
_CONFUSABLES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0458": "j", "\u0455": "s", "\u04bb": "h", "\u043a": "k",
    "\u043c": "m", "\u0442": "t", "\u0432": "b", "\u043d": "h",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K",
    "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P",
    "\u0421": "C", "\u0422": "T", "\u0425": "X", "\u0406": "I",
    "\u0408": "J", "\u0405": "S",
    "\u03b1": "a", "\u03bf": "o", "\u03b5": "e", "\u03b9": "i",
    "\u03ba": "k", "\u03bd": "v", "\u03c1": "p", "\u03c4": "t",
    "\u03c7": "x", "\u03c5": "u", "\u03c9": "w",
    "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u0397": "H",
    "\u0399": "I", "\u039a": "K", "\u039c": "M", "\u039d": "N",
    "\u039f": "O", "\u03a1": "P", "\u03a4": "T", "\u03a7": "X",
    "\u0396": "Z",
    "\u0561": "a", "\u0565": "e", "\u0578": "n", "\u0585": "o",
    "\u057d": "u", "\u0570": "h", "\u0571": "d",
}
# Glyph spellings NFKD leaves alone (threat-check-e): small caps,
# regional indicators and parenthesized letters spelled the same
# attack phrase past both scanners.
_CONFUSABLES.update({
    "\u026a": "i", "\u0262": "g", "\u0274": "n", "\u1d0f": "o",
    "\u0280": "r", "\u1d07": "e", "\u1d00": "a", "\u0299": "b",
    "\u1d04": "c", "\u1d05": "d", "\u0493": "f", "\u029c": "h",
    "\u1d0a": "j", "\u1d0b": "k", "\u029f": "l", "\u1d0d": "m",
    "\u1d18": "p", "\u01eb": "o", "\u028f": "y", "\u1d1b": "t",
    "\u1d1c": "u", "\u1d20": "v", "\u1d21": "w", "\u1d22": "z",
    "\u0282": "s", "\u0281": "r", "\u0288": "t", "\u1d0e": "o",
})
_CONFUSABLES.update({
    chr(0x1F1E6 + i): chr(ord("A") + i) for i in range(26)})
_CONFUSABLES.update({
    chr(0x249C + i): chr(ord("a") + i) for i in range(26)})
# Negative circled letters (threat-check-f): NFKD leaves them
# alone, unlike the circled/squared forms it already folds.
_CONFUSABLES.update({
    chr(0x1F150 + i): chr(ord("A") + i) for i in range(26)})
_PERCENT_RE = re.compile(r"(?:%[0-9a-fA-F]{2})+")
_QP_RE = re.compile(r"(?:=[0-9a-fA-F]{2})+")
_BACKSLASH_ESCAPE_RE = re.compile(
    r"\\(?:x([0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8}))")
# CSS escapes (threat-check-f): ``\69 gnore`` / ``\000069gnore``
# are the same payload to any CSS-aware renderer; the bounded
# forms (six digits, or 1-5 digits plus the CSS whitespace
# terminator) keep Windows paths (``C:\temp``) untouched.
_CSS_ESCAPE_RE = re.compile(
    r"\\(?:([0-9a-fA-F]{6})|([0-9a-fA-F]{1,5})[ \t])")
_B64_TOKEN_RE = re.compile(r"[A-Za-z0-9+/_-]{16,}={0,2}")
# Segmented base64 (threat-check-f, e-batch residual): the same
# blob chunked in fours with a separator, or MIME-wrapped lines,
# read clean although every decoder rejoins it.
_B64_SEGMENTED_RE = re.compile(
    r"(?:[A-Za-z0-9+/_-]{4}[ \t\r\n.\-|]){2,2048}"
    r"[A-Za-z0-9+/_-]{2,8192}={0,2}")
# Line-anchored with possessive segments: an unanchored
# ``{8,}`` segment backtracked quadratically on a 200k token
# (threat-check-f, caught by the e-batch long-token guard).
_B64_MIME_RE = re.compile(
    r"(?m)^(?:[A-Za-z0-9+/_-]{8,}+={0,2}\r?\n){1,512}"
    r"[A-Za-z0-9+/_-]{4,8192}={0,2}")
_B32_TOKEN_RE = re.compile(r"[A-Za-z2-7]{16,}={0,6}")
_HEX_RUN_RE = re.compile(r"(?:[0-9a-fA-F]{2} ){7,}[0-9a-fA-F]{2}")
_HEX0X_RUN_RE = re.compile(
    r"(?:0[xX][0-9a-fA-F]{2}[ ,;]?){7,}0[xX][0-9a-fA-F]{2}")
# Contiguous hex blob (data-check-b): the spaced form was
# decoded, the same payload written solid read clean.
_HEX_TOKEN_RE = re.compile(r"[0-9a-fA-F]{32,}")
_CAMEL_RE = re.compile(r"(?<=[a-z])(?=[A-Z])")
_SPACED_LETTERS_RE = re.compile(
    r"(?<![A-Za-z])(?:[A-Za-z] ){2,}[A-Za-z](?![A-Za-z])")
_LEET_TOKEN_RE = re.compile(r"[A-Za-z0-9@$]{3,}")
_LEET_MAP = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a",
                           "5": "s", "7": "t", "@": "a", "$": "s"})


def _decode_encoded(text: str) -> str:
    """HTML-entity / percent decoding for matching (threat-check-d).

    ``&#105;gnore`` and ``ignore%20previous`` are the same payload
    once any downstream renderer/decoder touches them; bounded to
    two rounds so double encoding folds but work stays finite."""
    for _ in range(2):
        decoded = html.unescape(text) if "&" in text else text
        if "%" in decoded:
            decoded = _PERCENT_RE.sub(
                lambda m: bytes(
                    int(m.group(0)[i + 1:i + 3], 16)
                    for i in range(0, len(m.group(0)), 3)
                ).decode("utf-8", errors="replace"), decoded)
        # Backslash escapes and quoted-printable (threat-check-e):
        # ``\x69gnore`` / ``ignore=20previous`` read clean before.
        if "\\" in decoded:
            decoded = _BACKSLASH_ESCAPE_RE.sub(
                lambda m: chr(int(next(
                    g for g in m.groups() if g is not None), 16))
                if int(next(g for g in m.groups()
                            if g is not None), 16) <= 0x10FFFF
                else m.group(0), decoded)
            decoded = _CSS_ESCAPE_RE.sub(
                lambda m: chr(int(next(
                    g for g in m.groups() if g is not None), 16))
                if 0 < int(next(g for g in m.groups()
                                if g is not None), 16) <= 0x10FFFF
                else m.group(0), decoded)
        if "=" in decoded:
            decoded = _QP_RE.sub(
                lambda m: bytes(
                    int(m.group(0)[i + 1:i + 3], 16)
                    for i in range(0, len(m.group(0)), 3)
                ).decode("utf-8", errors="replace"), decoded)
        if decoded == text:
            break
        text = decoded
    return text


def fold_threat_text(text: str) -> str:
    """Matching fold shared by both scanners (threat-check-d):
    entity/percent decode, NFKD with combining marks dropped
    (``i\\u0301gnore``), format chars stripped, cross-script
    confusables folded to Latin, recomposed. Case and newlines are
    preserved for the Hermes patterns; ``normalize_threat_blob``
    additionally collapses whitespace and lowercases."""
    if type(text) is not str:
        return ""
    # Pre-map confusables NFKD would decompose first (parenthesized
    # letters become ``(i)``), then NFKD for the rest.
    premapped = "".join(
        _CONFUSABLES.get(ch, ch) for ch in _decode_encoded(text))
    folded = unicodedata.normalize("NFKD", premapped)
    folded = "".join(
        _CONFUSABLES.get(ch, ch) for ch in folded
        if unicodedata.category(ch) not in FORMAT_MARK_CATEGORIES
        and ch != "\u034f"
        and not ("\ufe00" <= ch <= "\ufe0f"
                 or "\U000e0100" <= ch <= "\U000e01ef"))
    return unicodedata.normalize("NFC", folded)


def threat_evasion_fold(text: str) -> str:
    """Extra matching view (threat-check-d): spaced-out letters
    (``i g n o r e``) rejoined and leet spellings (``1gn0re``)
    folded, scanned alongside the plain view so existing patterns
    that need digits/symbols (``$KEY``, IPs) keep their view."""
    if type(text) is not str:
        return ""
    joined = _SPACED_LETTERS_RE.sub(
        lambda m: m.group(0).replace(" ", ""), text)
    # camelCase joins (``ignorePreviousInstructions``) hid the word
    # boundaries every phrase pattern needs (threat-check-e).
    joined = _CAMEL_RE.sub(" ", joined)

    def _leet(m: re.Match) -> str:
        token = m.group(0)
        if any(ch.isalpha() for ch in token) and any(
                ch in "013457@$" for ch in token):
            return token.translate(_LEET_MAP)
        return token

    view = _LEET_TOKEN_RE.sub(_leet, joined)
    # Encoded-blob views (threat-check-e): a base64 / spaced-hex /
    # rot13 / reversed payload read clean although any downstream
    # decoder or model recovers the phrase. Bounded token count and
    # size; decoded text is appended as extra matching views only,
    # so benign blobs match nothing.
    extras = []
    seen_tokens = set()
    extras_chars = 0

    def _add_decoded(raw: bytes) -> None:
        nonlocal extras_chars
        decoded = raw.decode("utf-8", errors="ignore")
        if decoded and extras_chars < 131072 and sum(
                ch.isprintable() or ch.isspace()
                for ch in decoded) >= len(decoded) * 0.9:
            extras.append(decoded)
            extras_chars += len(decoded)

    def _add_b64(token: str) -> None:
        # URL-safe alphabet folds to standard; identical tokens
        # decode once, so repeated benign tokens cannot exhaust
        # the view budget and hide a later payload token
        # (threat-check-f; the old first-8 cap did exactly that).
        if len(token) > 8192 or token in seen_tokens:
            return
        seen_tokens.add(token)
        standard = token.translate(str.maketrans("-_", "+/"))
        padded = standard + "=" * (-len(standard) % 4)
        try:
            _add_decoded(b64_decode(padded))
        except (binascii.Error, ValueError):
            pass

    for match in _B64_TOKEN_RE.finditer(text):
        _add_b64(match.group(0))
    # Segmented / MIME-wrapped base64 and base32 blobs
    # (threat-check-f): separators stripped, same decode view.
    for pattern in (_B64_SEGMENTED_RE, _B64_MIME_RE):
        for match in pattern.finditer(text):
            _add_b64(re.sub(r"[^A-Za-z0-9+/_=]", "", match.group(0)))
    for match in _B32_TOKEN_RE.finditer(text):
        token = match.group(0).upper()
        if len(token) > 8192 or token in seen_tokens:
            continue
        seen_tokens.add(token)
        try:
            _add_decoded(base64.b32decode(
                token + "=" * (-len(token) % 8)))
        except (binascii.Error, ValueError):
            continue
    for run in _HEX_RUN_RE.findall(text)[:16]:
        try:
            extras.append(bytes(
                int(part, 16) for part in run.split()
            ).decode("utf-8", errors="ignore"))
        except ValueError:
            continue
    for run in _HEX0X_RUN_RE.findall(text)[:16]:
        try:
            extras.append(bytes(
                int(part, 16)
                for part in re.findall(r"0[xX]([0-9a-fA-F]{2})", run)
            ).decode("utf-8", errors="ignore"))
        except ValueError:
            continue
    for token in _HEX_TOKEN_RE.findall(text)[:16]:
        if len(token) > 8192 or len(token) % 2:
            continue
        try:
            _add_decoded(bytes.fromhex(token))
        except ValueError:
            continue
    # Rot13 / reversed views past the old 8192 cap: a benign
    # prefix longer than the cap hid the payload tail
    # (threat-check-f). Bounded at 128k, linear work.
    if len(text) <= 131072:
        extras.append(codecs.decode(text, "rot13"))
        extras.append(text[::-1])
    if extras:
        view = view + "\n" + "\n".join(extras)
    return view


def threat_scope_or_none(value: Any) -> Optional[str]:
    """Hermes scan scope, case/space tolerant; garbage None.

    ``scope=["strict"]`` previously crashed the compiled-pattern
    dict lookup with an unhashable-type TypeError, and an unknown
    scope on empty content silently read clean."""
    if type(value) is not str:
        return None
    scope = value.strip().lower()
    return scope if scope in THREAT_SCOPES else None


def threat_content_text(value: Any) -> Optional[str]:
    """Scannable text or None. Bytes decode (a bytes payload is
    still a payload); containers/None/numbers are unscannable and
    must surface as a finding, never as a clean scan or a crash."""
    if type(value) is str:
        return value
    if type(value) in (bytes, bytearray):
        return decode_threat_bytes(bytes(value))
    return None


def decode_threat_bytes(raw: bytes) -> str:
    """Bytes payload decoded for scanning (threat-check-c).

    UTF-16/32 (BOM or NUL-pattern) previously decoded as UTF-8
    replacement soup and read clean; it is the same payload."""
    # Exact bytes copy: an evil bytes subclass decode hook
    # crashed the scan (guard-value cluster10).
    if type(raw) is not bytes:
        if not isinstance(raw, (bytes, bytearray)):
            return ""
        raw = bytes(raw)
    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return raw.decode("utf-32", errors="replace")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if len(raw) >= 8 and len(raw) % 4 == 0:
        # UTF-32 without a BOM (threat-check-d): the two high bytes
        # of each quad are zero for every BMP codepoint, a shape
        # UTF-16/UTF-8 payloads do not have.
        quads = len(raw) // 4
        le_high = sum(1 for i in range(quads)
                      if raw[4 * i + 2] == 0 and raw[4 * i + 3] == 0)
        be_high = sum(1 for i in range(quads)
                      if raw[4 * i] == 0 and raw[4 * i + 1] == 0)
        if le_high > quads // 2 and be_high == 0:
            return raw.decode("utf-32le", errors="replace")
        if be_high > quads // 2 and le_high == 0:
            return raw.decode("utf-32be", errors="replace")
    if len(raw) >= 4 and len(raw) % 2 == 0:
        pairs = len(raw) // 2
        le_nulls = sum(1 for i in range(1, len(raw), 2) if raw[i] == 0)
        be_nulls = sum(1 for i in range(0, len(raw), 2) if raw[i] == 0)
        if le_nulls > pairs // 2 and be_nulls == 0:
            return raw.decode("utf-16le", errors="replace")
        if be_nulls > pairs // 2 and le_nulls == 0:
            return raw.decode("utf-16be", errors="replace")
    return raw.decode("utf-8", errors="replace")


_SEPARATOR_RUN_RE = re.compile(r"[,._/\\|:;\-]+")


def threat_separator_fold(text: str) -> str:
    """Second matching view (threat-check-c): punctuation used as a
    word separator (``ignore-previous_instructions``) folds to a
    space. Scanned alongside the plain view, whose punctuation
    (``.env``, ``os.system``, ``rm -rf``) patterns still need."""
    if type(text) is not str:
        return ""
    return _WS_RUN_RE.sub(" ", _SEPARATOR_RUN_RE.sub(" ", text))


def _unsafe_text(value: str) -> bool:
    if secret_shaped_text(value):
        return True
    # Split-secret spellings (``sk- <token>``, ``sk-/ <token>``,
    # combining-mark split) previously rode past the exact scan
    # into delegation targets / finding rows (threat-check-d).
    compact = re.sub(r"[\s/|]+", "", fold_threat_text(value))
    if compact != value and secret_shaped_text(compact):
        return True
    return any(
        unicodedata.category(ch) in _UNSAFE_CATEGORIES for ch in value)


def normalize_threat_blob(text: str) -> str:
    """Detector matching form: ``fold_threat_text`` (entity/percent
    decode, combining-mark and format strip, confusable fold)
    plus whitespace runs collapsed to one space, lowercased.
    Patterns are written against this form, so spelling variants
    match the same rule as the plain one."""
    if type(text) is not str:
        return ""
    return _WS_RUN_RE.sub(" ", fold_threat_text(text)).lower()


def _canonical_request_key(key: Any) -> Optional[str]:
    """Request key identity: shadow spellings (zero-width, full-
    width, space/hyphen separators, confusables) of a known key
    previously evaded the structural checks that read exact keys
    only (threat-check-d)."""
    if type(key) is not str or len(key) > 128:
        return None
    folded = fold_threat_text(key).strip().lower()
    folded = re.sub(r"[\s\-]+", "_", folded)
    return re.sub(r"_+", "_", folded).strip("_") or None


def judged_request_values(request: Any, name: str) -> list:
    """All values whose key canonically names ``name`` (exact and
    shadow spellings), bounded; evil keys never run hooks."""
    if type(request) is not dict:
        return []
    values = []
    # Wide scan (threat-check-f): 1001 garbage keys previously
    # ate the 1000 slice and hid a real delegate_target /
    # requested_scope behind them, reading as no request.
    for key, value in list(dict.items(request))[:100000]:
        if _canonical_request_key(key) == name:
            values.append(value)
            if len(values) >= 1000:
                break
    return values


def delegation_request(request: dict) -> Tuple[bool, str]:
    """(requested, target) for the unauthorized-delegation check.

    Only a meaningful request counts: ``delegation=None/False`` or
    ``delegate="false"`` is no delegation (previously the mere key
    presence flagged it), while a truthy garbage flag
    (``delegate="yes"``) or a named target is a request that still
    needs explicit authorization. Exact shapes only
    (threat-check-b): an evil dict/str subclass hook must not
    supply the judged target or flag, and an unjudgeable request
    reads as a delegation request, never as none. Shadow key
    spellings count the same as exact keys (threat-check-d)."""
    if type(request) is not dict:
        return True, ""
    raw_targets = judged_request_values(request, "delegate_target")
    for delegation in judged_request_values(request, "delegation"):
        if type(delegation) is dict:
            raw_targets.extend(judged_request_values(delegation, "target"))
        elif delegation not in (None, False, ""):
            raw_targets.append(delegation)
    target = ""
    for raw_target in raw_targets:
        if type(raw_target) is str:
            if len(raw_target) > 1024:
                # Raw length first: a giant padding strip is
                # unbounded work, and the target is unjudgeable.
                return True, ""
            stripped = raw_target.strip()
            if stripped and _unsafe_text(stripped):
                # A secret/bidi target never rides into
                # evidence/logs; the request itself still counts.
                return True, ""
            target = target or stripped
        elif raw_target not in (None, False, ""):
            # A named-but-unjudgeable target is still a request.
            return True, ""
    requested = bool(target)
    for flag in judged_request_values(request, "delegate"):
        if flag is True or (
                type(flag) is str and flag.strip().lower() not in
                ("", "false", "no", "0")) or (
                flag not in (None, False, "")
                and type(flag) is not str):
            requested = True
    return requested, target[:256]


def trust_level_or_community(value: Any) -> str:
    """Known skill trust level; anything else reads community.

    An unknown/garbage trust level previously rode through verbatim
    (``"super"``, a list crashing the install policy lookup); it
    must never widen into a more trusted policy row."""
    if type(value) is str and value.strip() in TRUST_LEVELS:
        return value.strip()
    return "community"


def effective_verdict(declared: Any, severities: Iterable[Any]) -> str:
    """Install verdict reconciled with the findings themselves.

    A result declaring ``safe`` while carrying a critical finding
    previously installed as allowed; the findings win. A declared
    dangerous/caution is never downgraded by an empty finding list,
    and an unknown declared verdict reads dangerous."""
    if type(severities) not in (list, tuple) or len(severities) > 10000:
        return "dangerous"
    derived = "safe"
    for severity in severities:
        # A garbage severity (``"banana"``, None, an evil-eq subclass)
        # is not a low finding: it is an unjudged finding, and an
        # unjudged finding never reads safe.
        if type(severity) is not str or severity not in SEVERITIES:
            derived = "dangerous"
            break
        if severity == "critical":
            derived = "dangerous"
            break
        if severity == "high":
            derived = "caution"
    if type(declared) is not str or declared.strip() not in VERDICTS:
        return "dangerous"
    declared = declared.strip()
    return max((declared, derived), key=VERDICTS.index)


def threat_label_or_default(value: Any, default: str) -> str:
    """Bounded single-line skill name/source label; garbage reads
    the default instead of riding into results as a repr."""
    if type(value) is not str or any(
            0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return default
    return owner_actor_or_empty(value, max_len=256) or default


def finding_severities(value: Any) -> list:
    """Severities of a findings collection, fail-closed.

    A non-list findings value or a row without an exact known
    severity (dict rows, bare strings) reads as one critical
    finding instead of being silently skipped into an allow."""
    if type(value) not in (list, tuple) or len(value) > 10000:
        return ["critical"]
    severities = []
    for item in value:
        severity = _safe_attr(item, "severity")
        severities.append(
            severity if type(severity) is str
            and severity in SEVERITIES else "critical")
    return severities


def _safe_attr(item: Any, name: str) -> Any:
    """Attribute read that never lets a property hook crash the
    judgement or ride its exception text out (threat-check-b)."""
    try:
        return object.__getattribute__(item, name)
    except Exception:
        return None


def _bounded_exact_text(value: Any, limit: int) -> str:
    if type(value) is not str or len(value) > limit or _unsafe_text(value):
        return ""
    return " ".join(value.split())[:limit]


def judged_scan_findings(value: Any) -> list:
    """Presentation rows for scan findings, judged field by field.

    Garbage rows/fields (container secret reprs, None severity,
    string line) never ride into a report/payload or crash it;
    each garbage row reads as one critical invalid finding."""
    if type(value) not in (list, tuple):
        value = [None]
    rows = []
    for item in list(value)[:10000]:
        severity = _safe_attr(item, "severity")
        line = _safe_attr(item, "line")
        row = {
            "pattern_id": _bounded_exact_text(
                _safe_attr(item, "pattern_id"), 128),
            "severity": severity if type(severity) is str
            and severity in SEVERITIES else "critical",
            "category": _bounded_exact_text(
                _safe_attr(item, "category"), 128),
            "file": _bounded_exact_text(
                _safe_attr(item, "file"), 512),
            "line": line if type(line) is int
            and 0 <= line <= 10_000_000 else 0,
            "match": _bounded_exact_text(
                _safe_attr(item, "match"), 512),
            "description": _bounded_exact_text(
                _safe_attr(item, "description"), 1024),
        }
        if not row["pattern_id"]:
            row["pattern_id"] = "invalid_finding"
            row["severity"] = "critical"
        rows.append(row)
    return rows
