"""YAML config parse judgement sole authority (yaml-check 20261227).

Every config YAML read goes through here: bounded bytes, SafeLoader
only, anchor aliases rejected (alias-expansion / billion-laughs
surface, same rule skill frontmatter already enforced), duplicate
mapping keys rejected (last-wins silently flipped auto_start in
probe), node count/depth capped, errors neutral (parser messages
echo file content, secrets included). Environment names that become
``config/{env}.yaml`` paths are judged here too, so APP_ENV can
never traverse out of the config directory.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import os
import re
import unicodedata
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Dict, Optional

import yaml
from src.common.policy_value import int_in_range_or_none

__all__ = [
    "MAX_YAML_BYTES",
    "environment_name",
    "parse_yaml_text",
    "parse_yaml_mapping",
    "read_yaml_mapping",
    "read_yaml_text_bounded",
]

MAX_YAML_BYTES = 1024 * 1024
_MAX_CAP = 64 * 1024 * 1024
_MAX_NODES = 200_000
_MAX_DEPTH = 100
_MAX_KEY_CHARS = 4096
_MAX_NUM_CHARS = 64
_ENV_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_PLAIN_TAGS = frozenset(
    "tag:yaml.org,2002:" + name
    for name in ("map", "seq", "str", "int", "float", "bool", "null"))
_NONFINITE = frozenset({".nan", ".inf", "+.inf", "-.inf"})


def _judged_max_bytes(value: Any) -> Optional[int]:
    # Exact bounded cap (yaml-check-b): an evil-int cap compared
    # False against every size and silently widened the bound;
    # bool/astronomical caps are garbage, not caller intent.
    return int_in_range_or_none(value, 1, _MAX_CAP)


def environment_name(value: Any, default: str = "development") -> str:
    """APP_ENV judgement: bounded slug, else the default. Never a path.

    Exact str only and raw length first (yaml-check-b): a str
    subclass strip()/lower() forged "production" from a traversal
    string, a garbage default was returned verbatim as the path
    segment, and megabyte whitespace was strip-scanned whole.
    """
    fallback = "development"
    if type(default) is str and len(default) <= 128:
        cand = default.strip().lower()
        if _ENV_RE.match(cand):
            fallback = cand
    if type(value) is not str or len(value) > 128:
        return fallback
    name = value.strip().lower()
    return name if _ENV_RE.match(name) else fallback


def _check_key(key_node: Any) -> str:
    """Mapping keys: exact plain strings only (yaml-check-b).

    Semantic duplicates (on/yes, 1/0x1, 1/true, ~/null) collapsed
    last-wins in the constructed dict because only exact-string
    markers were compared; merge keys injected entries silently.
    Non-string keys are dead weight no config consumer can read.
    """
    if getattr(key_node, "tag", "") != "tag:yaml.org,2002:str":
        raise ValueError("yaml mapping key must be a string")
    key = getattr(key_node, "value", None)
    if type(key) is not str or len(key) > _MAX_KEY_CHARS:
        raise ValueError("yaml mapping key too large")
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           for ch in key):
        raise ValueError("yaml mapping key is not plain text")
    # ci49: a mapping key is a field name (``api_key:`` in a
    # capability registry is vocabulary); only an actual
    # credential value used as a key refuses.
    from .grant_value import _split_secret
    from .redaction import contains_secret

    if contains_secret(key) or _split_secret(key):
        raise ValueError("yaml mapping key is secret-shaped")
    return key


def _check_node(node: Any, seen: set, depth: int, counter: list) -> None:
    if id(node) in seen:
        raise ValueError("yaml aliases are not allowed")
    seen.add(id(node))
    counter[0] += 1
    if counter[0] > _MAX_NODES or depth > _MAX_DEPTH:
        raise ValueError("yaml document too large")
    tag = getattr(node, "tag", "")
    if tag not in _PLAIN_TAGS:
        # timestamp/binary/set/omap/merge/python tags construct
        # datetime/bytes/set/tuple values downstream JSON and
        # config consumers crash on; plain shapes only.
        raise ValueError("yaml tag is not a plain shape")
    value = getattr(node, "value", None)
    if tag in ("tag:yaml.org,2002:int", "tag:yaml.org,2002:float"):
        if type(value) is not str or len(value) > _MAX_NUM_CHARS:
            raise ValueError("yaml number too large")
        if value.strip().lower() in _NONFINITE:
            raise ValueError("yaml number is not finite")
    if type(value) is list:
        keys = set()
        for item in value:
            if type(item) is tuple:
                key_node, val_node = item
                key = _check_key(key_node)
                if key in keys:
                    raise ValueError("duplicate yaml key")
                keys.add(key)
                _check_node(key_node, seen, depth + 1, counter)
                _check_node(val_node, seen, depth + 1, counter)
            else:
                _check_node(item, seen, depth + 1, counter)


def parse_yaml_text(text: Any, *, max_bytes: int = MAX_YAML_BYTES) -> Any:
    """Parse YAML text fail-closed; neutral ValueError, no echo."""
    cap = _judged_max_bytes(max_bytes)
    if cap is None:
        raise ValueError("yaml size cap is not judged")
    if type(text) in (bytes, bytearray):
        raw = bytes(text)
        if len(raw) > cap:
            raise ValueError("yaml document too large")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("yaml document is not utf-8") from None
    if type(text) is not str:
        raise ValueError("yaml document must be text")
    try:
        size = len(text.encode("utf-8"))
    except UnicodeEncodeError:
        raise ValueError("yaml document is not utf-8") from None
    if size > cap:
        raise ValueError("yaml document too large")
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)(text)
    try:
        node = loader.get_single_node()
        if node is None:
            return None
        _check_node(node, set(), 0, [0])
        return loader.construct_document(node)
    except ValueError as exc:
        if str(exc).startswith(("yaml ", "duplicate yaml")):
            raise
        raise ValueError("yaml parse failed: ValueError") from None
    except Exception as exc:
        raise ValueError(f"yaml parse failed: {type(exc).__name__}") from None
    finally:
        loader.dispose()


def parse_yaml_mapping(text: Any, *, max_bytes: int = MAX_YAML_BYTES) -> Dict[str, Any]:
    """Mapping document or empty; non-mapping is a neutral error."""
    document = parse_yaml_text(text, max_bytes=max_bytes)
    if document is None:
        return {}
    if not isinstance(document, dict):
        raise ValueError(
            f"yaml top level must be a mapping, got {type(document).__name__}")
    return document


def read_yaml_text_bounded(path: Any, *, max_bytes: int = MAX_YAML_BYTES) -> Optional[str]:
    """Bounded UTF-8 read: stat first, never whole-read an unbounded file.

    Exact str/Path only, no symlink file or directory component
    (yaml-check-b): an evil PathLike __fspath__ and a planted
    config symlink both read arbitrary files as config.
    """
    cap = _judged_max_bytes(max_bytes)
    if cap is None or type(path) not in (str, Path, PosixPath, WindowsPath):
        return None
    try:
        p = Path(path)
        if len(str(p)) > 4096:
            return None
        probe = p if p.is_absolute() else Path.cwd() / p
        parts = probe.parts
        for i in range(2, len(parts) + 1):
            if os.path.islink(os.path.join(*parts[:i])):
                return None
        if not p.is_file() or p.stat().st_size > cap:
            return None
        with p.open("rb") as fh:
            raw = fh.read(cap + 1)
    except (OSError, TypeError, ValueError):
        return None
    if len(raw) > cap:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def read_yaml_mapping(path: Any, *, max_bytes: int = MAX_YAML_BYTES) -> Dict[str, Any]:
    """Config file mapping; missing/oversize/malformed reads empty."""
    text = read_yaml_text_bounded(path, max_bytes=max_bytes)
    if text is None:
        return {}
    try:
        return parse_yaml_mapping(text, max_bytes=max_bytes)
    except ValueError:
        return {}
