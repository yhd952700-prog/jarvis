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
import unicodedata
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
MAX_CONFIG_NODES = 50_000
MAX_CONFIG_CHARS = 4_194_304


def _judged_bound(value: Any, maximum: int) -> Optional[int]:
    # Exact bounded cap/limit: garbage caps crashed comparisons and
    # an astronomical limit silently widened every bound (e).
    if type(value) is not int or not 0 <= value <= maximum:
        return None
    return value


def _unsafe(text: str) -> bool:
    return any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
               for ch in text)


def _secret_shaped(text: str) -> bool:
    from .session_value import secret_shaped_text

    return secret_shaped_text(text)


def text_or_none(value: Any, cap: int = 500) -> Optional[str]:
    """Real single-line text within cap, else None (never repr)."""
    judged_cap = _judged_bound(cap, MAX_CONFIG_TEXT)
    if judged_cap is None or judged_cap == 0 or type(value) is not str:
        return None
    if len(value) > judged_cap + 4096:
        # Raw length first: giant padding was strip-scanned unbounded.
        return None
    if len(value.strip()) > judged_cap:
        return None
    text = single_line_text(value, judged_cap)
    if not text and value.strip():
        # Secret-shaped text reads empty in policy_value; a config
        # label that was present but secret-shaped is garbage, not
        # an empty label.
        return None
    return text


def text_or_empty(value: Any, cap: int = 500) -> str:
    text = text_or_none(value, cap)
    return text if text is not None else ""


def entries_or_none(value: Any, *, limit: int = 200,
                    cap: int = 128) -> Optional[List[str]]:
    """Write-face list: real list of real short strings, deduped."""
    judged_limit = _judged_bound(limit, 10_000)
    judged_cap = _judged_bound(cap, 4096)
    if judged_limit is None or judged_cap is None or judged_cap == 0:
        return None
    if value is None:
        return []
    if type(value) is not list or len(value) > judged_limit:
        return None
    out: List[str] = []
    seen = set()
    for item in value:
        text = text_or_none(item, judged_cap)
        if not text:
            return None
        if text not in seen:
            seen.add(text)
            out.append(text)
    return out


def stored_entries(value: Any) -> List[str]:
    """Read-face list: stored list of real strings; a bare stored
    string is ONE entry (never substring-matched); garbage reads
    empty so it grants/disables nothing."""
    if type(value) is str:
        text = text_or_none(value, 128)
        return [text] if text else []
    if type(value) is not list:
        return []
    out: List[str] = []
    for item in value[:1000]:
        text = text_or_none(item, 128)
        if text and text not in out:
            out.append(text)
    return out


def key_or_none(value: Any) -> Optional[str]:
    """Config key: real bounded string, else None."""
    if type(value) is not str or not value or len(value) > 256:
        return None
    if _unsafe(value) or _secret_shaped(value):
        return None
    return value


_MISSING = object()


