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


def verifier_or_none(value: Any) -> Optional[str]:
    """code_verifier wire shape or None (containers never ride)."""
    text = _plain(value, 128)
    if text is None or not _VERIFIER_RE.fullmatch(text):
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
    return text


def method_or_none(value: Any) -> Optional[str]:
    """code_challenge_method: S256 only, never plain downgrade."""
    return "S256" if _plain(value, 4) == "S256" else None


def authorize_redirect_or_none(value: Any) -> Optional[str]:
    """Authorize-flow redirect_uri: exact http(s) URL text.

    Delegates endpoint judgement (bounded, no control/space,
    no secret-shaped query/fragment) to oauth_value; only
    http/https schemes may ride an authorization URL -- a
    javascript:/container/secret redirect never does.
    """
    from src.common.oauth_value import endpoint_text_or_none

    text = endpoint_text_or_none(value)
    if text is None or not text.startswith(("http://", "https://")):
        return None
    return text
