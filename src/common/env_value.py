"""Env shape judgement sole authority (env-check 20261228).

Env faces (env_parse numeric/flag/string, env_compat legacy
fallback, config_value env-file entries) share these judgements
so a whitespace-only new name can never shadow the legacy value,
shadow numerals (fullwidth/Arabic/grouped) never read as numbers,
and shadow env-file keys never pose beside the bare name.
Identity shape delegates to principal_names; no second copy.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional
from src.common.policy_value import FORMAT_SURROGATE_SEPARATOR_CATEGORIES

MAX_ENV_NAME = 256
MAX_ENV_RAW = 65536
MAX_ENV_INT = 10**18

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.\-]*\Z")
_INT = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
_FLOAT = re.compile(
    r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\Z")


def judged_env_name(value: Any) -> Optional[str]:
    """Exact env name: ASCII, internal ._- only, no shadow form.

    Padded/fullwidth/entity/ADS/edge spellings are second
    identities beside the bare name and read None; KEY-NAME
    and KEY.NAME (dotenv legit forms) keep.
    """
    if type(value) is not str or not value \
            or len(value) > MAX_ENV_NAME:
        return None
    if not _NAME.match(value) or ".." in value \
            or value[-1] in ".-":
        return None
    from src.common.principal_names import identity_shape_refused
    if identity_shape_refused(value):
        return None
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(value):
        return None
    return value


def judged_env_raw(value: Any) -> Optional[str]:
    """Usable env value: bounded exact text, not whitespace-only.

    A whitespace/shadow-whitespace value is unset (it must not
    shadow a legacy fallback); oversized reads unset too.
    """
    if type(value) is not str or len(value) > MAX_ENV_RAW:
        return None
    if not value.strip(" \t\r\n\v\f\u00a0\u2000\u2001\u2002"
                       "\u2003\u2004\u2005\u2006\u2007\u2008"
                       "\u2009\u200a\u202f\u205f\u3000\ufeff"):
        return None
    return value


def env_text_unsafe(value: str) -> bool:
    """Bidi/format/line-separator dressing in an env value."""
    if type(value) is not str:
        return True
    return any(unicodedata.category(ch) in FORMAT_SURROGATE_SEPARATOR_CATEGORIES
               or (unicodedata.category(ch) == "Cc"
                   and ch not in "\n\r\t")
               for ch in value)


def judged_numeric_raw(value: Any) -> str:
    """Canonical numeric text or "" (shadow numerals rejected).

    Only OWS padding strips; NBSP/fullwidth/Arabic digits,
    underscores and grouped spellings are not numbers here,
    matching every other numeric authority.
    """
    if type(value) is not str or len(value) > 256:
        return ""
    return value.strip(" \t")


def parse_env_int_text(raw: str) -> Optional[int]:
    if len(raw) > 20 or not _INT.match(raw):
        return None
    value = int(raw)
    return value if abs(value) <= MAX_ENV_INT else None


def parse_env_float_text(raw: str) -> Optional[float]:
    if not _FLOAT.match(raw):
        return None
    value = float(raw)
    if not math.isfinite(value):
        return None
    return value + 0.0  # -0.0 normalizes to 0.0


def judged_env_int(value: Any, fallback: int = 0) -> int:
    if type(value) is int and abs(value) <= MAX_ENV_INT:
        return value
    return fallback if type(fallback) is int \
        and abs(fallback) <= MAX_ENV_INT else 0


def judged_env_bound(value: Any) -> Optional[int]:
    if type(value) is int and abs(value) <= MAX_ENV_INT:
        return value
    return None


def judged_env_float(value: Any, fallback: float = 0.0) -> float:
    for candidate in (value, fallback):
        if type(candidate) in (int, float) \
                and not (type(candidate) is int
                         and abs(candidate) > MAX_ENV_INT):
            number = float(candidate)
            if math.isfinite(number):
                return number + 0.0
    # A NaN fallback is the fail-fast sentinel, never 0.
    if type(fallback) is float and math.isnan(fallback):
        return fallback
    return 0.0


__all__ = [
    "MAX_ENV_NAME", "MAX_ENV_RAW", "MAX_ENV_INT",
    "judged_env_name", "judged_env_raw", "env_text_unsafe",
    "judged_numeric_raw", "parse_env_int_text",
    "parse_env_float_text", "judged_env_int",
    "judged_env_bound", "judged_env_float",
]
