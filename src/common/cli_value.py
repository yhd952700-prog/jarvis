"""CLI shape judgement sole authority (cli-check 2026-12-26).

Business judgement stays with TS cores / argparse; this module only
judges Python-side shapes so containers never repr-ride into records,
errors, headers or paths, and bare strings never split per character.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import PATH_TYPE_NAMES

import math
import os
from typing import Any
from urllib.parse import urlparse

_MAX_TEXT = 100_000
_MAX_ARGV = 1_000


def _clean_text(value: Any, *, allow_empty: bool = False) -> str | None:
    # Exact str only: subclass strip/encode hooks must never run.
    if type(value) is not str or len(value) > _MAX_TEXT:
        return None
    if allow_empty is not True and not value.strip():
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
    if type(argv) not in (list, tuple) or len(argv) > _MAX_ARGV:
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
    if type(value) is not int:
        raise ValueError(f"{field} must be an integer")
    if minimum is not None and (type(minimum) is not int or value < minimum):
        raise ValueError(f"{field} must be at least {minimum}")
    return value


def finite_number_or_raise(value: Any, field: str, *, minimum: float = 0.0) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError(f"{field} must be a finite number") from None
    # minimum=-inf is the callers' explicit "no lower bound"
    # (benchmark duration/score, memory importance); the value
    # itself must still be finite.  +inf/NaN/other garbage
    # bounds read garbage (a33), never silently unbounded.
    if not math.isfinite(number) or type(minimum) not in (int, float) \
            or math.isnan(float(minimum)) or float(minimum) == math.inf \
            or number < minimum:
        raise ValueError(f"{field} must be a finite number")
    return number


def dict_or_raise(value: Any, field: str) -> dict:
    if type(value) is not dict:
        raise ValueError(f"{field} must be an object")
    return value


def db_path_or_raise(value: Any) -> str:
    return text_or_raise(value, "db path")


def gateway_url_or_raise(value: Any) -> str:
    text = text_or_raise(value, "gateway url").strip()
    parsed = urlparse(text)
    try:
        port = parsed.port
    except ValueError:
        port = -1
    if (
        parsed.scheme not in HTTP_SCHEMES
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or port == -1
    ):
        raise ValueError("gateway url must be http(s)")
    if any(ch.isspace() for ch in text):
        raise ValueError("gateway url must be http(s)")
    return text.rstrip("/")


def token_or_raise(value: Any) -> str | None:
    if value is None:
        return None
    text = text_or_raise(value, "token", allow_empty=True)
    if text == "":
        return None
    if any(ch.isspace() for ch in text):
        raise ValueError("token must be a single value")
    return text


def bool_or_raise(value: Any, field: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{field} must be a boolean")
    return value


def text_list_or_raise(value: Any, field: str) -> list[str]:
    """Bare strings never split per character; items must be text."""
    if type(value) is not list or len(value) > _MAX_ARGV:
        raise ValueError(f"{field} must be a list of strings")
    for item in value:
        if _clean_text(item, allow_empty=True) is None:
            raise ValueError(f"{field} must be a list of strings")
    return value


def enum_or_raise(value: Any, field: str, enum_type: type) -> Any:
    if not isinstance(enum_type, type) or type(value) is not enum_type:
        name = getattr(enum_type, "__name__", "enum")
        if type(name) is not str:
            name = "enum"
        raise ValueError(f"{field} must be a {name}")
    return value


def path_text_or_raise(value: Any, field: str) -> str:
    """str / PathLike path text; containers never repr-ride into paths."""
    if type(value) is str:
        if _clean_text(value) is not None:
            return value
    elif type(value).__name__ in PATH_TYPE_NAMES and type(
        value
    ).__module__ == "pathlib":
        text = os.fspath(value)
        if type(text) is str and _clean_text(text) is not None:
            return text
    raise ValueError(f"{field} must be a path")


def namespace_or_raise(args: Any) -> Any:
    """Argparse namespace shape; containers fail closed, no repr echo."""
    # Only argparse.Namespace (exact) or plain objects whose __dict__ is a
    # real instance dict; property __dict__ hooks must never run.
    import argparse

    if type(args) is argparse.Namespace:
        return args
    if type(args) in (dict, list, tuple, set, str, bytes):
        raise ValueError("args must be a namespace")
    try:
        instance_dict = object.__getattribute__(args, "__dict__")
    except Exception:
        raise ValueError("args must be a namespace") from None
    if type(instance_dict) is not dict:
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
    if type(max_len) is not int:
        return None
    if type(value) is not str or len(value) > max_len:
        return None
    return _clean_text(value, allow_empty=True)


def argv_items_or_none(value: Any, *, allow_empty: bool = True,
                       max_items: int = 256) -> list[str] | None:
    """Child-process argv items, or None.

    Bare strings never split per character, containers/numbers are
    never str()-coerced (repr must not ride into a child argv), and
    unspawnable text (NUL, surrogates, unbounded) fails closed.
    """
    if type(value) not in (list, tuple) or len(value) > max_items:
        return None
    if not value and allow_empty is not True:
        return None
    out = []
    for item in value:
        text = argv_text_or_none(item)
        if text is None:
            return None
        out.append(text)
    return out


# --- OpenCLI audit 2026-12-29: agent command contract ---
# Learned design (jackwener/OpenCLI, Apache-2.0, attribution retained):
# commands answer one JSON envelope, ok+data or ok+error{code,message,
# hint}, failure coupled to nonzero exit, logs off stdout. Judgement
# only; no upstream code copied.
def judged_agent_result(value: Any, exit_code: Any) -> dict | None:
    """Exact agent result envelope, or None; garbage never succeeds."""
    if type(value) is not dict or type(exit_code) is not int:
        return None
    if not 0 <= exit_code <= 255:
        return None
    ok = dict.get(value, "ok")
    if type(ok) is not bool:
        return None
    if ok:
        if exit_code != 0 or "data" not in value or "error" in value:
            return None
        return {"ok": True, "data": dict.get(value, "data")}
    if exit_code == 0 or "data" in value:
        return None
    error = dict.get(value, "error")
    if type(error) is not dict:
        return None
    code = _clean_text(dict.get(error, "code"))
    message = _clean_text(dict.get(error, "message"))
    if code is None or message is None or len(code) > 128:
        return None
    out = {"code": code, "message": message}
    if "hint" in error:
        hint = _clean_text(dict.get(error, "hint"))
        if hint is None:
            return None
        out["hint"] = hint
    return {"ok": False, "error": out}


def agent_result_may_report(value: Any, exit_code: Any) -> bool:
    return judged_agent_result(value, exit_code) is not None
