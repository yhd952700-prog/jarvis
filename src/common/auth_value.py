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
    session_epoch_or_none, session_label_or_none, session_params_or_none,
    session_principal_or_none, session_text_clean)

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
    if not isinstance(value, str) or not value.strip():
        return None
    return value if len(value) <= 8192 else None


def auth_algorithm_or_none(value: Any) -> Optional[str]:
    return value if isinstance(value, str) and value in ALGORITHMS else None


def auth_ttl_or_none(value: Any, cap: int) -> Optional[float]:
    """Bounded ttl; small negative stays (already-expired tokens)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < -86400 or value > cap:
        return None
    return float(value)


def auth_issuer_or_none(value: Any) -> Optional[str]:
    label = session_label_or_none(value, 128)
    return label or None


def auth_scopes_or_none(value: Any) -> Optional[List[str]]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > 64:
        return None
    out = []
    for item in value:
        label = session_label_or_none(item, 128)
        if not label:
            return None
        out.append(label)
    return out


def auth_metadata_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Bounded JSON-native metadata, secret-named keys dropped."""
    params = session_params_or_none(value)
    if params is None:
        return None
    return {k: v for k, v in params.items()
            if not _SECRET_KEY_RE.search(k)}


def auth_claims_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Extra claims: reserved/secret keys dropped, size bounded."""
    if value is None:
        return {}
    claims = auth_metadata_or_none(value)
    if claims is None:
        return None
    claims = {k: v for k, v in claims.items()
              if k not in RESERVED_CLAIMS}
    try:
        if len(json.dumps(claims)) > 8192:
            return None
    except (TypeError, ValueError):
        return None
    return claims


def auth_token_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value or len(value) > 16384:
        return None
    return value if all(33 <= ord(c) <= 126 for c in value) else None


def judged_payload_or_none(payload: Any) -> Optional[Dict[str, Any]]:
    """Verified-token payload shape; garbage reads invalid."""
    if not isinstance(payload, dict):
        return None
    sub = auth_principal_or_none(payload.get("sub"))
    if sub is None:
        return None
    if not isinstance(payload.get("type"), str) or \
            payload["type"] not in TOKEN_TYPES:
        return None
    jti = payload.get("jti")
    if jti is not None and session_label_or_none(jti, 256) != jti:
        return None
    if "scopes" in payload and \
            auth_scopes_or_none(payload["scopes"]) is None:
        return None
    for name in ("exp", "iat", "nbf"):
        if name in payload and session_epoch_or_none(payload[name]) is None:
            return None
    out = dict(payload)
    out["sub"] = sub
    return out


def auth_event_type_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or len(value) > 128:
        return None
    return value if _EVENT_TYPE_RE.match(value) else None


def auth_count_or_none(value: Any, cap: int,
                       minimum: int = 0) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if minimum <= value <= cap else None


def auth_window_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0 or value > 366 * 86400:
        return None
    return float(value)


def auth_password_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value or len(value) > 1024:
        return None
    return value


def auth_text_or_none(value: Any, cap: int) -> Optional[str]:
    if value is None:
        return None
    text = session_text_clean(value, cap)
    return text or None
