"""Config shape judgement sole authority (config-check-c 20261227).

Write faces (advanced config) and read faces (stored config rows,
config manager) share these judgements so a container can never
``str()``-repr its way into a saved config, a bare string can never
substring-match a stored list, and a ``"false"`` string can never
read as an enabled sharing flag. Delegates to policy_value for
text/mapping/bool primitives; no second copy.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from .policy_value import mapping_or_empty, single_line_text, true_bool

__all__ = [
    "mapping_or_empty",
    "true_bool",
    "text_or_none",
    "text_or_empty",
    "entries_or_none",
    "stored_entries",
    "key_or_none",
    "copy_config_value",
    "judged_config_mapping",
    "judged_env_text",
    "judged_env_entries",
    "parse_json_config_mapping",
]

MAX_CONFIG_TEXT = 1_048_576
MAX_ENV_LINE = 65_536
MAX_ENV_ENTRIES = 10_000


def text_or_none(value: Any, cap: int = 500) -> Optional[str]:
    """Real single-line text within cap, else None (never repr)."""
    if not isinstance(value, str):
        return None
    text = single_line_text(value, cap)
    return text if len(value.strip()) <= cap else None


def text_or_empty(value: Any, cap: int = 500) -> str:
    text = text_or_none(value, cap)
    return text if text is not None else ""


def entries_or_none(value: Any, *, limit: int = 200,
                    cap: int = 128) -> Optional[List[str]]:
    """Write-face list: real list of real short strings, deduped."""
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > limit:
        return None
    out: List[str] = []
    for item in value:
        text = text_or_none(item, cap)
        if not text:
            return None
        if text not in out:
            out.append(text)
    return out


def stored_entries(value: Any) -> List[str]:
    """Read-face list: stored list of real strings; a bare stored
    string is ONE entry (never substring-matched); garbage reads
    empty so it grants/disables nothing."""
    if isinstance(value, str):
        text = text_or_none(value, 128)
        return [text] if text else []
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value[:1000]:
        text = text_or_none(item, 128)
        if text and text not in out:
            out.append(text)
    return out


def key_or_none(value: Any) -> Optional[str]:
    """Config key: real bounded string, else None."""
    if not isinstance(value, str) or not value or len(value) > 256:
        return None
    return value


_MISSING = object()


def copy_config_value(value: Any, _depth: int = 0) -> Any:
    """Plain-data deep copy; evil/non-plain values read missing.

    Config legitimately holds only JSON/YAML plain data. Anything
    else (custom objects, sets, non-finite floats, over-deep or
    over-wide containers) is dropped rather than deepcopied, so a
    tampered store can neither crash nor echo through a read face,
    and callers can never mutate the live config through a result.
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if abs(value) <= 10**18 else _MISSING
    if isinstance(value, float):
        return value if math.isfinite(value) else _MISSING
    if isinstance(value, str):
        return value if len(value) <= MAX_CONFIG_TEXT else _MISSING
    if _depth > 32:
        return _MISSING
    if isinstance(value, dict):
        if len(value) > 10_000:
            return _MISSING
        out: Dict[Any, Any] = {}
        for key, item in value.items():
            if isinstance(key, bool) or not isinstance(key, (str, int)):
                continue
            if isinstance(key, str) and len(key) > 1024:
                continue
            copied = copy_config_value(item, _depth + 1)
            if copied is not _MISSING:
                out[key] = copied
        return out
    if isinstance(value, (list, tuple)):
        if len(value) > 10_000:
            return _MISSING
        items = []
        for item in value:
            copied = copy_config_value(item, _depth + 1)
            if copied is _MISSING:
                return _MISSING
            items.append(copied)
        return items
    return _MISSING


def judged_config_mapping(value: Any) -> Dict[Any, Any]:
    """Stored config mapping read face: plain judged copy or {}."""
    if not isinstance(value, dict):
        return {}
    copied = copy_config_value(value)
    return copied if isinstance(copied, dict) else {}


def judged_env_text(value: Any, *, line: bool = False) -> Optional[str]:
    """Env text write/read face: real bounded text or None."""
    if not isinstance(value, str):
        return None
    if len(value) > (MAX_ENV_LINE if line else MAX_CONFIG_TEXT):
        return None
    return value


def judged_env_entries(
        values: Any) -> Dict[str, str]:
    """Parsed env entries: bounded real key/value strings only."""
    if not isinstance(values, dict) or len(values) > MAX_ENV_ENTRIES:
        return {}
    out: Dict[str, str] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not key or len(key) > 256:
            continue
        if not isinstance(value, str) or len(value) > MAX_ENV_LINE:
            continue
        out[key] = value
    return out


def parse_json_config_mapping(content: Any) -> Optional[Dict[str, Any]]:
    """JSON config file: bounded mapping, duplicate keys rejected.

    Duplicate keys last-wins would silently shadow an earlier
    setting (same defect class yaml_value rejects); unbounded
    content is refused before parsing.
    """
    import json

    if not isinstance(content, str) or len(content) > MAX_CONFIG_TEXT:
        return None

    def _no_duplicates(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate config key")
            out[key] = value
        return out

    try:
        parsed = json.loads(content, object_pairs_hook=_no_duplicates)
    except (ValueError, RecursionError):
        return None
    if not isinstance(parsed, dict):
        return None
    copied = copy_config_value(parsed)
    return copied if isinstance(copied, dict) else None
