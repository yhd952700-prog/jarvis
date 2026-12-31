"""Airtable 面判定唯一权威（airtable-check 20261226）。

base/table/record/view/webhook/附件/公式的写面形状与读面
解析同走本模块。通用布尔/计数/深拷贝判定委托 crm_value
既有权威，不重判；路径段转义归 path_quote。垃圾写形状抛
ValueError，零调用拒绝；读面垃圾清洗读空/跳过坏行，绝不
崩整表、绝不 repr 身份骑行、假值字符串绝不读真、公式
字段名/值注入绝不拼出。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.crm_value import bool_or_default as _bool_or_default
from src.common.crm_value import dict_copy_value as _dict_copy_value

import json
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.crm_value import (
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise, crm_text_value,
)
from src.common.crm_value import (
    cleaned_text_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise", "crm_text_value",
    "airtable_bool_value", "airtable_cursor_or_none",
    "airtable_dict_rows", "airtable_dict_value",
    "airtable_fields_or_raise", "airtable_formula_field",
    "airtable_formula_text", "airtable_id_or_raise",
    "airtable_kwargs_or_raise", "airtable_optional_text",
    "airtable_records_or_raise", "airtable_sort_or_none",
    "airtable_spec_or_raise", "airtable_string_list",
    "airtable_table_fields_or_raise", "airtable_text_or_raise",
    "airtable_url_or_raise", "airtable_url_value",
]

_MAX_BATCH = 10
_MAX_ITEMS = 100


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(limit) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    return text


def airtable_text_or_raise(value: Any, what: str, limit: int = 255,
                           multiline: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline), "airtable", what)


def airtable_optional_text(value: Any, what: str, limit: int = 255,
                           multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return airtable_text_or_raise(value, what, limit, multiline)


def airtable_id_or_raise(value: Any, what: str = "id") -> str:
    """base/table/record id：文字（表名形亦可，斜杠由
    path_quote 转义既有口径），拒容器/反斜杠/控制字符
    （此前 list id 被 quote 成 repr 路径照发、缓存键
    unhashable 崩）。"""
    text = _clean(value, 255)
    if text is None or "\\" in text:
        raise ValueError(f"invalid airtable {what}")
    return text


def airtable_cursor_or_none(value: Any, what: str = "offset"
                            ) -> Optional[str]:
    if value is None or (type(value) is str and not value.strip()):
        return None
    from src.common.cursor_value import cursor_or_raise
    return cursor_or_raise(value, 1024, f"airtable {what}")


def _json_copy(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ValueError(
            f"airtable {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"airtable {what} exceeds size limit")
    return json.loads(encoded)


def airtable_fields_or_raise(value: Any) -> dict:
    """记录 fields：dict，键字段名/id 文字，值有限 JSON，
    深拷贝防调用方事后改写载荷。"""
    if type(value) is not dict or len(value) > 500:
        raise ValueError("airtable fields must be a dict")
    out = {}
    for key, item in value.items():
        out[airtable_text_or_raise(key, "field name")] = item
    return _json_copy(out, "fields")


def airtable_records_or_raise(value: Any,
                              require_id: bool = False) -> list:
    """批量记录：1..10 条（Airtable 批上限），每条只认
    id/fields，更新须带 id。"""
    if type(value) not in (list, tuple) or not value \
            or len(value) > _MAX_BATCH:
        raise ValueError("invalid airtable records")
    out = []
    for row in value:
        if not isinstance(row, dict) \
                or set(row) - {"id", "fields"} \
                or "fields" not in row:
            raise ValueError("invalid airtable record")
        item = {"fields": airtable_fields_or_raise(row["fields"])}
        if "id" in row:
            item = {"id": airtable_id_or_raise(row["id"],
                                               "record id"),
                    **item}
        elif require_id:
            raise ValueError("airtable update record needs id")
        out.append(item)
    return out


def airtable_table_fields_or_raise(value: Any) -> list:
    """建表/改表 fields：非空 dict 列表，每项须有 name，
    type 在场须文字，整表有限 JSON。"""
    if type(value) not in (list, tuple) or not value \
            or len(value) > _MAX_ITEMS:
        raise ValueError("invalid airtable table fields")
    out = []
    for row in value:
        if type(row) is not dict:
            raise ValueError("invalid airtable table field")
        item = _json_copy(row, "table field")
        item["name"] = airtable_text_or_raise(
            row.get("name"), "field name")
        if "type" in row:
            item["type"] = airtable_text_or_raise(
                row.get("type"), "field type", 64)
        out.append(item)
    return out


def airtable_string_list(value: Any, what: str) -> Optional[list]:
    """字符串列表：裸字符串是一个条目（此前 fields 裸串逐字
    拆、delete_records 裸串逐字删），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid airtable {what}")
    out = []
    for item in value:
        text = airtable_text_or_raise(item, what)
        if text not in out:
            out.append(text)
    return out or None


