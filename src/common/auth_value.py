"""Auth shape judgement: sole authority for JwtManager / auth events /
password-authenticator residual surfaces (auth check 2026-12-27).

Delegates principal/params/epoch judgement to session_value /
principal_names; never str()-ifies containers (repr, secrets) into
tokens, audit events or results.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List, Optional

from src.common.session_value import (
    secret_shaped_text, session_epoch_or_none, session_label_or_none,
    session_params_or_none, session_principal_or_none, session_text_clean)

ALGORITHMS = frozenset({
    "HS256", "HS384", "HS512", "RS256", "RS384", "RS512",
    "ES256", "ES384", "ES512", "PS256", "PS384", "PS512", "EdDSA"})
RESERVED_CLAIMS = frozenset({
    "sub", "iat", "exp", "nbf", "jti", "iss", "aud", "type", "scopes"})
TOKEN_TYPES = frozenset({"access", "refresh", "api_key", "reset",
                         "verification"})
_SECRET_KEY_RE = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|private[_-]?key|"
    r"credential)", re.IGNORECASE)
_EVENT_TYPE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-]*$")


def auth_principal_or_none(value: Any) -> Optional[str]:
    return session_principal_or_none(value)


def auth_secret_or_none(value: Any) -> Optional[str]:
    # Exact str only: a subclass strip()/__len__ hook previously
    # read a blank/oversized secret as judged (auth-check-c).
    if type(value) is not str or len(value) > 8192 or not value.strip():
        return None
    return value


HS_ALGORITHMS = frozenset({"HS256", "HS384", "HS512"})


def auth_hs_secret_or_none(value: Any,
                           algorithm: Any) -> Optional[bytes]:
    """JwtManager secret: HS-only, judged by token_value.

    RS/ES/EdDSA algorithms with a plain string secret previously
    constructed fine and crashed at mint; short/repeated secrets
    minted guessable tokens (jwt-check-b).
    """
    if type(algorithm) is not str or algorithm not in HS_ALGORITHMS:
        return None
    from src.common.token_value import hs_secret_or_raise
    try:
        return hs_secret_or_raise(value, algorithm)
    except ValueError:
        return None


def auth_algorithm_or_none(value: Any) -> Optional[str]:
    # Exact str only: an evil-eq "none" previously matched the
    # allowlist by __eq__/__hash__ and rode as the algorithm.
    return value if type(value) is str and value in ALGORITHMS else None


def _judged_cap(cap: Any) -> Optional[int]:
    return cap if type(cap) is int and 0 <= cap <= 366 * 86400 else None


def auth_ttl_or_none(value: Any, cap: int) -> Optional[float]:
    """Bounded ttl; small negative stays (already-expired tokens)."""
    judged_cap = _judged_cap(cap)
    if judged_cap is None or type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    if value < -86400 or value > judged_cap:
        return None
    return float(value)


def auth_issuer_or_none(value: Any) -> Optional[str]:
    label = session_label_or_none(value, 128)
    return label or None


def auth_scopes_or_none(value: Any) -> Optional[List[str]]:
    if value is None:
        return []
    # Exact container only: an evil list __iter__ fabricated an
    # "admin" scope from an empty list (auth-check-c).
    if type(value) not in (list, tuple) or len(value) > 64:
        return None
    out = []
    for item in value:
        label = session_label_or_none(item, 128)
        if not label:
            return None
        out.append(label)
    return out


def _drop_secret_keys(value: Any) -> Any:
    # Nested secret-named keys rode verbatim when only the top
    # level was filtered (session-check-f).
    if type(value) is dict:
        return {k: _drop_secret_keys(v) for k, v in value.items()
                if not _SECRET_KEY_RE.search(k)}
    if type(value) is list:
        return [_drop_secret_keys(v) for v in value]
    if type(value) is tuple:
        return tuple(_drop_secret_keys(v) for v in value)
    return value


def auth_metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Bounded JSON-native metadata, secret-named keys dropped
    at any depth."""
    params = session_params_or_none(value)
    if params is None:
        return None
    return _drop_secret_keys(params)


