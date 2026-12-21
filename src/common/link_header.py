"""RFC 8288 Link 头解析唯一权威单出口（委托 httpx）。

自研面清查分片 A（2026-12-19）真替换 shopify 适配器手写
``_parse_link_header``：``split(",")`` 切条目 +
``'rel="next"' in part`` 子串判定 + ``strip("<>")`` 取 URL。
探针实测旧缺陷三式全漏检返 ``None``（分页静默截断）：
URL 查询串含逗号（``page_info=abc,def`` 被切碎）、unquoted
``rel=next``、多值 ``rel="next previous"``。

条目切分/参数解析归 httpx ``Response.links``（BSD-3-Clause，
global29 B16 由 requests.utils.parse_header_links 迁入，删
requests 生产面最后一处 import）；本模块只做产品契约外壳，
不再手写切分。语义差登记：httpx links 以 rel 为键，重复 rel
条目折叠为最后一条（requests 返全表、取首条）；分页 Link 头
重复 rel 属畸形头，折叠不静默猜测 URL 本身。

- fail-closed：非 ``str``、超长、含控制字符（头注入形状）、
  条目 URL 非 http/https 绝对 URL（``garbage`` 这类非
  ``<url>`` 形被 httpx 宽容收成 ``{"url": "garbage"}``）
  一律 :class:`LinkHeaderError`，绝不猜测。URL 合法性经既有
  ``src.common.url_parse`` 权威判定。
- ``rel`` 按 RFC 8288 空白分隔多值、大小写不敏感匹配。
- httpx 缺失直接 ``ImportError``，绝不回落手写切分
  （回落即第二权威）。
"""

from __future__ import annotations

from typing import Optional
from urllib.parse import parse_qs

from src.common.url_parse import UrlParseError, parse_absolute_url

__all__ = [
    "LinkHeaderError",
    "link_query_param",
    "link_url_for_rel",
    "parse_link_header",
]

_MAX_HEADER_LENGTH = 8192


class LinkHeaderError(ValueError):
    """Link 头非法（fail-closed）。"""


def parse_link_header(value: str) -> list[dict[str, str]]:
    """解析 Link 头为条目表（每条含 ``url`` 与参数）；空头返 ``[]``。"""
    if not isinstance(value, str):
        raise LinkHeaderError(f"Link 头须为 str：{type(value).__name__}")
    if len(value) > _MAX_HEADER_LENGTH:
        raise LinkHeaderError("Link 头超长")
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        raise LinkHeaderError("Link 头含控制字符")
    if not value.strip():
        return []

    import httpx

    entries = list(
        httpx.Response(200, headers={"Link": value}).links.values()
    )
    if not entries:
        raise LinkHeaderError("Link 头无可解析条目")
    for entry in entries:
        url = entry.get("url", "")
        try:
            parse_absolute_url(url, allowed_schemes=("http", "https"))
        except UrlParseError as exc:
            raise LinkHeaderError(f"Link 条目 URL 非法：{url!r}") from exc
    return entries


def link_url_for_rel(value: str, rel: str) -> Optional[str]:
    """取 ``rel`` 关系条目的 URL；无此关系返 ``None``。"""
    wanted = rel.strip().lower()
    for entry in parse_link_header(value):
        if wanted in entry.get("rel", "").lower().split():
            return entry["url"]
    return None


def link_query_param(value: str, rel: str, param: str) -> Optional[str]:
    """取 ``rel`` 条目 URL 查询串中 ``param`` 首值；缺失返 ``None``。"""
    url = link_url_for_rel(value, rel)
    if url is None:
        return None
    parsed = parse_absolute_url(url, allowed_schemes=("http", "https"))
    values = parse_qs(parsed.query_string).get(param)
    return values[0] if values else None
