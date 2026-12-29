"""Standalone-server shape sole authority (server-check 2026-12-28).

Two standalone servers sat outside the gateway judgement:

- the legacy metrics server (``src/api/server.py``) had no Host
  gate and no CSRF write gate (a cross-origin POST with a forged
  Host recorded metrics, unauthenticated), exposed /docs and
  /openapi.json, and its pydantic body accepted duplicate JSON
  keys (last wins), extra fields, and unbounded provider text;
- the reference MCP server returned ``inf``/``nan`` as a
  calculation result, echoed exception text back to the caller,
  and echoed raw secret/control-shaped paths.

This module judges those shapes only: Host parsing delegates to
``http_headers.parse_host_header``, CSRF to ``csrf_value``,
provider/model/latency to ``provider_value``, the success ratio
to ``ratio_value``, secret shape to ``session_value``. Garbage
reads None/False, never repr-ridden into storage or a reply.
"""
from __future__ import annotations

import json
import math
import unicodedata
from typing import Any, Dict, Optional

MAX_METRIC_BODY = 65536
MAX_EXPRESSION = 512
MAX_PATH = 4096

#: The legacy metrics server is unauthenticated, so it is
#: loopback-only -- the same loopback set the gateway trusts
#: (``testserver`` is not a real access target and is refused).
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

_METRIC_KEYS = frozenset(
    {"provider", "model", "latency_ms", "success_rate"})


def legacy_host_allowed(raw_host: Any) -> bool:
    """Request Host is a loopback name (DNS-rebinding gate)."""
    from .http_headers import parse_host_header

    parsed = parse_host_header(raw_host)
    if parsed is None and type(raw_host) is str:
        # Fullwidth spelling IDNA-folds to the same loopback
        # identity (server-check); fold then re-judge against
        # the loopback set only, never a general allowlist.
        import unicodedata

        parsed = parse_host_header(
            unicodedata.normalize("NFKC", raw_host))
    return bool(parsed) and parsed[0] in _LOOPBACK_HOSTS


def metric_payload_or_none(body: Any) -> Optional[Dict[str, Any]]:
    """Judged metric-write body, or None.

    Exact bytes, size-capped before parsing, duplicate JSON keys
    refused (last-wins let a second provider silently replace
    the first), exact key set (extra fields refused, not
    ignored), and every value judged by its own authority.
    """
    if type(body) is not bytes or not body or len(body) > MAX_METRIC_BODY:
        return None

    def no_duplicates(pairs):
        keys = [key for key, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate key")
        return dict(pairs)

    try:
        payload = json.loads(body, object_pairs_hook=no_duplicates)
    except (ValueError, UnicodeDecodeError):
        return None
    if type(payload) is not dict or set(payload) != _METRIC_KEYS:
        return None
    from .provider_value import (
        latency_ms_or_none,
        model_or_none,
        provider_or_none,
    )
    from .ratio_value import unit_ratio

    provider = provider_or_none(payload["provider"])
    model = model_or_none(payload["model"])
    latency_ms = latency_ms_or_none(payload["latency_ms"])
    success_rate = unit_ratio(payload["success_rate"])
    if provider is None or model is None or latency_ms is None \
            or success_rate is None:
        return None
    return {
        "provider": provider,
        "model": model,
        # -0.0 is one zero (server-check-b: success_rate -0.0
        # stored a second zero beside 0.0).
        "latency_ms": latency_ms + 0.0,
        "success_rate": success_rate + 0.0,
    }


def _unsafe_text(text: str) -> bool:
    # server-check-b: invisible filler glyphs (braille blank,
    # Hangul fillers, object replacement, Khmer inherent
    # vowels -- visible categories So/Lo/Mn) rode expression
    # and path and echoed back; a pure-filler expression read
    # as a real one. Filler set delegates to principal_names.
    from .principal_names import _INVISIBLE_FILLERS

    return any(
        ch in _INVISIBLE_FILLERS
        or unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co",
                                        "Cn", "Zl", "Zp")
        for ch in text)


def _secret_text(text: str) -> bool:
    # server-check-b: split secret (s k-... / sk -...) and
    # synonym assignments (reset_code= / magic_link=) rode
    # expression/path echo while session shape refused only
    # exact labels; payload secret_text is the split/synonym
    # authority, session shape stays as the label face.
    from .payload_value import secret_text
    from .session_value import secret_shaped_text

    return secret_shaped_text(text) or secret_text(text)


def expression_or_none(value: Any) -> Optional[str]:
    """Bounded single-line arithmetic expression, or None."""
    if type(value) is not str or not value.strip() \
            or len(value) > MAX_EXPRESSION or _unsafe_text(value):
        return None
    if _secret_text(value):
        return None
    return value


def calculation_result_or_none(value: Any) -> Optional[str]:
    """Finite calculation result as text, or None.

    ``1e308*10`` used to read back ``inf`` and inf-inf ``nan``
    as if they were answers; -0.0 is one zero.
    """
    if type(value) is bool or type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    number += 0.0  # -0.0 -> 0.0
    if number.is_integer() and abs(number) <= 9007199254740991:
        return str(int(number))
    return repr(number)


def file_path_or_none(value: Any) -> Optional[str]:
    """Bounded path safe to stat and echo, or None.

    Control/bidi/private-use/unassigned glyphs and secret-shaped
    paths are refused rather than echoed back in the reply;
    ordinary café/Chinese paths stay legitimate.
    """
    if type(value) is not str or not value.strip() \
            or len(value) > MAX_PATH or _unsafe_text(value):
        return None
    if _secret_text(value):
        return None
    return value


__all__ = [
    "MAX_EXPRESSION",
    "MAX_METRIC_BODY",
    "MAX_PATH",
    "calculation_result_or_none",
    "expression_or_none",
    "file_path_or_none",
    "legacy_host_allowed",
    "metric_payload_or_none",
]