def auth_claims_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Extra claims: reserved/secret keys dropped, size bounded."""
    if value is None:
        return {}
    claims = auth_metadata_or_none(value)
    if claims is None:
        return None
    claims = {k: v for k, v in claims.items()
              if k.lower() not in RESERVED_CLAIMS}
    try:
        if len(json.dumps(claims)) > 8192:
            return None
    except (TypeError, ValueError):
        return None
    return claims


def auth_token_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value or len(value) > 16384:
        return None
    return value if all(33 <= ord(c) <= 126 for c in value) else None


def judged_payload_or_none(payload: Any) -> Optional[Dict[str, Any]]:
    """Verified-token payload shape; garbage reads invalid.

    Exact dict/str only (an evil dict get() fabricated a payload
    and then crashed on the missing key; an evil-eq type rode as
    refresh).  Extra claims are cleaned like minted claims, so
    secret-named/secret-shaped extras never ride out of verify.
    """
    if type(payload) is not dict or len(payload) > 64:
        return None
    sub = auth_principal_or_none(dict.get(payload, "sub"))
    if sub is None:
        return None
    token_type = dict.get(payload, "type")
    if type(token_type) is not str or token_type not in TOKEN_TYPES:
        return None
    out: Dict[str, Any] = {"sub": sub, "type": token_type}
    jti = dict.get(payload, "jti")
    if jti is not None:
        if type(jti) is not str or session_label_or_none(jti, 256) != jti:
            return None
        out["jti"] = jti
    if "scopes" in payload:
        scopes = auth_scopes_or_none(payload["scopes"])
        if scopes is None:
            return None
        out["scopes"] = scopes
    for name in ("exp", "iat", "nbf"):
        if name in payload:
            if session_epoch_or_none(payload[name]) is None:
                return None
            out[name] = payload[name]
    if "iss" in payload:
        iss = auth_issuer_or_none(payload["iss"])
        if not iss:
            return None
        out["iss"] = iss
    if "aud" in payload:
        aud = payload["aud"]
        if type(aud) is str:
            label = session_label_or_none(aud, 256)
            if not label:
                return None
            out["aud"] = label
        elif type(aud) in (list, tuple) and 0 < len(aud) <= 32:
            labels = [session_label_or_none(item, 256) for item in aud]
            if not all(labels):
                return None
            out["aud"] = labels
        else:
            return None
    extras = {k: v for k, v in payload.items()
              if type(k) is str and k.lower() not in RESERVED_CLAIMS}
    if len(extras) != len(payload) - sum(
            1 for k in payload
            if type(k) is str and k.lower() in RESERVED_CLAIMS):
        return None
    cleaned = auth_metadata_or_none(extras)
    if cleaned is None:
        return None
    out.update(cleaned)
    return out


def auth_event_type_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > 128:
        return None
    if secret_shaped_text(value):
        return None
    return value if _EVENT_TYPE_RE.match(value) else None


def auth_count_or_none(value: Any, cap: int,
                       minimum: int = 0) -> Optional[int]:
    if type(value) is not int or type(cap) is not int \
            or type(minimum) is not int:
        return None
    if not 0 <= minimum <= cap <= 10 ** 9:
        return None
    return value if minimum <= value <= cap else None


def auth_window_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    if value < 0 or value > 366 * 86400:
        return None
    return float(value)


def auth_password_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value or len(value) > 1024:
        return None
    return value


def auth_text_or_none(value: Any, cap: int) -> Optional[str]:
    if value is None:
        return None
    text = session_text_clean(value, cap)
    return text or None


def api_key_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token API-key id, or None."""
    if type(value) is not str or len(value) > 512:
        return None
    token = value.strip()
    if not token or len(token) > 256:
        return None
    return token if _EVENT_TYPE_RE.match(token) else None


def api_key_hash_or_none(value: Any) -> Optional[str]:
    label = session_label_or_none(value, 256) \
        if type(value) is str else None
    return label or None


def _clean_metadata_value(value: Any, depth: int) -> Any:
    """Deep-clean JSON-native metadata; secret keys dropped any depth.

    Returns the cleaned copy, or the _METADATA_BAD sentinel.
    """
    if depth > 8:
        return _METADATA_BAD
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else _METADATA_BAD
    if type(value) is float:
        return value if math.isfinite(value) else _METADATA_BAD
    if type(value) is str:
        return value if len(value) <= 4096 else _METADATA_BAD
    if type(value) in (list, tuple):
        if len(value) > 256:
            return _METADATA_BAD
        out = []
        for item in value:
            cleaned = _clean_metadata_value(item, depth + 1)
            if cleaned is _METADATA_BAD:
                return _METADATA_BAD
            out.append(cleaned)
        return out
    if type(value) is dict:
        if len(value) > 64:
            return _METADATA_BAD
        out = {}
        for k, v in value.items():
            if type(k) is not str or not session_label_or_none(k, 128):
                return _METADATA_BAD
            if _SECRET_KEY_RE.search(k):
                continue
            cleaned = _clean_metadata_value(v, depth + 1)
            if cleaned is _METADATA_BAD:
                return _METADATA_BAD
            out[k] = cleaned
        return out
    return _METADATA_BAD


class _MetadataBad:
    pass


_METADATA_BAD = _MetadataBad()


def api_key_metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Plain-dict metadata: bounded deep copy, secret keys dropped.

    Dict subclasses (evil hooks) and oversized/non-JSON values read
    None; the caller refuses neutrally, never echoing the input.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    cleaned = _clean_metadata_value(value, 0)
    if cleaned is _METADATA_BAD:
        return None
    try:
        if len(json.dumps(cleaned)) > 8192:
            return None
    except (TypeError, ValueError):
        return None
    return cleaned


def api_key_scopes_or_none(value: Any, allowed: Any,
                           *, stored: bool = False) -> Optional[List[str]]:
    """Canonical scope names, deduped; garbage reads None.

    A bare string is ONE scope on the write face; the stored face
    must be a list.  Exact enum members are judged by the caller
    (their ``value`` is passed in as a plain string).
    """
    if value is None:
        return [] if stored else None
    # Exact allowed set only: an evil __contains__ granted any
    # scope name (auth-check-c).
    if type(allowed) not in (set, frozenset, list, tuple) \
            or len(allowed) > 256 or any(
                type(item) is not str for item in allowed):
        return None
    allowed_names = frozenset(allowed)
    if type(value) is str and not stored:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > 32:
        return None
    out: List[str] = []
    for item in value:
        if type(item) is not str:
            return None
        name = item.strip().lower()
        if name not in allowed_names:
            return None
        if name not in out:
            out.append(name)
    return out
