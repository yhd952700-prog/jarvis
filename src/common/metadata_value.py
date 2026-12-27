"""技能 metadata 判定唯一权威（metadata-check 20261227）。

技能记录的 metadata / raw_frontmatter 此前原样落盘：secret
键明文进文件、二十万字无界、非 JSON 值写盘时 TypeError
裸崩、调用方 dict 别名回写记录、篡改存量在下次写时原样
保留。判定委托 log_value.judged_jsonable（有界 JSON 副本、
secret 键递归剥离、非 JSON 读 None），本模块只判技能面
形状：metadata 须 dict（None 读空）、key 有界单行、append
条目须 dict 且 keep 为真整数。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.journal_value import log_field_key_or_none
from src.common.log_value import judged_jsonable

__all__ = [
    "metadata_key_or_none", "metadata_keep_or_none",
    "metadata_or_empty", "metadata_updates_or_none",
]

MAX_METADATA_KEEP = 1000
MAX_METADATA_KEYS = 64
MAX_METADATA_TEXT = 2000
MAX_METADATA_ITEMS = 200


def _bound(value):
    if isinstance(value, str):
        return value[:MAX_METADATA_TEXT]
    if isinstance(value, list):
        return [_bound(v) for v in value[:MAX_METADATA_ITEMS]]
    if isinstance(value, dict):
        return {k: _bound(v) for k, v in
                list(value.items())[:MAX_METADATA_KEYS]}
    return value


def metadata_or_empty(value: Any) -> dict:
    """Stored/create metadata: judged bounded copy, garbage {}."""
    if not isinstance(value, dict):
        return {}
    cleaned = judged_jsonable(value)
    return _bound(cleaned) if isinstance(cleaned, dict) else {}


def metadata_key_or_none(value: Any) -> Optional[str]:
    """Metadata key: bounded single-line token, else None."""
    return log_field_key_or_none(value)


def metadata_updates_or_none(value: Any) -> Optional[dict]:
    """set_metadata updates: dict with judged keys, else None.

    Values are judged copies (secret keys dropped, non-JSON
    reads None); a garbage key refuses the whole update so a
    caller never half-applies.
    """
    if not isinstance(value, dict):
        return None
    for key in value:
        if metadata_key_or_none(key) is None:
            return None
    return metadata_or_empty(value)


def metadata_keep_or_none(value: Any) -> Optional[int]:
    """append keep: true int in [1, 1000], bool/str refuse."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= MAX_METADATA_KEEP else None
