"""分片适配层输入形状唯一权威（chunking-check 20261226）。

分片判定本身归 TS 核心（knowledge.chunk / batch.chunked），
本模块只判 Python 适配层入口形状：文本必须真字符串
（None 读空、与既有行为一致），页码正整数，标题路径
字符串序列，摘录上限正整数。垃圾在入口拒绝，绝不
repr 骑行进 chunk 记录/元数据，也不在深处裸崩。
"""

from __future__ import annotations

import sys
from typing import Any

__all__ = [
    "MAX_BATCH_SIZE",
    "chunking_error_parts",
    "judged_chunking_method",
    "judged_chunking_params",
    "judged_chunking_space",
    "excerpt_limit_or_raise",
    "heading_path_or_raise",
    "index_or_raise",
    "page_or_raise",
    "pages_or_raise",
    "paged_input_or_raise",
    "text_or_raise",
]

#: more-itertools/islice 可接受的批大小上限。
MAX_BATCH_SIZE = sys.maxsize


def text_or_raise(value: Any, name: str = "text") -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise TypeError(f"{name} 须字符串：{type(value).__name__}")
    return value


def page_or_raise(value: Any, name: str = "page") -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} 须正整数：{value if type(value) is int and abs(value) < 10**18 else type(value).__name__}")
    return value


def pages_or_raise(value: Any) -> tuple[int, ...]:
    if isinstance(value, (str, bytes)) or type(value) not in (tuple, list):
        raise TypeError(f"pages 须页码序列：{type(value).__name__}")
    return tuple(page_or_raise(page, "pages") for page in value)


def heading_path_or_raise(value: Any) -> tuple[str, ...]:
    if isinstance(value, (str, bytes)) or type(value) not in (tuple, list):
        raise TypeError(
            f"heading_path 须字符串序列：{type(value).__name__}")
    for title in value:
        if not isinstance(title, str):
            raise TypeError(
                f"heading_path 须字符串序列：{type(title).__name__}")
    return tuple(value)


def index_or_raise(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"index 须非负整数：{value if type(value) is int and abs(value) < 10**18 else type(value).__name__}")
    return value


def excerpt_limit_or_raise(value: Any) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"limit 须正整数：{value if type(value) is int and abs(value) < 10**18 else type(value).__name__}")
    return value


def paged_input_or_raise(
        pages: Any) -> list[tuple[int, str]]:
    """分页输入形状：[(正整数页码, 字符串正文), ...]。"""
    if isinstance(pages, (str, bytes)) or type(pages) not in (tuple, list):
        raise TypeError(f"pages 须分页序列：{type(pages).__name__}")
    out: list[tuple[int, str]] = []
    for item in pages:
        if type(item) not in (tuple, list) or len(item) != 2:
            raise ValueError(f"pages 每项须 (页码, 正文)：{type(item).__name__}")
        page, text = item
        out.append((page_or_raise(page), text_or_raise(text, "page_text")))
    return out


# chunk-check 2026-12-27: dual-engine batch chunking adapter
# envelope judgement delegates failure_value, no second copy.
def judged_chunking_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_chunking_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_chunking_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def chunking_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
