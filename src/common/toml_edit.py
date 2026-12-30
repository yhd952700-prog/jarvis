"""TOML config edit single exit (round-trip, comments preserved).

Backed by tomlkit (MIT, locked 0.15.3, formerly only a
context-compression extra dependency with zero src import and
no daily entry) used directly as a library -- no TOML parser
or emitter reimplemented here.  This module only edits an
existing document in place so comments, key order and quoting
survive; YAML config editing stays src.common.yaml_edit
(ruamel.yaml), a different format, no dual authority.
patrol-entry-wiring13 lands this exit plus the text-tools
``toml-edit`` entry (real-backend cutover still owed).

Fail-closed: bounded text, bounded key path, parent tables
must already exist (never invented), the final key may be
new (config keys get added), values are bounded TOML scalars,
arrays or inline tables (TOML has no null, so None refuses),
and duplicate keys or malformed documents return ``None``
instead of a guessed edit.  Missing library raises
ImportError upstream (honest 503), never a hand-rolled
fallback.
"""
from __future__ import annotations

import math
from typing import Optional

_MAX_TEXT = 100000  # aligns text-tools request cap
_MAX_KEYS = 8
_MAX_KEY_LEN = 128

__all__ = ["edit_toml_value"]


def _value_ok(value: object, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if isinstance(value, bool):
        return True
    if isinstance(value, int):
        return -(2**63) <= value < 2**63
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= 10000
    if isinstance(value, list):
        return len(value) <= 1000 and all(
            _value_ok(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return len(value) <= 1000 and all(
            isinstance(k, str) and 0 < len(k) <= _MAX_KEY_LEN
            and _value_ok(v, depth + 1)
            for k, v in value.items())
    return False


def edit_toml_value(
        text: object, keys: object, value: object) -> Optional[str]:
    """Set ``keys`` path in a TOML document, or ``None``."""
    if not isinstance(text, str) or not 0 < len(text) <= _MAX_TEXT:
        return None
    if not isinstance(keys, (tuple, list)) \
            or not 1 <= len(keys) <= _MAX_KEYS:
        return None
    if not all(isinstance(k, str) and 0 < len(k) <= _MAX_KEY_LEN
               for k in keys):
        return None
    if not _value_ok(value):
        return None

    import tomlkit
    from tomlkit.items import Table

    try:
        doc = tomlkit.parse(text)
    except Exception:  # noqa: BLE001 - upstream parse refusal
        return None
    node = doc
    for key in keys[:-1]:
        node = node.get(key) if hasattr(node, "get") else None
        if not isinstance(node, (Table, tomlkit.TOMLDocument)):
            return None
    try:
        node[keys[-1]] = value
        result = tomlkit.dumps(doc)
    except Exception:  # noqa: BLE001 - upstream edit refusal
        return None
    return result if result else None
