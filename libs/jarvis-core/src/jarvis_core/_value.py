"""Sole shape-judgement authority for the standalone jarvis-core lib.

The package is installed on its own (src zero-import), so judgement
lives here once and every module delegates to it instead of
re-deciding shapes inline.
"""
import inspect
import math

_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_ALGORITHMS = {"HS256", "HS384", "HS512", "RS256", "RS384", "RS512",
               "ES256", "ES384", "ES512", "EdDSA"}


def port_or_none(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def attempts_or_none(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 100 else None


def finite_or_none(value, *, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or not low <= number <= high:
        return None
    return number


def flag_or_none(value):
    return value if isinstance(value, bool) else None


def level_or_none(value):
    if not isinstance(value, str):
        return None
    name = value.strip().upper()
    return name if name in _LEVELS else None


def algorithm_or_none(value):
    return value if isinstance(value, str) and value in _ALGORITHMS else None


def error_label(exc):
    """Exception type name only; raw text may carry DSNs/secrets."""
    return type(exc).__name__


def is_async_callable(func):
    if inspect.iscoroutinefunction(func):
        return True
    call = getattr(func, "__call__", None)
    return inspect.iscoroutinefunction(call)
