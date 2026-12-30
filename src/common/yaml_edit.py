"""YAML config edit single exit (round-trip, comments preserved).

Backed by ruamel.yaml (MIT) used directly as a library -- no YAML
parser/emitter reimplemented here.  Read-only config parsing stays
with ``src.common.yaml_value`` (PyYAML SafeLoader authority); this
module only edits an existing mapping document in place so comments,
key order and quoting survive, which a load/dump through the read
authority would destroy.

Fail-closed (upstream pitfalls probed 2026-12-30, ruamel.yaml
0.19.1): a ``!!python/object`` tag is silently degraded to a plain
list by the round-trip loader and custom ``!tag`` scalars ride
through, so the composed node tree is walked first and only core
YAML tags (map/seq/str/int/float/bool/null/timestamp) are allowed;
duplicate keys, multi-document streams, non-mapping roots, missing
or non-mapping parents, oversized input and non-scalar/unbounded
values all return ``None`` instead of a guessed edit.  The final
key may be new (config keys get added); parent structure is never
invented.
"""

from __future__ import annotations

import io
import math

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap

_MAX_TEXT = 1024 * 1024
_MAX_KEYS = 8
_MAX_KEY_LEN = 128
_MAX_NODES = 10000
_MAX_DEPTH = 32
_ALLOWED_TAGS = frozenset(
    "tag:yaml.org,2002:" + name
    for name in ("map", "seq", "str", "int", "float", "bool",
                 "null", "timestamp")
)


def _tags_ok(node: object) -> bool:
    seen: set[int] = set()
    stack: list[tuple[object, int]] = [(node, 0)]
    count = 0
    while stack:
        current, depth = stack.pop()
        if depth > _MAX_DEPTH or id(current) in seen:
            return False
        seen.add(id(current))
        count += 1
        if count > _MAX_NODES:
            return False
        if getattr(current, "tag", None) not in _ALLOWED_TAGS:
            return False
        value = getattr(current, "value", None)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, tuple):
                    stack.extend((part, depth + 1) for part in item)
                else:
                    stack.append((item, depth + 1))
    return True


def _value_ok(value: object, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if value is None or isinstance(value, bool):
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


def edit_yaml_mapping_value(
        text: object, keys: object, value: object) -> str | None:
    """Set ``keys`` path in a YAML mapping document, or ``None``."""
    if not isinstance(text, str) or not 0 < len(text) <= _MAX_TEXT:
        return None
    if not isinstance(keys, (tuple, list)) or not 1 <= len(keys) <= _MAX_KEYS:
        return None
    if not all(isinstance(k, str) and 0 < len(k) <= _MAX_KEY_LEN
               for k in keys):
        return None
    if not _value_ok(value):
        return None
    yaml = YAML(typ="rt")
    yaml.preserve_quotes = True
    try:
        if not _tags_ok(yaml.compose(text)):
            return None
        data = yaml.load(text)
    except Exception:
        return None
    if not isinstance(data, CommentedMap):
        return None
    node = data
    for key in keys[:-1]:
        node = node.get(key) if isinstance(node, CommentedMap) else None
        if not isinstance(node, CommentedMap):
            return None
    try:
        node[keys[-1]] = value
        out = io.StringIO()
        yaml.dump(data, out)
    except Exception:
        return None
    result = out.getvalue()
    return result if result else None
