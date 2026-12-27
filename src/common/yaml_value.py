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

import re
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

__all__ = [
    "MAX_YAML_BYTES",
    "environment_name",
    "parse_yaml_text",
    "parse_yaml_mapping",
    "read_yaml_mapping",
    "read_yaml_text_bounded",
]

MAX_YAML_BYTES = 1024 * 1024
_MAX_NODES = 200_000
_MAX_DEPTH = 100
_ENV_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def environment_name(value: Any, default: str = "development") -> str:
    """APP_ENV judgement: bounded slug, else the default. Never a path."""
    if not isinstance(value, str):
        return default
    name = value.strip().lower()
    return name if _ENV_RE.match(name) else default


def _check_node(node: Any, seen: set, depth: int, counter: list) -> None:
    if id(node) in seen:
        raise ValueError("yaml aliases are not allowed")
    seen.add(id(node))
    counter[0] += 1
    if counter[0] > _MAX_NODES or depth > _MAX_DEPTH:
        raise ValueError("yaml document too large")
    value = getattr(node, "value", None)
    if isinstance(value, list):
        keys = set()
        for item in value:
            if isinstance(item, tuple):
                key_node, val_node = item
                key = getattr(key_node, "value", None)
                tag = getattr(key_node, "tag", "")
                marker = (tag, key) if isinstance(key, str) else None
                if marker is not None:
                    if marker in keys:
                        raise ValueError("duplicate yaml key")
                    keys.add(marker)
                _check_node(key_node, seen, depth + 1, counter)
                _check_node(val_node, seen, depth + 1, counter)
            else:
                _check_node(item, seen, depth + 1, counter)


def parse_yaml_text(text: Any, *, max_bytes: int = MAX_YAML_BYTES) -> Any:
    """Parse YAML text fail-closed; neutral ValueError, no echo."""
    if isinstance(text, (bytes, bytearray)):
        raw = bytes(text)
        if len(raw) > max_bytes:
            raise ValueError("yaml document too large")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("yaml document is not utf-8") from None
    if not isinstance(text, str):
        raise ValueError("yaml document must be text")
    if len(text.encode("utf-8", "ignore")) > max_bytes:
        raise ValueError("yaml document too large")
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)(text)
    try:
        node = loader.get_single_node()
        if node is None:
            return None
        _check_node(node, set(), 0, [0])
        return loader.construct_document(node)
    except ValueError:
        raise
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
    """Bounded UTF-8 read: stat first, never whole-read an unbounded file."""
    try:
        p = Path(path)
        if not p.is_file() or p.stat().st_size > max_bytes:
            return None
        with p.open("rb") as fh:
            raw = fh.read(max_bytes + 1)
    except (OSError, TypeError, ValueError):
        return None
    if len(raw) > max_bytes:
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
