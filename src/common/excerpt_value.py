"""摘录形状唯一权威（excerpt-check 20261226）。

摘录/标题/结果文本只认真字符串：容器、数字、布尔一律读空，
绝不 repr 骑行进简报、搜索结果或适配器记录；上限须正整数。
WordPress rendered/raw、Confluence excerpt、编排上游结果、
llm_support 句界截断、files snippet 共用本判定，不各写一份。
存量坏行读面清洗不回写（删数据待 Hughes 批）。
"""

from __future__ import annotations

import copy
import re
from typing import Any

__all__ = [
    "clean_extra",
    "excerpt_limit",
    "excerpt_text",
    "int_or_zero",
    "int_list",
    "rendered_text",
    "shorten_excerpt",
]

_SENSITIVE = {"approval_id", "token", "access_token", "api_key",
              "password", "secret", "authorization"}


def excerpt_limit(value: Any) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"limit 须正整数：{value if type(value) is int and abs(value) < 10**18 else type(value).__name__}")
    return value


def excerpt_text(value: Any, limit: int | None = None) -> str:
    if not isinstance(value, str):
        return ""
    if limit is not None:
        return value[:excerpt_limit(limit)]
    return value


_RENDERED_MAX = 1_000_000
_BIDI = frozenset(
    [0x061C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D,
     0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF])


def _rendered_ok(text: Any) -> bool:
    # caption-check: evil dict/str subclasses crashed the read
    # surface with secret text; unbounded/surrogate/bidi/C1
    # captions rode into records. Plain exact text only.
    return type(text) is str and len(text) <= _RENDERED_MAX \
        and not any(0xD800 <= ord(ch) <= 0xDFFF
                    or 0x7F <= ord(ch) <= 0x9F
                    or ord(ch) in _BIDI for ch in text)


def rendered_text(value: Any) -> str:
    """WordPress title/content/excerpt：裸串或 {rendered, raw}。"""
    if _rendered_ok(value):
        return value
    if type(value) is dict:
        for key in ("rendered", "raw"):
            if _rendered_ok(value.get(key)):
                return value[key]
    return ""


def shorten_excerpt(text: Any, limit: int = 220) -> str:
    """句界截断；非文本读空，上限垃圾拒绝。"""
    limit = excerpt_limit(limit)
    cleaned = re.sub(r"\s+", " ", excerpt_text(text)).strip()
    if len(cleaned) <= limit:
        return cleaned
    head = cleaned[:limit]
    cut = max(head.rfind(ch) for ch in "。！？；!?;\n")
    if cut > 0:
        return head[:cut + 1].strip()
    cut = max(head.rfind(ch) for ch in "，,、：: ")
    if cut > 0:
        return head[:cut].rstrip("，,、：: ") + "…"
    return head.rstrip()


def int_or_zero(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(
        value, bool) else 0


def int_list(value: Any) -> list[int]:
    if type(value) not in (list, tuple):
        return []
    return [v for v in value
            if type(v) is int]


def clean_extra(value: Any) -> dict[str, Any]:
    """extra 深拷贝并剔敏感键，防 approval/token 骑行落记录。"""
    if type(value) is not dict:
        return {}
    try:
        out = copy.deepcopy(value)
    except Exception:
        return {}
    # deepcopy preserves cycles/sharing, so the strip walk must
    # refuse cycles (active path) and bound expanded visits --
    # a cyclic extra hung this walk forever and a doubling DAG
    # expanded exponentially (ci-check-cluster-a25).
    stack: list[tuple[Any, bool]] = [(out, False)]
    active: set[int] = set()
    visits = 0
    while stack:
        cur, exiting = stack.pop()
        if exiting:
            active.discard(id(cur))
            continue
        visits += 1
        if visits > 100_000:
            return {}
        if type(cur) is dict:
            if id(cur) in active:
                return {}
            active.add(id(cur))
            stack.append((cur, True))
            for key in list(cur):
                if type(key) is str and key.lower() in _SENSITIVE:
                    del cur[key]
                else:
                    stack.append((cur[key], False))
        elif type(cur) is list:
            if id(cur) in active:
                return {}
            active.add(id(cur))
            stack.append((cur, True))
            stack.extend((item, False) for item in cur)
    return out
