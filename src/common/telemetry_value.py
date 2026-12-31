"""Telemetry-off shape judgement sole authority (telemetry-check 20261227).

Third-party telemetry must stay off by construction, not by trust:
the headroom trim finder stubbed only submodules (the exact
``headroom.telemetry`` package fell through to the real loader once
its stub was evicted) and a real forbidden module imported before
the trim stayed live while the engine compressed anyway; mem0
pre-imported with its telemetry constant frozen on was handed out
as usable. Garbage shapes around those gates crashed or rode:
membership ``"false"`` opened the Space original store, engine
result containers escaped the never-raises compression contract,
garbage audit callables broke successful outcomes, non-dict store
rows crashed reads, and container env values rode into the jcode
subprocess env. New telemetry gates judge here, never re-implemented.
"""
from __future__ import annotations

import sys
from typing import Any, Iterable, Optional
from src.common.policy_value import true_bool as _true_bool
only_real_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

__all__ = [
    "is_forbidden_module",
    "judged_env_text",
    "judged_lossless",
    "judged_min_chars",
    "judged_reverted",
    "judged_token_count",
    "only_real_true",
    "telemetry_module_enabled",
]

_MAX_TOKENS = 10 ** 12


def is_forbidden_module(name: Any, forbidden: Iterable[str]) -> bool:
    """Exact forbidden package, its submodules, or a copilot segment.

    ``headroom.telemetry_evil`` and ``mycopilotx`` are not forbidden:
    prefix/substring matching both leaked the exact package and
    stubbed unrelated modules.
    """
    if type(name) is not str or not name:
        return False
    # Bounded scan (ci-check-cluster-a28): an unbounded/infinite
    # forbidden iterable hung, a non-string entry crashed on
    # pkg + ".", and a bare string scanned per character so the
    # exact package never matched. Scan at most 10000 exact
    # strings; a bare string is one package; a scan that raises
    # reads forbidden (fail-closed gate).
    from itertools import islice

    if type(forbidden) is str:
        forbidden = [forbidden]
    try:  # nosemgrep: jarvis-swallow-exception-return-success -- scan raising reads forbidden (fail-closed gate)
        for pkg in islice(forbidden, 10000):
            if type(pkg) is str and pkg and (
                    name == pkg or name.startswith(pkg + ".")):
                return True
    except Exception:
        return True
    for segment in name.split("."):
        if segment == "copilot" or segment.startswith("copilot_") \
                or segment.endswith("_copilot"):
            return True
    return False


def judged_token_count(value: Any) -> Optional[int]:
    """Real non-negative int token count, capped; garbage is None."""
    if type(value) is not int:
        return None
    if value < 0 or value > _MAX_TOKENS:
        return None
    return value


def judged_lossless(value: Any) -> Optional[bool]:
    """Only a real bool; ``"false"`` is unknown, never truthy."""
    return value if isinstance(value, bool) else None


def judged_reverted(value: Any) -> int:
    """Reverted-message count; garbage reads as reverted (fail-closed
    to the original text), never as zero."""
    count = judged_token_count(value)
    return count if count is not None else 1


def judged_min_chars(value: Any, default: int) -> int:
    """Injected threshold: real int in range, else the default.
    NaN/str/bool thresholds crashed or silently disabled the gate."""
    if type(value) is not int:
        return default
    if value < 1 or value > 1_000_000:
        return default
    return value


def judged_env_text(value: Any, default: Optional[str] = None,
                    *, max_len: int = 8192) -> Optional[str]:
    """Bounded single-line env text; containers/control chars are
    garbage and read as the default, never ride into a subprocess."""
    if type(max_len) is not int:
        return None
    if not isinstance(value, str) or not value or len(value) > max_len:
        return default
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return default
    return value


def telemetry_module_enabled(module_names: Iterable[str]) -> bool:
    """Positive evidence a pre-imported library froze telemetry on.

    Scans already-loaded telemetry submodules for a telemetry-named
    constant holding a truthy on-value. Absence of evidence is not
    proof of off (callers still pin the env before first import);
    presence is proof the env pin arrived too late.
    """
    if type(module_names) not in (list, tuple, set, frozenset):
        return False
    # Bounded scan (ci-check-cluster-a28): a huge stored name
    # list and list(vars(module).items()) were walked/copied
    # whole. Scan at most 10000 names / module attributes.
    from itertools import islice

    for name in islice(module_names, 10000):
        if type(name) is not str:
            continue
        module = sys.modules.get(name)
        if module is None:
            continue
        for attr, value in islice(vars(module).items(), 10000):
            if "TELEMETRY" not in attr.upper():
                continue
            if value is True:
                return True
            if type(value) is str and value.strip().lower() in (
                    "true", "1", "on", "yes", "enabled"):
                return True
    return False
