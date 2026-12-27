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
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"limit 须正整数：{value!r}")
    return value


def excerpt_text(value: Any, limit: int | None = None) -> str:
    if not isinstance(value, str):
        return ""
    if limit is not None:
        return value[:excerpt_limit(limit)]
    return value


def rendered_text(value: Any) -> str:
    """WordPress title/content/excerpt：裸串或 {rendered, raw}。"""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("rendered", "raw"):
            if isinstance(value.get(key), str):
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
    if not isinstance(value, (list, tuple)):
        return []
    return [v for v in value
            if isinstance(v, int) and not isinstance(v, bool)]


def clean_extra(value: Any) -> dict[str, Any]:
    """extra 深拷贝并剔敏感键，防 approval/token 骑行落记录。"""
    if not isinstance(value, dict):
        return {}
    out = copy.deepcopy(value)
    stack = [out]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for key in list(cur):
                if isinstance(key, str) and key.lower() in _SENSITIVE:
                    del cur[key]
                else:
                    stack.append(cur[key])
        elif isinstance(cur, list):
            stack.extend(cur)
    return out
