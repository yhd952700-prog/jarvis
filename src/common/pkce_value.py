"""PKCE shape judgement sole authority (pkce-check 20261226).

RFC 7636 shapes at the point a wrong reading does harm: a
garbage or plain-verifier ``code_challenge`` riding into an
authorization URL (the verifier itself in the URL voids PKCE),
or a malformed verifier reaching the token endpoint. The S256
computation authority stays ``src/common/pkce`` (Authlib) and
the verifier-shape TS core (``pkce.verifier``) is not redone;
this module judges the wire shapes callers present.
"""
from __future__ import annotations

import re
from typing import Any, Optional

# RFC 7636 section 4.1: 43-128 chars, unreserved set.
_VERIFIER_RE = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")
# S256 challenge: base64url(SHA-256) = 43 chars, no padding; the
# final char encodes 4 bits (low 2 zero): A/E/I/M/Q/U/Y/c/g/k/o/s/w/0/4/8.
_CHALLENGE_RE = re.compile(r"^[A-Za-z0-9\-_]{42}[AEIMQUYcgkosw048]$")


def _plain(value: Any, high: int) -> Optional[str]:
    # pkce-check-b: exact type only -- a subclass encode()/
    # startswith() lie must never ride; length judged before
    # any copy/regex so a giant string is refused O(1).
    if type(value) is not str or len(value) > high:
        return None
    return value


# pkce-check-d: a predictable verifier voids PKCE -- anyone
# who sees the challenge can guess "a"*43 / "ab"*22 / a repeated
# password and redeem an intercepted code. Generated verifiers
# (86 random chars, ~49 distinct) and the RFC vector (34
# distinct) sit far above this floor; mint (TS core facts) and
# exchange/pending (here) judge the same strength.
MIN_VERIFIER_DISTINCT = 16
# pkce-check-e: long-period repeats (period 17-64, identical
# halves) are as guessable as the small periods pkce-check-d
# refused; a period only counts when the block repeats at
# least twice, so a random verifier is never refused for a
# coincidental tail match.
MAX_WEAK_PERIOD = 64
# pkce-check-e: sequential/keyboard runs are guessable however
# many distinct chars they carry. A random verifier's longest
# such run is a handful of chars; 12 never occurs by chance.
MAX_PREDICTABLE_RUN = 12

_RUN_ALPHABETS = (
    "abcdefghijklmnopqrstuvwxyz",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "0123456789",
    "qwertyuiopasdfghjklzxcvbnm",
    "QWERTYUIOPASDFGHJKLZXCVBNM",
)
_RUN_INDEX = [{ch: i for i, ch in enumerate(alpha)}
              for alpha in _RUN_ALPHABETS]


def _predictable_run(text: str) -> int:
    """Longest sequential/keyboard run, or len(text) if mirrored."""
    half = len(text) // 2
    if text == text[::-1] or (
            len(text) % 2 == 0
            and text[half:] == text[:half][::-1]):
        return len(text)
    best = 1
    for index in _RUN_INDEX:
        run = 1
        step = 0
        for prev, cur in zip(text, text[1:]):
            a, b = index.get(prev), index.get(cur)
            delta = b - a if a is not None and b is not None else 0
            if delta in (1, -1, 2, -2) and delta == step:
                run += 1
            elif delta in (1, -1, 2, -2):
                run, step = 2, delta
            else:
                run, step = 1, 0
            best = max(best, run)
    return best


def verifier_strength_facts(text: str) -> tuple:
    """(distinct, smallest repeated period or 0, predictable run).

    Typed facts for the TS mint core; the verifier itself never
    crosses IPC. Caller guarantees bounded exact str.
    """
    distinct = len(set(text))
    period = 0
    for cand in range(1, MAX_WEAK_PERIOD + 1):
        if 2 * cand > len(text):
            break
        if all(text[i] == text[i % cand]
               for i in range(cand, len(text))):
            period = cand
            break
    return distinct, period, _predictable_run(text)


def _strong_enough(text: str) -> bool:
    distinct, period, run = verifier_strength_facts(text)
    return distinct >= MIN_VERIFIER_DISTINCT and not period \
        and run < MAX_PREDICTABLE_RUN


def verifier_or_none(value: Any) -> Optional[str]:
    """code_verifier wire shape or None (containers never ride)."""
    text = _plain(value, 128)
    if text is None or not _VERIFIER_RE.fullmatch(text):
        return None
    if not _strong_enough(text):
        return None
    return text


def challenge_or_none(value: Any) -> Optional[str]:
    """S256 code_challenge wire shape or None.

    A plain verifier (43-128 unreserved, usually 86) or garbage
    is refused: only a real base64url SHA-256 digest shape may
    enter an authorization URL labelled S256.
    """
    text = _plain(value, 43)
    if text is None or not _CHALLENGE_RE.fullmatch(text):
        return None
    # pkce-check-e: a predictable challenge shape (A*43,
    # sequential) is not a real digest; a genuine S256 digest
    # is random-looking and never trips the strength floor.
    if not _strong_enough(text):
        return None
    return text


def method_or_none(value: Any) -> Optional[str]:
    """code_challenge_method: S256 only, never plain downgrade."""
    return "S256" if _plain(value, 4) == "S256" else None


_METHOD_TOKEN_RE = re.compile(r"^[A-Za-z0-9._~-]{1,64}$")


def declared_s256_or_none(value: Any) -> Optional[bool]:
    """Discovery code_challenge_methods_supported -> S256 declared?

    pkce-check-c: exact tokens only -- a fullwidth/shadow
    spelling canonicalized by generic label judgement
    fabricated pkce_s256=True for a plain-only issuer.
    Malformed declarations read None (caller refuses).
    """
    if type(value) is not list or len(value) > 128:
        return None
    declared = False
    for item in value:
        text = _plain(item, 64)
        if text is None or not _METHOD_TOKEN_RE.fullmatch(text):
            return None
        if text == "S256":
            declared = True
    return declared


def authorize_redirect_or_none(value: Any) -> Optional[str]:
    """Authorize-flow redirect_uri: exact http(s) URL text.

    Delegates endpoint judgement (bounded, no control/space,
    no secret-shaped query/fragment) to oauth_value; only
    http/https schemes may ride an authorization URL -- a
    javascript:/container/secret redirect never does.
    pkce-check-d: same policy as the model-hub face -- https,
    or http only to a loopback host; plaintext http to a
    public/private host sends the code in clear, and a
    fragment redirect_uri (RFC 6749 forbids it) confuses
    where the code lands. Userinfo never rides.
    """
    from src.common.loopback import is_loopback_host
    from src.common.oauth_value import endpoint_text_or_none
    from src.common.url_parse import UrlParseError, parse_absolute_url

    text = endpoint_text_or_none(value)
    if text is None:
        return None
    try:
        parsed = parse_absolute_url(
            text, allowed_schemes=("https", "http"))
    except UrlParseError:
        return None
    if parsed.has_userinfo or parsed.has_fragment:
        return None
    if parsed.scheme == "http" and not is_loopback_host(parsed.host):
        return None
    return text
