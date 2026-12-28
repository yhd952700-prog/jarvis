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
from src.common.redaction import contains_secret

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


def _secret_shaped(text: str) -> bool:
    # oauth-check-c: identity/label surfaces never carry a
    # secret-shaped value into URLs, forms, stores or errors.
    # Real access/refresh tokens are judged separately and are
    # the one legitimate secret here.
    return contains_secret(text)


def _exact_text(value: Any, high: int) -> Optional[str]:
    if type(value) is not str or not value or len(value) > high:
        return None
    return value


def oauth_label_or_none(value: Any, high: int) -> Optional[str]:
    """Bounded single-line label; containers/control read None."""
    if type(value) is not str:
        return None
    judged = label_or_none(value, high)
    if judged is None or _secret_shaped(judged):
        return None
    return judged


def client_id_or_none(value: Any) -> Optional[str]:
    """client_id: bounded text, no whitespace/control anywhere."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_CLIENT_ID:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text) \
            or _secret_shaped(text):
        return None
    return text


def secret_ref_or_none(value: Any) -> Optional[str]:
    """SecretStore key name: bounded, no whitespace/control."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_REF:
        return None
    if any(ch.isspace() for ch in text) or _has_control(text) \
            or _secret_shaped(text):
        return None
    return text


def secret_name_or_none(value: Any) -> Optional[str]:
    """Token bundle entry name: bounded text, no control."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_SECRET_NAME or _has_control(text) \
            or _secret_shaped(text):
        return None
    return text


def opaque_or_none(value: Any, high: int) -> Optional[str]:
    """Opaque flow value (code/state/challenge): bounded text,
    no whitespace/control; containers never repr-ride."""
    if type(value) is not str:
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
    if type(value) not in (list, tuple):
        return None
    if not value or len(value) > MAX_SCOPES:
        return None
    out: list = []
    for scope in value:
        if type(scope) is not str or len(scope) > MAX_SCOPE \
                or not _SCOPE_RE.match(scope) or _secret_shaped(scope):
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
    if type(value) is not dict or len(value) > MAX_EXTRA_PARAMS:
        return None
    out: dict = {}
    for key, item in value.items():
        judged_key = oauth_label_or_none(key, MAX_EXTRA_KEY)
        if judged_key is None or judged_key.lower() in RESERVED_AUTHORIZE_PARAMS:
            return None
        if type(item) is not str or len(item) > MAX_EXTRA_VALUE \
                or _has_control(item) or _secret_shaped(item):
            return None
        out[judged_key] = item
    return out


def timeout_or_none(value: Any) -> Optional[float]:
    """Request timeout: finite seconds within (0, MAX_TIMEOUT]."""
    if type(value) not in (int, float):
        return None
    seconds = float(value)
    if not math.isfinite(seconds) or not 0 < seconds <= MAX_TIMEOUT:
        return None
    return seconds


def status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int only, garbage never repr-rides."""
    if type(value) is not int:
        return None
    return value if 100 <= value <= 599 else None


def error_code_or_default(value: Any) -> str:
    if type(value) is str and _ERROR_CODE_RE.match(value):
        return value
    return "oauth_error"


def error_message_or_default(value: Any) -> str:
    if type(value) is str and value.strip() \
            and len(value) <= 2000 and not _has_control(value) \
            and not _secret_shaped(value):
        return value
    return "OAuth 流程失败。"


def token_payload_judged(payload: Any) -> Optional[dict]:
    """Token endpoint payload whitelist: judged access/refresh/
    type/scope only. Container access_token reads None (never
    stored as a credential); garbage optional fields fall back
    to None for the caller default, never ride through."""
    if type(payload) is not dict:
        return None
    access_raw = payload.get("access_token")
    access = token_or_none(access_raw) if type(access_raw) is str else None
    if access is None:
        return None
    scope_raw = payload.get("scope")
    scope = None
    if type(scope_raw) is str and scope_raw.strip() \
            and len(scope_raw) <= MAX_SCOPE_TEXT \
            and not _has_control(scope_raw) \
            and not _secret_shaped(scope_raw):
        scope = scope_raw.strip()
    refresh_raw = payload.get("refresh_token")
    type_raw = payload.get("token_type")
    token_type = None
    if type(type_raw) is str:
        judged_type = label_or_none(type_raw, 64)
        if judged_type is not None and (
                judged_type.lower() == "bearer"
                or not _secret_shaped(judged_type)):
            token_type = judged_type
    return {
        "access_token": access,
        "refresh_token": token_or_none(refresh_raw)
        if type(refresh_raw) is str else None,
        "token_type": token_type,
        "scope": scope,
    }


