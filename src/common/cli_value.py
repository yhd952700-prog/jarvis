"""CLI shape judgement sole authority (cli-check 2026-12-26).

Business judgement stays with TS cores / argparse; this module only
judges Python-side shapes so containers never repr-ride into records,
errors, headers or paths, and bare strings never split per character.
"""
from __future__ import annotations

import math
import os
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


def bool_or_raise(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean")
    return value


def text_list_or_raise(value: Any, field: str) -> list[str]:
    """Bare strings never split per character; items must be text."""
    if not isinstance(value, list) or len(value) > _MAX_ARGV:
        raise ValueError(f"{field} must be a list of strings")
    for item in value:
        if _clean_text(item, allow_empty=True) is None:
            raise ValueError(f"{field} must be a list of strings")
    return value


def enum_or_raise(value: Any, field: str, enum_type: type) -> Any:
    if not isinstance(value, enum_type):
        raise ValueError(f"{field} must be a {enum_type.__name__}")
    return value


def path_text_or_raise(value: Any, field: str) -> str:
    """str / PathLike path text; containers never repr-ride into paths."""
    if isinstance(value, (str, os.PathLike)):
        try:
            text = os.fspath(value)
        except (TypeError, ValueError):
            text = None
        if isinstance(text, str) and _clean_text(text) is not None:
            return text
    raise ValueError(f"{field} must be a path")


def namespace_or_raise(args: Any) -> Any:
    """Argparse namespace shape; containers fail closed, no repr echo."""
    if isinstance(args, (dict, list, tuple, set, str, bytes)) or not hasattr(
        args, "__dict__"
    ):
        raise ValueError("args must be a namespace")
    return args


def command_label(value: Any) -> str:
    """Single-line command label for unknown-command output."""
    text = _clean_text(value)
    if text is None or any(ch.isspace() for ch in text):
        return "<invalid>"
    return text


def argv_text_or_none(value: Any, *, max_len: int = _MAX_TEXT) -> str | None:
    """One spawnable argv/stdin text: bounded, no NUL/surrogates."""
    if not isinstance(value, str) or len(value) > max_len:
        return None
    return _clean_text(value, allow_empty=True)


def argv_items_or_none(value: Any, *, allow_empty: bool = True,
                       max_items: int = 256) -> list[str] | None:
    """Child-process argv items, or None.

    Bare strings never split per character, containers/numbers are
    never str()-coerced (repr must not ride into a child argv), and
    unspawnable text (NUL, surrogates, unbounded) fails closed.
    """
    if not isinstance(value, (list, tuple)) or len(value) > max_items:
        return None
    if not value and not allow_empty:
        return None
    out = []
    for item in value:
        text = argv_text_or_none(item)
        if text is None:
            return None
        out.append(text)
    return out
