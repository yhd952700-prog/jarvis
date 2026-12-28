"""ClickUp 面判定唯一权威（adapter-check 20261227）。

任务/清单/文件夹/空间/工作区/评论/工时/清单项/自定义字段
的写面形状与读面解析同走本模块。通用布尔/id/重试判定委托
crm_value、secret 键清洗委托 token_value 既有权威，不重判；
路径段转义归 path_quote，配置形状归 integration_value，
multipart 编码归 multipart_form。垃圾写形状抛 ValueError
零调用拒绝；读面垃圾清洗读空/跳过坏行，绝不崩整表、绝不
repr 身份骑行、假值字符串绝不读真、kwargs 绝不覆盖具名
字段、approval_id 绝不进载荷、空应答绝不假连接。
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

import json
import math
import re
import unicodedata
from typing import Any, Optional

from src.common.crm_value import (
    crm_bool_or_raise, crm_id_or_raise, crm_retry_after,
)
from src.common.token_value import judged_token_params

__all__ = [
    "crm_bool_or_raise", "crm_retry_after",
    "clickup_attachment_or_raise", "clickup_features_or_raise",
    "clickup_bool_value", "clickup_dict_value",
    "clickup_epoch_or_raise", "clickup_epoch_value",
    "clickup_extra_clean", "clickup_id_list_or_raise",
    "clickup_id_or_raise", "clickup_id_value",
    "clickup_int_or_raise", "clickup_int_value",
    "clickup_kwargs_or_raise", "clickup_order_by_or_raise",
    "clickup_page_or_raise", "clickup_priority_or_raise",
    "clickup_priority_value", "clickup_rows",
    "clickup_string_list_or_raise", "clickup_text_or_raise",
    "clickup_text_value", "clickup_value_or_raise",
]

_MAX_ITEMS = 100
_MAX_ROWS = 1000
_MAX_EPOCH = 10 ** 15
_ORDER_BY = frozenset({"id", "created", "updated", "due_date"})
_CONTENT_TYPE = re.compile(
    r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+"
    r"(\s*;\s*[A-Za-z0-9!#$&^_.+-]+=[^;\r\n]+)?$")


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


def clickup_text_or_raise(value: Any, what: str, limit: int = 255,
                          multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid clickup {what}")
    return text


def clickup_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：非文字/控制字符读空，绝不 repr 骑行。"""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           and ch not in "\n\t\r" for ch in text):
        return ""
    return text


def clickup_id_or_raise(value: Any, what: str = "id") -> str:
    try:
        return crm_id_or_raise(value, what)
    except ValueError:
        raise ValueError(f"invalid clickup {what}") from None


def clickup_id_value(value: Any) -> str:
    try:
        return clickup_id_or_raise(value)
    except ValueError:
        return ""


def clickup_bool_value(value: Any) -> bool:
    """读面布尔：只认真 True，\"false\" 绝不读真。"""
    return value is True


def clickup_int_value(value: Any) -> int:
    """读面整数：真整数或数字文字，bool/假值文字读 0。"""
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value if abs(value) <= _MAX_EPOCH else 0
    if isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"-?\d{1,16}", text):
            parsed = int(text)
            return parsed if abs(parsed) <= _MAX_EPOCH else 0
    return 0


def clickup_epoch_value(value: Any) -> Optional[int]:
    """读面毫秒时刻：正整数/数字文字，其余读 None。"""
    parsed = clickup_int_value(value)
    return parsed if parsed > 0 else None


