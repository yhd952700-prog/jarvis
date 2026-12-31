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

from src.common.policy_value import HTTP_SCHEMES

import base64
import binascii
import re
from typing import Any, Optional

from .base64_codec import b64_decode_urlsafe
from src.common.policy_value import exact_text_within_cap as _exact_text_within_cap
from src.common.policy_value import SMALL_SEGMENT_WIDTHS
_plain = _exact_text_within_cap  # sole authority: policy_value.exact_text_within_cap (ci-other-cluster-a20)

# RFC 7636 section 4.1: 43-128 chars, unreserved set.
_VERIFIER_RE = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")
# S256 challenge: base64url(SHA-256) = 43 chars, no padding; the
# final char encodes 4 bits (low 2 zero): A/E/I/M/Q/U/Y/c/g/k/o/s/w/0/4/8.
_CHALLENGE_RE = re.compile(r"^[A-Za-z0-9\-_]{42}[AEIMQUYcgkosw048]$")


# pkce-check-d: a predictable verifier voids PKCE -- anyone
# who sees the challenge can guess "a"*43 / "ab"*22 / a repeated
# password and redeem an intercepted code. Generated verifiers
# (86 random chars, ~49 distinct) and the RFC vector (34
# distinct) sit far above this floor; mint (TS core facts) and
# exchange/pending (here) judge the same strength.
MIN_VERIFIER_DISTINCT = 16
# pkce-check-e: long-period repeats (period 17-64, identical
# halves) are as guessable as the small periods pkce-check-d
# refused. pkce-check-h: a truncated repeat (period > len/2
# with a long exact overlap, e.g. a 51-char block plus its
# first 35 chars again) is the same structure; the overlap
# floor keeps a random verifier from ever tripping it.
MIN_TRUNCATED_OVERLAP = 12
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


def _seq_run(text: str) -> int:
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


# pkce-check-h: counting blocks (hex/base36/base62 pairs or
# triples 00 01 02 ... / 000 001 002 ...) carry many distinct
# chars and no adjacent run, yet are trivially guessed.
_COUNT_ALPHABETS = (
    "0123456789abcdef",
    "0123456789ABCDEF",
    "0123456789abcdefghijklmnopqrstuvwxyz",
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "0123456789abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    "0123456789-_",
)
_COUNT_INDEX = [{ch: i for i, ch in enumerate(alpha)}
                for alpha in _COUNT_ALPHABETS]


def _counting_blocks(text: str) -> bool:
    for width in SMALL_SEGMENT_WIDTHS:
        for offset in range(width):
            chunks = [text[i:i + width] for i in
                      range(offset, len(text) - width + 1, width)]
            if len(chunks) < 8:
                continue
            for index in _COUNT_INDEX:
                values = []
                for chunk in chunks:
                    value = 0
                    for ch in chunk:
                        digit = index.get(ch)
                        if digit is None:
                            break
                        value = value * len(index) + digit
                    else:
                        values.append(value)
                        continue
                    break
                if len(values) < 8:
                    continue
                run = 1
                step = 0
                for prev, cur in zip(values, values[1:]):
                    delta = cur - prev
                    # pkce-check-i: any constant nonzero step
                    # (00 03 06 ... / 00 0a 14 ...) is the same
                    # counting structure as step 1/2.
                    if delta and delta == step:
                        run += 1
                    elif delta:
                        run, step = 2, delta
                    else:
                        run, step = 1, 0
                    if run >= 8:
                        return True
    return False


# pkce-check-i: a long repeated substring (a phrase repeated
# with a digit tail, a block pasted twice) is guessable however
# varied the rest looks; a random verifier/challenge repeating
# a 12-mer is negligible-probability.
_REPEAT_SUBSTRING = 12


def _repeated_substring(text: str) -> bool:
    seen = set()
    for i in range(len(text) - _REPEAT_SUBSTRING + 1):
        chunk = text[i:i + _REPEAT_SUBSTRING]
        if chunk in seen:
            return True
        seen.add(chunk)
    return False


def _decoded_predictable(raw: bytes) -> bool:
    if len(raw) < 24:
        return False
    # Sequential / constant-step bytes (base64url of 0..63).
    run = 1
    step = 0
    for prev, cur in zip(raw, raw[1:]):
        delta = cur - prev
        if delta and delta == step:
            run += 1
        elif delta:
            run, step = 2, delta
        else:
            run, step = 1, 0
        if run >= 16:
            return True
    # An English phrase under the encoding: all printable with
    # word spaces. Random bytes are never all-printable at
    # this length, and a genuine digest/verifier decodes to
    # random bytes.
    if all(32 <= byte < 127 for byte in raw) \
            and raw.count(32) >= 2:
        return True
    return False


def _encoded_predictable(text: str) -> bool:
    """base64url/hex of sequential bytes or a phrase (pkce-i)."""
    if re.fullmatch(r"[0-9a-fA-F]+", text) and len(text) % 2 == 0:
        try:
            if _decoded_predictable(binascii.unhexlify(text)):
                return True
        except (binascii.Error, ValueError):
            pass
    if re.fullmatch(r"[A-Za-z0-9\-_]+", text) \
            and len(text) % 4 != 1:
        try:
            raw = b64_decode_urlsafe(text)
        except (binascii.Error, ValueError):
            return False
        # Only a canonical encoding counts: re-encoding must
        # reproduce the text, so arbitrary verifier strings
        # that merely decode somewhere are not judged here.
        if base64.urlsafe_b64encode(raw).decode().rstrip("=") \
                == text:
            return _decoded_predictable(raw)
    return False


def _predictable_run(text: str) -> int:
    """Longest predictable structure, or len(text) if mirrored.

    pkce-check-h: interleaved alphabets (aAbBcC...), paired or
    tripled letters (aabbcc.../aaabbb...) and stride-3
    alphabets hide the sequential run in a stride subsequence;
    counting blocks and weak-word repeats (password0
    password1..., judged by the token placeholder authority,
    no second weak-word table here) hide it entirely.
    """
    half = len(text) // 2
    if text == text[::-1] or (
            len(text) % 2 == 0
            and text[half:] == text[:half][::-1]):
        return len(text)
    from src.common.token_value import _placeholder_secret

    if _placeholder_secret(text) or _counting_blocks(text) \
            or _repeated_substring(text) \
            or _encoded_predictable(text):
        return len(text)
    best = _seq_run(text)
    # pkce-check-i: stride 5..12 interleavings hide the run in
    # a shorter subsequence; 8 sequential steps there never
    # occur in a random verifier/challenge.
    for stride in range(2, 13):
        floor = 10 if stride <= 4 else 8
        for offset in range(stride):
            sub_run = _seq_run(text[offset::stride])
            if sub_run >= floor:
                best = max(best, min(len(text), sub_run * stride))
    return best


def verifier_strength_facts(text: str) -> tuple:
    """(distinct, smallest repeated period or 0, predictable run).

    Typed facts for the TS mint core; the verifier itself never
    crosses IPC. Caller guarantees bounded exact str.
    """
    if not isinstance(text, str):
        return 0, 0, MAX_PREDICTABLE_RUN
    text = str.__str__(text)
    distinct = len(set(text))
    period = 0
    for cand in range(1, len(text)):
        if 2 * cand > len(text) and \
                len(text) - cand < MIN_TRUNCATED_OVERLAP:
            break
        if text[cand:] == text[:len(text) - cand]:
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
            text, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        return None
    if parsed.has_userinfo or parsed.has_fragment:
        return None
    if parsed.scheme == "http" and not is_loopback_host(parsed.host):
        return None
    return text
