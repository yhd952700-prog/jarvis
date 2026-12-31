"""技能 metadata 判定唯一权威（metadata-check 20261227，
续批 b 同日）。

首批：metadata / raw_frontmatter 原样落盘（secret 键明文、
二十万字无界、非 JSON 裸崩、别名回写）已判定，委托
log_value.judged_jsonable 有界 JSON 副本 + secret 键剥离。

续批 b 残留（探针实证）：良性键下 secret 形值与 secret 形
键名仍明文落盘；bidi/surrogate/控制符文本骑行且 surrogate
使 utf-8 编码裸崩；evil str/int 子类钩子造 key/keep；
每节点有界但总量无界（64 键 x 200 项 x 2000 字 = 25MB）；
set_metadata 合并逐批增长键数（320 键读回只剩 64）；
append keep=1000 读回只剩 200（items 上限不一致）。
本模块补：secret 形键/值丢弃、不安全文本读 None、exact
key/keep、总量字符/节点预算、合并拒超键、追加按预算淘汰
最旧行且 keep 与读回一致。存量坏行读面清洗不回写不删。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import json
import unicodedata
from typing import Any, Optional

from src.common.journal_value import log_field_key_or_none
from src.common.log_value import judged_jsonable
from src.common.session_value import secret_shaped_text
from src.common.policy_value import int_in_range_or_default

__all__ = [
    "metadata_appended_or_none", "metadata_key_or_none",
    "metadata_keep_or_none", "metadata_merged_or_none",
    "metadata_or_empty", "metadata_updates_or_none",
]

MAX_METADATA_KEEP = 1000
MAX_METADATA_KEYS = 64
MAX_METADATA_TEXT = 2000
MAX_METADATA_ITEMS = 1000
MAX_METADATA_TOTAL_CHARS = 131072
MAX_METADATA_NODES = 16384


def _unsafe(text: str) -> bool:
    return any(
        unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
        and ch not in "\n\t"
        for ch in text)


def _bound(value, budget):
    """Bounded plain copy under a total char/node budget.

    Input is judged_jsonable output (exact plain types only),
    so no subclass hooks can run here.
    """
    if budget[1] <= 0:
        return None
    budget[1] -= 1
    if isinstance(value, str):
        if budget[0] <= 0:
            return None
        text = value[:MAX_METADATA_TEXT]
        if _unsafe(text) or secret_shaped_text(text):
            return None
        if len(text) > budget[0]:
            text = text[:max(budget[0], 0)]
        budget[0] -= len(text)
        return text
    if type(value) is list:
        return [_bound(v, budget)
                for v in value[:MAX_METADATA_ITEMS]]
    if isinstance(value, dict):
        out = {}
        for key, item in list(value.items())[:MAX_METADATA_KEYS]:
            if _unsafe(key) or secret_shaped_text(key):
                continue
            if len(key) > budget[0]:
                continue
            budget[0] -= len(key)
            out[key] = _bound(item, budget)
        return out
    return value


def _bounded(value):
    return _bound(value, [
        MAX_METADATA_TOTAL_CHARS, MAX_METADATA_NODES])


def _within_budget(value: Any) -> bool:
    """Input occurrence budget: a shared-DAG input must not
    expand exponentially inside judged_jsonable. Stored
    content only; subclass hooks never run."""
    nodes = 0
    chars = 0
    stack = [value]
    while stack:
        item = stack.pop()
        nodes += 1
        if nodes > MAX_METADATA_NODES:
            return False
        if isinstance(item, str):
            chars += min(str.__len__(item), MAX_METADATA_TEXT)
            if chars > MAX_METADATA_TOTAL_CHARS:
                return False
        elif isinstance(item, dict):
            for key in dict.keys(item):
                if isinstance(key, str):
                    chars += min(str.__len__(key), 128)
                stack.append(dict.__getitem__(item, key))
            if chars > MAX_METADATA_TOTAL_CHARS:
                return False
        elif type(item) in (list, tuple):
            base = list if type(item) is list else tuple
            stack.extend(
                base.__getitem__(item, i)
                for i in range(min(base.__len__(item),
                                   MAX_METADATA_ITEMS)))
    return True


def metadata_or_empty(value: Any) -> dict:
    """Stored/create metadata: judged bounded copy, garbage {}."""
    if not isinstance(value, dict) or not _within_budget(value):
        return {}
    cleaned = judged_jsonable(value)
    return _bounded(cleaned) if isinstance(cleaned, dict) else {}


def metadata_key_or_none(value: Any) -> Optional[str]:
    """Metadata key: exact bounded single-line token, else None.

    A str subclass (evil __eq__/__hash__) and a secret-shaped
    key name never name a metadata slot.
    """
    if type(value) is not str or secret_shaped_text(value):
        return None
    return log_field_key_or_none(value)


def metadata_updates_or_none(value: Any) -> Optional[dict]:
    """set_metadata updates: dict with judged keys, else None.

    Keys are read from stored dict content (evil __iter__
    never runs); a garbage key refuses the whole update so a
    caller never half-applies.
    """
    if not isinstance(value, dict) or not _within_budget(value):
        return None
    for key in list(dict.keys(value)):
        if metadata_key_or_none(key) is None:
            return None
    return metadata_or_empty(value)


def metadata_merged_or_none(stock: Any, updates: Any) -> Optional[dict]:
    """Merged metadata, or None if the merge would silently
    lose keys/values to the bounds (caller refuses whole)."""
    judged_updates = metadata_updates_or_none(updates)
    if judged_updates is None:
        return None
    merged = {**metadata_or_empty(stock), **judged_updates}
    if len(merged) > MAX_METADATA_KEYS:
        return None
    return merged if _bounded(merged) == merged else None


def metadata_appended_or_none(
        stock: Any, key: Any, item: Any, keep: Any) -> Optional[dict]:
    """Metadata with item appended to key's list (tail keep).

    Oldest rows evict first when the total budget binds, so
    what appends is what reads back; None refuses whole.
    """
    judged_key = metadata_key_or_none(key)
    judged_keep = metadata_keep_or_none(keep)
    if judged_key is None or judged_keep is None \
            or not isinstance(item, dict):
        return None
    metadata = metadata_or_empty(stock)
    stored = metadata.get(judged_key)
    rows = [r for r in stored if type(r) is dict] \
        if type(stored) is list else []
    rows.append(metadata_or_empty(item))
    rows = rows[-judged_keep:]
    while rows:
        candidate = {**metadata, judged_key: rows}
        if _bounded(candidate) == candidate:
            return candidate
        size = len(json.dumps(candidate, ensure_ascii=False))
        excess = size - MAX_METADATA_TOTAL_CHARS
        if excess > 0 and len(rows) > 1:
            avg = max(size // len(rows), 1)
            drop = min(len(rows) - 1, excess // avg + 1)
            rows = rows[drop:]
        else:
            rows = rows[1:]
    return None


def metadata_keep_or_none(value: Any) -> Optional[int]:
    """append keep: exact int in [1, 1000], bool/subclass refuse."""
    return int_in_range_or_default(value, 1, MAX_METADATA_KEEP, None)