def declared_list_or_none(value: Any) -> Optional[list]:
    """Discovery declaration: list of bounded strings or None.
    A bare string is a malformed declaration, not a match."""
    if type(value) is not list or len(value) > 128:
        return None
    out = []
    for item in value:
        judged = oauth_label_or_none(item, MAX_SCOPE)
        if judged is None:
            return None
        out.append(judged)
    return out


def discovery_scopes_cleaned(value: Any) -> list:
    """scopes_supported read surface: judged scopes only,
    deduped, capped; garbage entries dropped, never repr."""
    if type(value) is not list:
        return []
    out: list = []
    for item in value[:512]:
        if type(item) is str and len(item) <= MAX_SCOPE \
                and _SCOPE_RE.match(item) and not _secret_shaped(item) \
                and item not in out:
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
    if type(value) is str:
        return value if 0 < len(value) <= MAX_BUNDLE_RAW else None
    if type(value) in (bytes, bytearray):
        return bytes(value) if 0 < len(value) <= MAX_BUNDLE_RAW else None
    return None


def pending_created_or_none(value: Any, now: float) -> Optional[float]:
    """Pending-flow created_at: finite epoch not in the future.

    Tampered records (container/inf/future) read None so the
    caller drops them; a future stamp must never extend the
    pending TTL, garbage must never crash pruning for everyone.
    """
    if type(value) not in (int, float) or type(now) not in (int, float):
        return None
    created = float(value)
    if not math.isfinite(created) or created <= 0:
        return None
    if created > now + PENDING_FUTURE_SKEW:
        return None
    return created


MAX_ENDPOINT = 2000


def endpoint_text_or_none(value: Any) -> Optional[str]:
    """Endpoint/redirect URL text: exact bounded, no control,
    no secret-shaped query/fragment riding into logs or forms."""
    text = _exact_text(value, MAX_ENDPOINT)
    if text is None or text != text.strip() or _has_control(text) \
            or any(ch.isspace() for ch in text) or _secret_shaped(text):
        return None
    return text


def pending_record_or_none(value: Any, now: float) -> Optional[dict]:
    """Gateway pending-flow record: exact dict, judged fields.

    A tampered record (missing keys, container/secret fields)
    reads None so callback/prune fail closed instead of crashing
    on KeyError or riding containers into provider creation.
    """
    if type(value) is not dict:
        return None
    created = pending_created_or_none(value.get("created_at"), now)
    verifier = value.get("verifier")
    if created is None or type(verifier) is not str \
            or not 43 <= len(verifier) <= 128 \
            or any(ch.isspace() for ch in verifier) \
            or _has_control(verifier):
        return None
    out: dict = {"verifier": verifier, "created_at": created}
    for key, high in (("preset_id", 100), ("client_id", MAX_CLIENT_ID),
                      ("redirect_uri", MAX_ENDPOINT),
                      ("display_name", 200), ("base_url", MAX_ENDPOINT),
                      ("protocol", 100)):
        raw = value.get(key)
        if raw is None:
            out[key] = None
            continue
        if type(raw) is not str or len(raw) > high \
                or _has_control(raw) or _secret_shaped(raw):
            return None
        out[key] = raw
    custom = value.get("custom")
    if custom is not None and type(custom) is not dict:
        return None
    out["custom"] = custom
    ownership = value.get("ownership")
    if ownership is not None and type(ownership) is not dict:
        return None
    out["ownership"] = ownership
    return out
