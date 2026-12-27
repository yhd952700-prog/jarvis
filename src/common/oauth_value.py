"""OAuth shape judgement sole authority (oauth-check 20261226).

The OAuth flow surfaces (custom config, authorization URL,
token endpoint payload, OIDC discovery) read caller/upstream
shapes at the point a wrong reading does harm: a bare scope
string split into single characters, a container state
repr-riding into the authorization URL (CSRF token garbage),
a container ``access_token`` stored as a credential, or a
bare-string discovery declaration silently skipping the
code-flow / PKCE S256 checks. Shapes only, fail-closed;
generic label/token judgement delegates to catalog/hub
authorities, preset/proxy/PKCE judgement is not redone here.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional

from src.common.catalog_value import label_or_none
from src.common.hub_value import token_or_none

MAX_NAME = 80
MAX_CLIENT_ID = 512
MAX_SCOPES = 32
MAX_SCOPE = 256
MAX_EXTRA_PARAMS = 32
MAX_EXTRA_KEY = 100
MAX_EXTRA_VALUE = 512
MAX_SECRET_REF = 256
MAX_SECRET_NAME = 512
MAX_CODE = 4096
MAX_STATE = 512
MAX_CHALLENGE = 512
MAX_SCOPE_TEXT = 2000
MAX_TIMEOUT = 600.0
MAX_BUNDLE_RAW = 1024 * 1024
MAX_EXPIRES_AHEAD = 10 * 365 * 86400.0
PENDING_FUTURE_SKEW = 60.0

_SCOPE_RE = re.compile(r"^[\w\-.:/]+$")
_ERROR_CODE_RE = re.compile(r"^[a-z0-9_\-]{1,64}$")

# extra_authorize_params must never override these: state/PKCE
# override kills CSRF + PKCE protection.
RESERVED_AUTHORIZE_PARAMS = frozenset({
    "response_type", "client_id", "redirect_uri", "scope", "state",
    "code_challenge", "code_challenge_method",
})


def _has_control(text: str) -> bool:
    return any(unicodedata.category(ch).startswith("C") for ch in text)


def oauth_label_or_none(value: Any, high: int) -> Optional[str]:
    """Bounded single-line label; containers/control read None."""
    return label_or_none(value, high)


def client_id_or_none(value: Any) -> Optional[str]:
    """client_id: bounded text, no whitespace/control anywhere."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_CLIENT_ID:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text):
        return None
    return text


def secret_ref_or_none(value: Any) -> Optional[str]:
    """SecretStore key name: bounded, no whitespace/control."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_REF:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text):
        return None
    return text


def secret_name_or_none(value: Any) -> Optional[str]:
    """Token bundle entry name: bounded text, no control."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_NAME or _has_control(text):
        return None
    return text


def opaque_or_none(value: Any, high: int) -> Optional[str]:
    """Opaque flow value (code/state/challenge): bounded text,
    no whitespace/control; containers never repr-ride."""
    if not isinstance(value, str):
        return None
    if not value or len(value) > high:
        return None
    if any(ch.isspace() for ch in value) or _has_control(value):
        return None
    return value


def scopes_judged(value: Any) -> Optional[list]:
    """Config scopes: list/tuple of 1-32 scope strings, deduped
    copy. A bare string is refused here (never split into
    characters); the stored-dict path keeps its one-scope rule
    in hub_value.scopes_or_none."""
    if not isinstance(value, (list, tuple)):
        return None
    if not value or len(value) > MAX_SCOPES:
        return None
    out: list = []
    for scope in value:
        if not isinstance(scope, str) or len(scope) > MAX_SCOPE \
                or not _SCOPE_RE.match(scope):
            return None
        if scope in out:
            return None
        out.append(scope)
    return out


def extra_params_judged(value: Any) -> Optional[dict]:
    """Authorize extra params: dict of bounded text key/value,
    no control, reserved keys refused; returns a copy."""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > MAX_EXTRA_PARAMS:
        return None
    out: dict = {}
    for key, item in value.items():
        judged_key = label_or_none(key, MAX_EXTRA_KEY)
        if judged_key is None or judged_key.lower() in RESERVED_AUTHORIZE_PARAMS:
            return None
        if not isinstance(item, str) or len(item) > MAX_EXTRA_VALUE \
                or _has_control(item):
            return None
        out[judged_key] = item
    return out


def timeout_or_none(value: Any) -> Optional[float]:
    """Request timeout: finite seconds within (0, MAX_TIMEOUT]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= MAX_TIMEOUT:
        return None
    return seconds


def status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int only, garbage never repr-rides."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def error_code_or_default(value: Any) -> str:
    if isinstance(value, str) and _ERROR_CODE_RE.match(value):
        return value
    return "oauth_error"


def error_message_or_default(value: Any) -> str:
    if isinstance(value, str) and value.strip() \
            and len(value) <= 2000 and not _has_control(value):
        return value
    return "OAuth 流程失败。"


def token_payload_judged(payload: Any) -> Optional[dict]:
    """Token endpoint payload whitelist: judged access/refresh/
    type/scope only. Container access_token reads None (never
    stored as a credential); garbage optional fields fall back
    to None for the caller default, never ride through."""
    if not isinstance(payload, dict):
        return None
    access = token_or_none(payload.get("access_token"))
    if access is None:
        return None
    scope_raw = payload.get("scope")
    scope = None
    if isinstance(scope_raw, str) and scope_raw.strip() \
            and len(scope_raw) <= MAX_SCOPE_TEXT \
            and not _has_control(scope_raw):
        scope = scope_raw.strip()
    return {
        "access_token": access,
        "refresh_token": token_or_none(payload.get("refresh_token")),
        "token_type": label_or_none(payload.get("token_type"), 64),
        "scope": scope,
    }


def declared_list_or_none(value: Any) -> Optional[list]:
    """Discovery declaration: list of bounded strings or None.
    A bare string is a malformed declaration, not a match."""
    if not isinstance(value, list) or len(value) > 128:
        return None
    out = []
    for item in value:
        judged = label_or_none(item, MAX_SCOPE)
        if judged is None:
            return None
        out.append(judged)
    return out


def discovery_scopes_cleaned(value: Any) -> list:
    """scopes_supported read surface: judged scopes only,
    deduped, capped; garbage entries dropped, never repr."""
    if not isinstance(value, list):
        return []
    out: list = []
    for item in value:
        if isinstance(item, str) and len(item) <= MAX_SCOPE \
                and _SCOPE_RE.match(item) and item not in out:
            out.append(item)
        if len(out) >= 64:
            break
    return out


def bundle_raw_or_none(value: Any) -> Optional[Any]:
    """Stored token bundle raw: bounded str/bytes only.

    A tampered store returning a container/int must read as no
    bundle, never crash json.loads or repr-ride; an unbounded
    raw must never be parsed whole.
    """
    if isinstance(value, str):
        return value if 0 < len(value) <= MAX_BUNDLE_RAW else None
    if isinstance(value, (bytes, bytearray)):
        return bytes(value) if 0 < len(value) <= MAX_BUNDLE_RAW else None
    return None


def pending_created_or_none(value: Any, now: float) -> Optional[float]:
    """Pending-flow created_at: finite epoch not in the future.

    Tampered records (container/inf/future) read None so the
    caller drops them; a future stamp must never extend the
    pending TTL, garbage must never crash pruning for everyone.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    created = float(value)
    if not math.isfinite(created) or created <= 0:
        return None
    if created > now + PENDING_FUTURE_SKEW:
        return None
    return created
