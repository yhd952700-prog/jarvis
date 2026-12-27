"""CLI shape judgement sole authority (cli-check 2026-12-26).

Business judgement stays with TS cores / argparse; this module only
judges Python-side shapes so containers never repr-ride into records,
errors, headers or paths, and bare strings never split per character.
"""
from __future__ import annotations

import math
from typing import Any
from urllib.parse import urlparse

_MAX_TEXT = 100_000
_MAX_ARGV = 1_000


def _clean_text(value: Any, *, allow_empty: bool = False) -> str | None:
    if not isinstance(value, str) or len(value) > _MAX_TEXT:
        return None
    if not allow_empty and not value.strip():
        return None
    if "\x00" in value:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def argv_or_raise(argv: Any) -> list[str] | None:
    """None passes (sys.argv); bare str / container items rejected."""
    if argv is None:
        return None
    if not isinstance(argv, (list, tuple)) or len(argv) > _MAX_ARGV:
        raise ValueError("argv must be a list of strings")
    out = []
    for item in argv:
        text = _clean_text(item, allow_empty=True)
        if text is None:
            raise ValueError("argv must be a list of strings")
        out.append(text)
    return out


def text_or_raise(value: Any, field: str, *, allow_empty: bool = False) -> str:
    text = _clean_text(value, allow_empty=allow_empty)
    if text is None:
        raise ValueError(f"{field} must be text")
    return text


def optional_text_or_raise(value: Any, field: str) -> str | None:
    if value is None:
        return None
    return text_or_raise(value, field, allow_empty=True)


def int_or_raise(value: Any, field: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{field} must be at least {minimum}")
    return value


def finite_number_or_raise(value: Any, field: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number")
    number = float(value)
    if not math.isfinite(number) or number < minimum:
        raise ValueError(f"{field} must be a finite number")
    return number


def dict_or_raise(value: Any, field: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    return value


def db_path_or_raise(value: Any) -> str:
    return text_or_raise(value, "db path")


def gateway_url_or_raise(value: Any) -> str:
    text = text_or_raise(value, "gateway url").strip()
    parsed = urlparse(text)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("gateway url must be http(s)")
    if any(ch.isspace() for ch in text):
        raise ValueError("gateway url must be http(s)")
    return text.rstrip("/")


def token_or_raise(value: Any) -> str | None:
    if value is None or value == "":
        return None
    text = text_or_raise(value, "token")
    if any(ch.isspace() for ch in text):
        raise ValueError("token must be a single value")
    return text
