"""Planner shape judgement sole authority (planner-check 20261226).

Gateway plan steps and the planner-contract adapter read caller /
model shapes.  The worst readings were repr rides (a list step
title str()-ified into ``"['evil']"`` and stored), false-flag
rides (``reversible="false"`` read True), a bare capability
string split into single characters, and a falsy-but-present
required input (``path=0``) read as missing.  This module only
judges shapes, fail-closed, delegating text judgement to
``validator_value``: containers are never str()-ified, a bare
string is one entry, and garbage is refused.  Plan semantics
(roles, risk tiers, step codes) stay with the TS core.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .validator_value import optional_text_or_none, required_text_or_none

MAX_TITLE = 200
MAX_WHAT = 2000
MAX_LABEL = 200
MAX_NOTE = 1000
MAX_TARGETS = 64
MAX_TARGET = 500
MAX_CAPABILITIES = 512


def step_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Required step text; containers/numbers never repr."""
    return required_text_or_none(value, cap)


def optional_step_text_or_none(
        value: Any, cap: int = MAX_NOTE) -> Optional[str]:
    """Optional step text: None/blank read "", garbage reads None."""
    return optional_text_or_none(value, cap)


def flag_or_none(value: Any) -> Optional[bool]:
    """True bool or 0/1 only; "false" never opens the gate."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def targets_or_none(value: Any) -> Optional[List[str]]:
    """Bounded list of bounded target labels; bare str refused
    here (the TS core owns the bad_targets code for non-lists)."""
    if not isinstance(value, list) or len(value) > MAX_TARGETS:
        return None
    out = []
    for item in value:
        text = required_text_or_none(item, MAX_TARGET)
        if text is None:
            return None
        out.append(text)
    return out


def labels_or_none(value: Any) -> Optional[List[str]]:
    """Capability / requirement labels: a bare string is ONE
    entry, never split into characters; garbage reads None."""
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    else:
        return None
    if len(items) > MAX_CAPABILITIES:
        return None
    out = []
    for item in items:
        text = required_text_or_none(item, MAX_LABEL)
        if text is None:
            return None
        if text not in out:
            out.append(text)
    return out


def requirements_or_none(
        value: Any) -> Optional[Dict[str, List[str]]]:
    """Input-requirement table: judged keys and label lists."""
    if not isinstance(value, dict):
        return None
    out: Dict[str, List[str]] = {}
    for key, req in value.items():
        name = required_text_or_none(key, MAX_LABEL)
        labels = labels_or_none(req)
        if name is None or labels is None:
            return None
        out[name] = labels
    return out


def present_keys_or_none(inputs: Any) -> Optional[List[str]]:
    """Supplied input keys.  Falsy-but-present values (0, False)
    count as supplied; None/blank/empty containers do not.
    Non-dict inputs read None (refused, never crash)."""
    if inputs is None:
        return []
    if not isinstance(inputs, dict):
        return None
    out = []
    for key, val in inputs.items():
        name = required_text_or_none(key, MAX_LABEL)
        if name is None:
            return None
        if val is None or val == "" or val == [] or val == {}:
            continue
        out.append(name)
    return sorted(out)