def clickup_int_or_raise(value: Any, what: str,
                         minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not minimum <= value <= _MAX_EPOCH:
        raise ValueError(f"invalid clickup {what}")
    return value


def clickup_epoch_or_raise(value: Any, what: str) -> int:
    return clickup_int_or_raise(value, what, minimum=1)


def clickup_priority_or_raise(value: Any) -> int:
    """写面优先级：枚举或真整数 1–4，文字/bool 拒绝。"""
    raw = enum_raw_or_none(value)
    if isinstance(raw, bool) or not isinstance(raw, int) \
            or raw not in (1, 2, 3, 4):
        raise ValueError("invalid clickup priority")
    return raw


def clickup_priority_value(data: Any) -> Optional[int]:
    """读面优先级 id：1–4 才认，bool 绝不读紧急。"""
    if not isinstance(data, dict):
        return None
    parsed = clickup_int_value(data.get("id"))
    return parsed if parsed in (1, 2, 3, 4) else None


def clickup_id_list_or_raise(value: Any, what: str) -> Optional[list]:
    """整数 id 列表（assignees）：裸值/文字/bool 拒绝，去重。"""
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid clickup {what}")
    out = []
    for item in value:
        parsed = clickup_int_or_raise(item, what, minimum=1)
        if parsed not in out:
            out.append(parsed)
    return out


def clickup_string_list_or_raise(
        value: Any, what: str) -> Optional[list]:
    """文字列表：裸字符串是一个条目（绝不逐字拆），去重。"""
    if value is None:
        return None
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid clickup {what}")
    out = []
    for item in value:
        text = clickup_text_or_raise(item, what)
        if text not in out:
            out.append(text)
    return out


def clickup_kwargs_or_raise(named: Any, kwargs: Any) -> dict:
    """额外载荷：不得覆盖具名字段，approval_id 不进载荷，
    值须有界有限 JSON（secret 键清洗委托 token_value）。"""
    if not isinstance(kwargs, dict):
        raise ValueError("invalid clickup kwargs")
    extra = {k: v for k, v in kwargs.items() if k != "approval_id"}
    if set(named) & set(extra):
        raise ValueError("clickup field given twice")
    if len(extra) > _MAX_ITEMS:
        raise ValueError("invalid clickup kwargs")
    for key in extra:
        if not isinstance(key, str) or _clean(key, 128) is None \
                or any(ch.isspace() for ch in key):
            raise ValueError("invalid clickup kwargs")
    try:
        encoded = json.dumps(extra, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError("invalid clickup kwargs") from None
    if len(encoded) > 1_000_000:
        raise ValueError("invalid clickup kwargs")
    cleaned = judged_token_params(extra)
    return cleaned if isinstance(cleaned, dict) else {}


def clickup_value_or_raise(value: Any, what: str = "value") -> Any:
    """自定义字段值：有界有限 JSON 原生形状才放行。"""
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        raise ValueError(f"invalid clickup {what}") from None
    if len(encoded) > 1_000_000 or (
            isinstance(value, float) and not math.isfinite(value)):
        raise ValueError(f"invalid clickup {what}")
    if isinstance(value, (dict, list)):
        cleaned = judged_token_params({"value": value})
        if isinstance(cleaned, dict) and "value" in cleaned:
            return cleaned["value"]
        return {} if isinstance(value, dict) else []
    return value


def clickup_features_or_raise(value: Any) -> dict:
    """空间 features：须 dict 对象，文字/数字/列表照发拒绝。"""
    if not isinstance(value, dict):
        raise ValueError("invalid clickup features")
    cleaned = clickup_value_or_raise(value, "features")
    return cleaned if isinstance(cleaned, dict) else {}


def clickup_order_by_or_raise(value: Any) -> str:
    if not isinstance(value, str) or value not in _ORDER_BY:
        raise ValueError("invalid clickup order_by")
    return value


def clickup_page_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 0 <= value <= 100_000:
        raise ValueError("invalid clickup page")
    return value


def clickup_rows(result: Any, key: str) -> list:
    """应答行表：坏行跳过不崩整表，有界。"""
    rows = result.get(key) if isinstance(result, dict) else None
    if not isinstance(rows, list):
        return []
    return [row for row in rows[:_MAX_ROWS] if isinstance(row, dict)]


def clickup_dict_value(result: Any, key: str) -> dict:
    """应答嵌套对象：非 dict 读空，不崩 .get。"""
    if not isinstance(result, dict):
        return {}
    data = result.get(key)
    return data if isinstance(data, dict) else {}


def clickup_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret 键丢弃，不别名原载荷。"""
    if not isinstance(data, dict):
        return {}
    cleaned = judged_token_params(data)
    return cleaned if isinstance(cleaned, dict) else {}


def clickup_attachment_or_raise(filename: Any, file_data: Any,
                                content_type: Any) -> tuple:
    """附件写面：文件名无路径/CRLF，字节非空有界，MIME 形状。"""
    name = clickup_text_or_raise(filename, "filename")
    if any(ch in name for ch in "/\\") or name in (".", ".."):
        raise ValueError("invalid clickup filename")
    if not isinstance(file_data, (bytes, bytearray)) \
            or not 0 < len(file_data) <= 50 * 1024 * 1024:
        raise ValueError("invalid clickup file_data")
    ctype = clickup_text_or_raise(content_type, "content_type")
    if not _CONTENT_TYPE.match(ctype):
        raise ValueError("invalid clickup content_type")
    return name, bytes(file_data), ctype
