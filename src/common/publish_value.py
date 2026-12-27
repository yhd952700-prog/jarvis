"""发布面判定唯一权威（publish-check 20261227）。

Medium 发布适配器（medium_adapter）的读面清洗与写面
形状同走本模块，文本/ID/URL 判定委托 social_value
不另立副本。读面垃圾清洗读空/跳过坏行/未知状态读
草稿，绝不崩整表、绝不容器 repr 骑行、容器身份绝不
读已连接、javascript: 链接绝不骑行、extra 只留白名单
清洗字段（secret 键绝不进 extra）。写面垃圾抛
ValueError 在发送前拒绝，绝不把容器标题/裸串 tags/
字符串 notifyFollowers 照发。
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from src.common.social_value import (
    soc_id_value, soc_text_or_raise, soc_text_value,
    soc_url_or_raise,
)
from src.common.social_value import soc_id_or_raise

__all__ = [
    "pub_count", "pub_data_dict", "pub_data_list",
    "pub_epoch_ms", "pub_extra", "pub_id", "pub_number",
    "pub_tags", "pub_tags_or_raise", "pub_text", "pub_id_or_raise",
    "pub_username_or_raise", "pub_image_bytes",
    "pub_content_type", "pub_image_path", "MAX_IMAGE_BYTES",
    "pub_text_or_raise", "pub_url",
]

_SECRET_HINTS = ("key", "token", "secret", "password",
                 "credential", "auth")


def pub_data_dict(result: Any) -> Dict[str, Any]:
    """响应信封只认 plain dict + plain dict data。"""
    if type(result) is not dict:
        return {}
    data = result.get("data")
    return data if type(data) is dict else {}


def pub_data_list(result: Any) -> List[Any]:
    if type(result) is not dict:
        return []
    data = result.get("data")
    return data[:10000] if type(data) is list else []


def pub_text(value: Any, limit: int = 10000) -> str:
    return soc_text_value(value, limit)


def pub_text_or_raise(value: Any, what: str,
                      limit: int = 100000) -> str:
    return soc_text_or_raise(value, what, limit)


def pub_id(value: Any) -> str:
    return soc_id_value(value)


def pub_url(value: Any) -> str:
    try:
        return soc_url_or_raise(value)
    except ValueError:
        return ""


def pub_tags(value: Any) -> List[str]:
    """tags 只认 list 的有界真文本，去重封顶；
    裸串绝不逐字拆、容器绝不骑行。"""
    if type(value) is not list:
        return []
    out: List[str] = []
    for item in value[:100]:
        tag = soc_text_value(item, 100)
        if tag and "\n" not in tag and tag not in out:
            out.append(tag)
        if len(out) >= 25:
            break
    return out


def pub_tags_or_raise(value: Any) -> List[str]:
    if type(value) is not list:
        raise ValueError("invalid publish tags")
    tags = pub_tags(value)
    if len(tags) != len({t for t in value
                         if type(t) is str and t.strip()}):
        raise ValueError("invalid publish tags")
    return tags


def pub_count(value: Any) -> int:
    if type(value) is int and 0 <= value <= 10 ** 12:
        return value
    return 0


def pub_number(value: Any) -> float:
    if type(value) in (int, float) and math.isfinite(value) \
            and 0 <= value <= 10 ** 9:
        return float(value)
    return 0.0


def pub_epoch_ms(value: Any) -> Optional[int]:
    if type(value) is int and 0 < value <= 4102444800000:
        return value
    return None


def pub_extra(data: Any, fields: Any) -> Dict[str, Any]:
    """extra 白名单：只留已知字段的清洗标量，
    secret 名/容器/嵌套绝不骑行。"""
    if type(data) is not dict:
        return {}
    out: Dict[str, Any] = {}
    for field in fields:
        if any(h in field.lower() for h in _SECRET_HINTS):
            continue
        value = data.get(field)
        if type(value) is str:
            text = soc_text_value(value, 10000)
            if text:
                out[field] = text
        elif type(value) is int and abs(value) <= 10 ** 15:
            out[field] = value
        elif type(value) is float and math.isfinite(value):
            out[field] = value
        elif type(value) is bool:
            out[field] = value
    return out


# --- medium-check 20261227 残留面 ---

_IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif",
                "image/webp", "image/svg+xml")
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def pub_id_or_raise(value: Any, what: str = "id") -> str:
    """入口 ID 先判定：容器绝不 str() repr 进路径。"""
    return soc_id_or_raise(value, what)


def pub_username_or_raise(value: Any) -> str:
    text = soc_text_or_raise(value, "username", 256)
    if text.startswith("@"):
        text = text[1:]
    if not text or any(c.isspace() for c in text) \
            or "/" in text or ".." in text:
        raise ValueError("invalid publish username")
    return text


def pub_image_bytes(value: Any) -> bytes:
    if type(value) is not bytes or not value \
            or len(value) > MAX_IMAGE_BYTES:
        raise ValueError("invalid publish image data")
    return value


def pub_content_type(value: Any) -> str:
    if type(value) is not str or value not in _IMAGE_TYPES:
        raise ValueError("invalid publish image content type")
    return value


def pub_image_path(value: Any) -> str:
    if type(value) is not str or not value or len(value) > 4096 \
            or "\x00" in value:
        raise ValueError("invalid publish image path")
    return value