def airtable_sort_or_none(value: Any) -> Optional[list]:
    """排序规格：AirtableSort 形/dict 形，direction 只认
    asc/desc（此前字符串 direction .value 崩）。"""
    if value is None:
        return None
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError("invalid airtable sort")
    out = []
    for row in value:
        if type(row) is dict:
            field_name, direction = row.get("field"), \
                row.get("direction", "asc")
        else:
            field_name = getattr(row, "field", None)
            direction = getattr(row, "direction", "asc")
        direction = getattr(direction, "value", direction)
        if direction not in ("asc", "desc"):
            raise ValueError("invalid airtable sort direction")
        out.append({
            "field": airtable_text_or_raise(field_name,
                                            "sort field"),
            "direction": direction,
        })
    return out or None


def airtable_kwargs_or_raise(kwargs: dict,
                             allowed: tuple = ()) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷（此前
    经 **kwargs 原样进 webhook 载荷），未知键拒绝不静默
    覆盖具名字段。"""
    if not isinstance(kwargs, dict):
        raise ValueError("invalid airtable kwargs")
    # Unbound items + exact keys: evil dict/str subclass hooks
    # crashed judgement (guard-value cluster20).
    out = {}
    for k, v in dict.items(kwargs):
        if type(k) is not str:
            raise ValueError("invalid airtable kwargs")
        if k != "approval_id":
            out[k] = v
    unknown = set(out) - set(allowed)
    if unknown:
        raise ValueError(
            f"unknown airtable option {sorted(unknown)[0]}")
    return out


def airtable_url_or_raise(value: Any, what: str = "url") -> str:
    """附件/webhook URL：只认 http(s) 有 host 无 userinfo
    （此前 javascript: 原样进附件/通知地址）。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid airtable {what}")
    parts = urlsplit(text)
    if parts.scheme not in HTTP_SCHEMES \
            or not parts.hostname or parts.username \
            or parts.password:
        raise ValueError(f"invalid airtable {what}")
    return text


def airtable_url_value(value: Any) -> str:
    try:
        return airtable_url_or_raise(value)
    except ValueError:
        return ""


def airtable_spec_or_raise(value: Any) -> dict:
    if type(value) is not dict:
        raise ValueError("invalid airtable specification")
    return _json_copy(value, "specification")


def airtable_formula_field(value: Any) -> str:
    """公式字段名：拒 {} 注入（此前 Name}="x" OR {Admin
    直接拼出新条件）。"""
    text = airtable_text_or_raise(value, "formula field")
    if any(ch in "{}" for ch in text):
        raise ValueError("invalid airtable formula field")
    return text


def airtable_formula_text(value: Any, what: str = "formula") -> str:
    return airtable_text_or_raise(value, what, 10000,
                                  multiline=True)


airtable_bool_value = _bool_or_default


airtable_dict_value = _dict_copy_value


def airtable_dict_rows(value: Any) -> list:
    """读面行表：坏行跳过不崩整表，行深拷贝防别名毒化。"""
    if type(value) is not list:
        return []
    return [crm_deep_copy(row) for row in value[:1000]
            if isinstance(row, dict)]
