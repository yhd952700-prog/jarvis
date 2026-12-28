"""Figma 面判定唯一权威（adapter-check-b 20261227）。

文件/节点/图片/评论/项目/组件/样式/webhook 的写面形状与
读面解析同走本模块。通用布尔/id/重试判定委托 crm_value、
secret 键清洗委托 token_value 既有权威，不重判；路径段
转义归 path_quote，配置形状归 integration_value。垃圾写
形状抛 ValueError 零调用拒绝；读面垃圾清洗读空/跳过坏行，
绝不崩整表、绝不 repr 身份骑行、假值字符串绝不读真、
裸字符串 ids 绝不逐字拆、空应答绝不假连接/假删除、
webhook passcode 绝不落对象/extra。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_id_or_raise, crm_retry_after,
)
from src.common.token_value import judged_token_params

__all__ = [
    "crm_bool_or_raise", "crm_retry_after",
    "figma_bool_param", "figma_depth_or_raise",
    "figma_dict_value", "figma_endpoint_or_raise",
    "figma_extra_clean", "figma_geometry_or_raise",
    "figma_id_list_or_raise", "figma_id_or_raise",
    "figma_id_value", "figma_image_map_value",
    "figma_int_value", "figma_meta_or_raise",
    "figma_nodes_value", "figma_optional_id_or_raise",
    "figma_rows", "figma_scale_or_raise",
    "figma_text_or_raise", "figma_text_value",
    "figma_url_value",
]

_MAX_ITEMS = 1000
_MAX_ROWS = 1000
_GEOMETRY = frozenset({"paths", "outline", "paths+outline"})
_NODE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:_-]*$")


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in allowed for ch in text):
        return None
    return text


def figma_text_or_raise(value: Any, what: str, limit: int = 255,
                        multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid figma {what}")
    return text


def figma_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：非文字/控制字符读空，绝不 repr 骑行。"""
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return str(value) if abs(value) <= 10 ** 15 else ""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in "\n\t\r" for ch in text):
        return ""
    return text


def figma_id_or_raise(value: Any, what: str = "id") -> str:
    try:
        return crm_id_or_raise(value, what)
    except ValueError:
        raise ValueError(f"invalid figma {what}") from None


def figma_optional_id_or_raise(value: Any, what: str) -> Optional[str]:
    if value is None:
        return None
    return figma_id_or_raise(value, what)


def figma_id_value(value: Any) -> str:
    try:
        return figma_id_or_raise(value)
    except ValueError:
        return ""


def figma_bool_param(value: Any, what: str) -> str:
    """写面布尔参数：只认真 bool，\"false\"/1/容器拒绝。"""
    try:
        judged = crm_bool_or_raise(value, what)
    except ValueError:
        raise ValueError(f"invalid figma {what}") from None
    return "true" if judged else "false"


def figma_geometry_or_raise(value: Any) -> str:
    if not isinstance(value, str) or value not in _GEOMETRY:
        raise ValueError("invalid figma geometry")
    return value


def figma_depth_or_raise(value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 0 <= value <= 100:
        raise ValueError("invalid figma depth")
    return value


def figma_scale_or_raise(value: Any) -> float:
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        raise ValueError("invalid figma scale")
    number = float(value)
    if not math.isfinite(number) or not 0.01 <= number <= 4:
        raise ValueError("invalid figma scale")
    return number


def figma_id_list_or_raise(value: Any, what: str = "ids") -> list:
    """节点 id 列表：裸字符串是一个 id（绝不逐字拆），去重。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= _MAX_ITEMS:
        raise ValueError(f"invalid figma {what}")
    out = []
    for item in value:
        text = _clean(item, 255)
        if text is None or not _NODE_ID.match(text):
            raise ValueError(f"invalid figma {what}")
        if text not in out:
            out.append(text)
    return out


def figma_endpoint_or_raise(value: Any) -> str:
    """webhook endpoint：只认 http(s) 绝对地址，无凭据。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid figma endpoint")
    try:
        parts = urlsplit(text)
    except ValueError:
        raise ValueError("invalid figma endpoint") from None
    if parts.scheme not in ("http", "https") or not parts.hostname \
            or parts.username or parts.password:
        raise ValueError("invalid figma endpoint")
    return text


def figma_url_value(value: Any) -> str:
    """读面 URL：只认 http(s)，javascript:/file: 读空。"""
    text = figma_text_value(value, 2048)
    if not text or any(ch.isspace() for ch in text):
        return ""
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not parts.hostname \
            or parts.username or parts.password:
        return ""
    return text


def figma_int_value(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value if abs(value) <= 10 ** 15 else 0
    if isinstance(value, str) \
            and re.fullmatch(r"-?\d{1,16}", value.strip()):
        parsed = int(value.strip())
        return parsed if abs(parsed) <= 10 ** 15 else 0
    return 0


def figma_rows(result: Any, key: str) -> list:
    """应答行表：坏行跳过不崩整表，有界。"""
    rows = result.get(key) if isinstance(result, dict) else None
    if not isinstance(rows, list):
        return []
    return [row for row in rows[:_MAX_ROWS]
            if isinstance(row, dict)]


def figma_dict_value(result: Any, key: str) -> dict:
    """应答嵌套对象：非 dict 读空，不崩 .get。"""
    if not isinstance(result, dict):
        return {}
    data = result.get(key)
    return data if isinstance(data, dict) else {}


def figma_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret/passcode 键丢弃。"""
    if not isinstance(data, dict):
        return {}
    cleaned = judged_token_params(data)
    if not isinstance(cleaned, dict):
        return {}
    cleaned.pop("passcode", None)
    return cleaned


def figma_nodes_value(value: Any) -> dict:
    """节点表读面：非 dict 读空，secret 键清洗，有界。"""
    if not isinstance(value, dict):
        return {}
    cleaned = judged_token_params(
        dict(list(value.items())[:_MAX_ROWS]))
    return cleaned if isinstance(cleaned, dict) else {}


def figma_image_map_value(value: Any) -> dict:
    """图片 URL 表：只留 http(s) URL，垃圾值丢弃，有界。"""
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, url in list(value.items())[:_MAX_ROWS]:
        judged_key = figma_text_value(key, 255)
        judged_url = figma_url_value(url)
        if judged_key and judged_url:
            out[judged_key] = judged_url
    return out


def figma_meta_or_raise(value: Any, what: str) -> dict:
    """client_meta 写面：须 dict 有界有限 JSON，secret 键拒绝。"""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > 100:
        raise ValueError(f"invalid figma {what}")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError(f"invalid figma {what}") from None
    if len(encoded) > 100_000:
        raise ValueError(f"invalid figma {what}")
    cleaned = judged_token_params(value)
    if not isinstance(cleaned, dict) \
            or set(cleaned) != set(value):
        raise ValueError(f"invalid figma {what}")
    return cleaned
