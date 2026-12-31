"""URL 路径段引用唯一权威（path-quote-sweep，url-sweep 登记残留）。

适配器此前把 ID 原样插进 API 路径 f-string（408 处）：ID 含
``/`` 注入额外路径段、``?`` 注入查询串、``#`` 截断成 fragment、
空格触发 ``_build_url`` 空白拒绝、``..`` 经 urljoin 逃逸 base
路径。单段值一律 ``quote_segment``（safe=''，点段 ``.``/``..``
连点一起编码，quote 默认保留点会让点段原样穿过）；天然多段值
（GitHub ``owner/repo``）走 ``quote_path_segments`` 逐段编码、
保留分隔斜杠。已编码值（GitLab ``_encode_path`` 等）不重复编码，
由调用方登记例外。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS

from urllib.parse import quote

from .path_value import quote_value_or_none


def quote_segment(value) -> str:
    """Quote one URL path segment (fail-closed on dot segments)."""
    text = quote_value_or_none(value)
    if text is None:
        raise ValueError("invalid URL path segment")
    if text in DOT_SEGMENTS:
        return "%2E" * len(text)
    return quote(text, safe="")


def quote_path_segments(value) -> str:
    """Quote a multi-segment path value, preserving '/' separators."""
    text = quote_value_or_none(value)
    if text is None:
        raise ValueError("invalid URL path")
    parts = text.split("/")
    if any(not part for part in parts):
        # Empty segment: leading "//" is protocol-relative (host
        # injection), trailing/double slash changes the route.
        raise ValueError("invalid URL path")
    return "/".join(quote_segment(part) for part in parts)
