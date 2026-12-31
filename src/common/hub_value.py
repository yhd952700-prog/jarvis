"""Model Hub shape judgement sole authority (hub-check 20261226).

Catalogue entities (provider/account/model/binding) were judged in
catalog-check-c; this module judges the remaining hub surfaces at
the point a wrong reading does harm: a stored ``is_mock="false"``
must never route chat to the mock provider, a container
``access_token`` must never be str()-ified into a Bearer token, an
OAuth config container must never repr into an endpoint, and a
tampered weights registry row must never ride secret fields into
the public view. Shapes only, fail-closed; which model routes,
whether a token refreshes and whether weights install stay with
their existing gates. Generic label/flag/url judgement delegates
to catalog_value, never re-implemented here.
"""
from __future__ import annotations

import math
import re
import urllib.parse
from typing import Any, Optional

from src.common.catalog_value import (
    base_url_or_none, enabled_or_false, label_or_none,
)

MAX_TOKEN = 8192
MAX_ID = 200
WEIGHT_STATUSES = ("available", "partial", "missing", "corrupt")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def hub_label_or_none(value: Any, high: int = MAX_ID) -> Optional[str]:
    return label_or_none(value, high)


def hub_flag_or_false(value: Any) -> bool:
    return enabled_or_false(value)


def hub_url_or_none(value: Any) -> Optional[str]:
    return base_url_or_none(value)


def token_or_none(value: Any) -> Optional[str]:
    """Bearer/refresh token: bounded text, no whitespace/control."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_TOKEN:
        return None
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127
           for ch in text):
        return None
    return text


def expires_at_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value <= 0:
        return None
    return float(value)


def bundle_or_none(bundle: Any) -> Optional[dict]:
    """Token bundle whitelist: judged access/refresh/expiry only."""
    if not isinstance(bundle, dict):
        return None
    access = token_or_none(bundle.get("access_token"))
    if access is None:
        return None
    out: dict = {"access_token": access}
    refresh = token_or_none(bundle.get("refresh_token"))
    if refresh is not None:
        out["refresh_token"] = refresh
    expires = expires_at_or_none(bundle.get("expires_at"))
    if expires is not None:
        out["expires_at"] = expires
    token_type = label_or_none(bundle.get("token_type"), 64)
    if token_type is not None:
        out["token_type"] = token_type
    return out


def clock_or_none(value: Any) -> Optional[float]:
    # oauth-check-h: giant ints crashed isfinite/float
    # conversion (OverflowError) in bundle_expired instead of
    # failing closed; exact types only, ints bounded first.
    if type(value) not in (int, float):
        return None
    if type(value) is int and not -(10 ** 15) <= value <= 10 ** 15:
        return None
    return float(value) if math.isfinite(value) else None


def scopes_or_none(value: Any) -> Optional[list]:
    """Scopes: bare string is ONE scope; garbage entries refuse."""
    if value is None:
        return []
    if isinstance(value, str):
        one = label_or_none(value, 200)
        return [one] if one else None
    if not isinstance(value, list) or len(value) > 64:
        return None
    out = []
    for item in value:
        judged = label_or_none(item, 200)
        if judged is None:
            return None
        out.append(judged)
    return out


def extra_params_or_empty(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, item in list(value.items())[:32]:
        judged_key = label_or_none(key, 100)
        judged_val = label_or_none(item, 500)
        if judged_key is not None and judged_val is not None:
            out[judged_key] = judged_val
    return out


def weight_status_or_missing(value: Any) -> str:
    return value if type(value) is str and value in WEIGHT_STATUSES else "missing"


def sha256_or_none(value: Any) -> Optional[str]:
    if isinstance(value, str) and _SHA256_RE.fullmatch(value):
        return value
    return None


def size_or_zero(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 10 ** 15 else 0


def weight_source_or_empty(value: Any) -> dict:
    """Weights source whitelist; URL secrets stripped, rest dropped."""
    if not isinstance(value, dict):
        return {}
    out: dict = {}
    kind = label_or_none(value.get("kind"), 64)
    if kind is not None:
        out["kind"] = kind
    url = value.get("url")
    if isinstance(url, str) and url:
        try:
            parts = urllib.parse.urlsplit(url)
        except ValueError:
            parts = None
        if parts is not None and parts.scheme in ("http", "https") \
                and parts.netloc:
            host = parts.hostname or ""
            netloc = host
            if parts.port:
                netloc = f"{host}:{parts.port}"
            out["url"] = urllib.parse.urlunsplit(
                (parts.scheme, netloc, parts.path, "", ""))
    origin = label_or_none(value.get("origin"), 1000)
    if origin is not None:
        out["origin"] = origin
    return out