def copy_config_value(value: Any, _depth: int = 0,
                      _budget: Any = None) -> Any:
    """Plain-data deep copy; evil/non-plain values read missing.

    Config legitimately holds only JSON/YAML plain data. Anything
    else (custom objects, sets, non-finite floats, over-deep or
    over-wide containers) is dropped rather than deepcopied, so a
    tampered store can neither crash nor echo through a read face,
    and callers can never mutate the live config through a result.
    Exact types only (evil container hooks never run); the whole
    tree shares one node/char budget so a shared DAG cannot expand
    exponentially and many large strings cannot total unbounded.
    Secret-shaped VALUES stay (provider keys are legitimate
    config); secret/unsafe-shaped KEYS are not identifiers.
    """
    if type(_depth) is not int or not 0 <= _depth <= 32:
        return _MISSING
    if _budget is None:
        _budget = [MAX_CONFIG_NODES, MAX_CONFIG_CHARS]
    if type(_budget) is not list or len(_budget) != 2:
        return _MISSING
    _budget[0] -= 1
    if _budget[0] < 0:
        return _MISSING
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10**18 else _MISSING
    if type(value) is float:
        return value if math.isfinite(value) else _MISSING
    if type(value) is str:
        _budget[1] -= len(value)
        if _budget[1] < 0 or len(value) > MAX_CONFIG_TEXT:
            return _MISSING
        return value
    if _depth > 32:
        return _MISSING
    if type(value) is dict:
        if len(value) > 10_000:
            return _MISSING
        out: Dict[Any, Any] = {}
        for key, item in value.items():
            if type(key) is str:
                _budget[1] -= len(key)
                if _budget[1] < 0:
                    return _MISSING
                if len(key) > 1024 or _unsafe(key) \
                        or _secret_shaped(key):
                    continue
            elif type(key) is not int or abs(key) > 10**18:
                continue
            copied = copy_config_value(item, _depth + 1, _budget)
            if copied is _MISSING:
                # A budget/depth failure poisons the whole copy:
                # silently dropping the tail would present a
                # truncated config as complete. Plain evil leaves
                # inside a dict were historically dropped, so only
                # propagate when the budget is exhausted.
                if _budget[0] < 0 or _budget[1] < 0:
                    return _MISSING
                continue
            out[key] = copied
        return out
    if type(value) is list or type(value) is tuple:
        if len(value) > 10_000:
            return _MISSING
        items = []
        for item in value:
            copied = copy_config_value(item, _depth + 1, _budget)
            if copied is _MISSING:
                return _MISSING
            items.append(copied)
        return items
    return _MISSING


def judged_config_mapping(value: Any) -> Dict[Any, Any]:
    """Stored config mapping read face: plain judged copy or {}."""
    if type(value) is not dict:
        return {}
    copied = copy_config_value(value)
    return copied if isinstance(copied, dict) else {}


def judged_env_text(value: Any, *, line: bool = False) -> Optional[str]:
    """Env text write/read face: real bounded text or None."""
    if type(value) is not str:
        return None
    if len(value) > (MAX_ENV_LINE if line else MAX_CONFIG_TEXT):
        return None
    if any(unicodedata.category(ch) == "Cs"
           or (unicodedata.category(ch) == "Cc"
               and ch not in "\n\r\t")
           for ch in value):
        return None
    return value


def judged_env_entries(
        values: Any) -> Dict[str, str]:
    """Parsed env entries: bounded real key/value strings only."""
    if type(values) is not dict:
        return {}
    # env-check: garbage-prefix rows must not hide real rows;
    # bounded scan collects judged entries to the cap.  Exact
    # env-name shape (env_value) rejects shadow keys, and a
    # case-variant duplicate (same name on Windows) is dropped
    # after the first judged spelling.
    from itertools import islice
    from .env_value import judged_env_name
    out: Dict[str, str] = {}
    seen_casefold = set()
    for key, value in islice(values.items(), 100_000):
        if len(out) >= MAX_ENV_ENTRIES:
            break
        if judged_env_name(key) is None:
            continue
        if key.casefold() in seen_casefold:
            continue
        if type(value) is not str or len(value) > MAX_ENV_LINE:
            continue
        if judged_env_text(value, line=True) is None:
            continue
        from .env_value import env_text_unsafe
        if env_text_unsafe(value):
            continue
        seen_casefold.add(key.casefold())
        out[key] = value
    return out


def parse_json_config_mapping(content: Any) -> Optional[Dict[str, Any]]:
    """JSON config file: bounded mapping, duplicate keys rejected.

    Duplicate keys last-wins would silently shadow an earlier
    setting (same defect class yaml_value rejects); unbounded
    content is refused before parsing.
    """
    import json

    if type(content) is not str or len(content) > MAX_CONFIG_TEXT:
        return None

    def _no_duplicates(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate config key")
            out[key] = value
        return out

    def _no_nonfinite(name: str) -> Any:
        raise ValueError("non-finite config number")

    try:
        parsed = json.loads(content, object_pairs_hook=_no_duplicates,
                            parse_constant=_no_nonfinite)
    except (ValueError, RecursionError):
        return None
    if type(parsed) is not dict:
        return None
    copied = copy_config_value(parsed)
    return copied if isinstance(copied, dict) else None
