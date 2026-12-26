"""Salesforce 非 Bulk 面判定唯一权威（salesforce-check 20261226）。

对象 CRUD 写面、SOQL 查询/分页、Chatter、用户、元数据与各读面
解析形状同走本模块。Bulk Job 写/读面归 bulk_value 既有权威，
不重判；SOQL 字面量转义归 query_text 既有权威。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import date
from typing import Any, Optional

_IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$")
_VERSION = re.compile(r"^(\d{1,3})\.(\d)$")
_NEXT_URL = re.compile(
    r"^/services/data/v\d{1,3}\.\d/query(?:All)?/[A-Za-z0-9][A-Za-z0-9_-]*$")
_FEED_TYPES = {"news", "record", "user", "group", "profile", "company"}
_FEED_SORTS = {"LastModifiedDateDesc", "LastModifiedDateAsc",
               "CreatedDateDesc", "CreatedDateAsc"}
_MAX_FIELDS = 500
_MAX_FIELD_LIST = 200
_MAX_SOQL = 20000
_MAX_TEXT = 10000


def _token(value: Any, limit: int = 128) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs") for ch in text):
        return None
    return text


def _text(value: Any, limit: int = 255) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cs") for ch in text):
        return None
    return text


def _require(value: Optional[str], what: str) -> str:
    if value is None:
        raise ValueError(f"invalid {what}")
    return value


def sf_api_version_or_raise(value: Any) -> str:
    """API 版本只认 ``59.0`` 形或整数主版本（归一 ``59.0``）。"""
    if isinstance(value, bool):
        raise ValueError("invalid salesforce api_version")
    if isinstance(value, int):
        if 1 <= value <= 999:
            return f"{value}.0"
        raise ValueError("invalid salesforce api_version")
    text = _token(value, 16)
    if text is None or not _VERSION.match(text):
        raise ValueError("invalid salesforce api_version")
    return text


def sf_object_type_or_raise(value: Any) -> str:
    text = _token(value)
    if text is None or not _IDENT.match(text):
        raise ValueError("invalid salesforce object_type")
    return text


def sf_record_id_or_raise(value: Any, what: str = "record_id") -> str:
    return _require(_token(value, 255), f"salesforce {what}")


def sf_field_name_or_raise(value: Any) -> str:
    text = _token(value)
    if text is None or not _FIELD.match(text):
        raise ValueError("invalid salesforce field name")
    return text


def sf_fields_or_raise(fields: Any) -> dict:
    """写面字段：非空有界 dict，键为字段标识，值须有限 JSON。"""
    if not isinstance(fields, dict) or not fields:
        raise ValueError("salesforce fields must be a non-empty dict")
    if len(fields) > _MAX_FIELDS:
        raise ValueError("salesforce fields exceed limit")
    out = {}
    for key, value in fields.items():
        out[sf_field_name_or_raise(key)] = value
    try:
        encoded = json.dumps(out, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("salesforce fields not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError("salesforce fields exceed size limit")
    return out


def sf_field_list_or_none(fields: Any) -> Optional[list]:
    """字段列表：裸字符串是一个字段，逐项字段标识，去重保序。"""
    if fields is None:
        return None
    if isinstance(fields, str):
        fields = [fields]
    if not isinstance(fields, (list, tuple)):
        raise ValueError("salesforce fields must be a list")
    if len(fields) > _MAX_FIELD_LIST:
        raise ValueError("salesforce field list exceeds limit")
    out = []
    for item in fields:
        name = sf_field_name_or_raise(item)
        if name not in out:
            out.append(name)
    return out or None


def sf_create_result(data: Any) -> tuple:
    """创建读面：success 只认真 True 且 id 合法才算成功。

    返回 (ok, record_id, error_text)。
    """
    if not isinstance(data, dict):
        return False, "", "invalid create response"
    record_id = _token(data.get("id"), 255) or ""
    if data.get("success") is True and record_id:
        return True, record_id, ""
    errors = data.get("errors")
    parts = []
    if isinstance(errors, list):
        for err in errors[:5]:
            if isinstance(err, dict):
                msg = _text(err.get("message"), 500)
                if msg:
                    parts.append(msg)
            elif isinstance(err, str):
                msg = _text(err, 500)
                if msg:
                    parts.append(msg)
    return False, "", "; ".join(parts) or "create not successful"


def sf_upsert_result(data: Any) -> tuple:
    """upsert 读面：created 只认真 True，id 垃圾读空。"""
    if not isinstance(data, dict):
        return "", False
    return _token(data.get("id"), 255) or "", data.get("created") is True


def sf_soql_or_raise(soql: Any) -> str:
    if not isinstance(soql, str):
        raise ValueError("invalid SOQL query")
    text = soql.strip()
    if not text or len(text) > _MAX_SOQL or "\x00" in text:
        raise ValueError("invalid SOQL query")
    return text


def sf_bool_or_raise(value: Any, what: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{what} must be bool")
    return value


def sf_next_records_url_or_raise(value: Any) -> str:
    """分页地址只认 Salesforce 返回的规范 query 路径，拒穿越/外链。"""
    text = _token(value, 2048)
    if text is None or not _NEXT_URL.match(text):
        raise ValueError("invalid next_records_url")
    return text


def sf_max_pages_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= 1000:
        raise ValueError("invalid max_pages")
    return value


def sf_count_value(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 10 ** 12 else 0


def sf_sobject_fields(data: Any, object_type: Any = "") -> dict:
    """记录读面清洗：坏形状读空，attributes/fields 副本不别名。"""
    if not isinstance(data, dict):
        data = {}
    attributes = data.get("attributes")
    attributes = dict(attributes) if isinstance(attributes, dict) else {}
    obj = _token(object_type) or _token(attributes.get("type")) or ""
    if obj and not _IDENT.match(obj):
        obj = ""
    fields = {k: v for k, v in data.items()
              if k not in ("attributes", "Id") and isinstance(k, str)}
    return {
        "id": _token(data.get("Id", data.get("id")), 255) or "",
        "object_type": obj,
        "fields": fields,
        "attributes": attributes,
    }


def sf_query_result_fields(data: Any) -> dict:
    """SOQL 结果读面清洗：坏行跳过、计数/完成/分页地址判定。"""
    if not isinstance(data, dict):
        data = {}
    raw_records = data.get("records")
    records = [sf_sobject_fields(rec) for rec in raw_records
               if isinstance(rec, dict)] \
        if isinstance(raw_records, list) else []
    total = data.get("totalSize")
    total_size = sf_count_value(total) if isinstance(total, int) \
        and not isinstance(total, bool) and 0 <= total <= 10 ** 12 \
        else len(records)
    next_url = data.get("nextRecordsUrl")
    next_url = next_url if isinstance(next_url, str) \
        and _NEXT_URL.match(next_url.strip()) else None
    if next_url:
        next_url = next_url.strip()
    done_raw = data.get("done")
    done = done_raw is True or (done_raw is None and not next_url)
    return {
        "records": records,
        "total_size": total_size,
        "done": done,
        "next_records_url": next_url,
        "query_locator": _token(data.get("queryLocator"), 255),
    }


def sf_feed_params_or_raise(feed_type: Any, page_size: Any,
                            sort: Any = None) -> tuple:
    if not isinstance(feed_type, str) or feed_type not in _FEED_TYPES:
        raise ValueError("invalid feed_type")
    if isinstance(page_size, bool) or not isinstance(page_size, int) \
            or not 1 <= page_size <= 100:
        raise ValueError("invalid page_size")
    if sort is not None and (not isinstance(sort, str) or sort not in _FEED_SORTS):
        raise ValueError("invalid feed sort")
    return feed_type, page_size, sort


def sf_post_payload_or_raise(parent_id: Any, text: Any,
                             feed_type: Any) -> dict:
    if not isinstance(feed_type, str) or feed_type not in _FEED_TYPES:
        raise ValueError("invalid feed_type")
    parent = sf_record_id_or_raise(parent_id, "parent_id")
    if not isinstance(text, str) or not text.strip() \
            or len(text) > _MAX_TEXT or "\x00" in text:
        raise ValueError("invalid feed text")
    return {
        "body": {"messageSegments": [{"type": "Text", "text": text}]},
        "feedElementType": "FeedItem",
        "subjectId": parent,
    }


def sf_feed_item_fields(data: Any) -> dict:
    """Chatter 读面清洗：坏形状读空，extra 副本不别名。"""
    if not isinstance(data, dict):
        data = {}
    body = data.get("body") if isinstance(data.get("body"), dict) else {}
    segments = body.get("messageSegments")
    text = ""
    if isinstance(segments, list):
        text = "".join(
            seg["text"] for seg in segments
            if isinstance(seg, dict) and seg.get("type") == "Text"
            and isinstance(seg.get("text"), str)
        )[:_MAX_TEXT]
    parent = data.get("parent") if isinstance(data.get("parent"), dict) else {}
    created_by = data.get("createdBy") \
        if isinstance(data.get("createdBy"), dict) else {}
    return {
        "id": _token(data.get("id"), 255) or "",
        "feed_item_type": _token(data.get("type")) or "",
        "body": text,
        "parent_id": _token(parent.get("id"), 255) or "",
        "parent_type": _token(parent.get("type")) or "",
        "created_by_id": _token(created_by.get("id"), 255) or "",
        "created_by_name": _text(created_by.get("name")) or "",
        "created_date": _token(data.get("createdDate"), 64) or "",
        "url": _token(data.get("url"), 2048) or "",
        "extra": dict(data),
    }


def sf_feed_items(data: Any) -> list:
    elements = data.get("elements") if isinstance(data, dict) else None
    if not isinstance(elements, list):
        return []
    return [sf_feed_item_fields(e) for e in elements if isinstance(e, dict)]


def sf_user_fields(record_id: Any, fields: Any) -> dict:
    """用户读面清洗：is_active 只认真 True/1，extra 副本。"""
    if not isinstance(fields, dict):
        fields = {}
    active = fields.get("IsActive", True)
    return {
        "id": _token(record_id, 255) or "",
        "username": _text(fields.get("Username")) or "",
        "name": _text(fields.get("Name")) or "",
        "email": _text(fields.get("Email")) or "",
        "profile_id": _token(fields.get("ProfileId"), 255) or "",
        "user_type": _text(fields.get("UserType")) or "",
        "is_active": active is True
        or (isinstance(active, int) and not isinstance(active, bool)
            and active == 1),
        "last_login_date": _token(fields.get("LastLoginDate"), 64) or "",
        "extra": dict(fields),
    }


def sf_dict_or_empty(data: Any) -> dict:
    return dict(data) if isinstance(data, dict) else {}


def sf_dict_list(data: Any, key: str) -> list:
    """元数据列表读面：只收 dict 行，副本不别名。"""
    rows = data.get(key) if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    return [dict(r) for r in rows if isinstance(r, dict)]


def sf_picklist_values(fields: Any, field_name: Any) -> list:
    name = sf_field_name_or_raise(field_name)
    if not isinstance(fields, list):
        return []
    for row in fields:
        if isinstance(row, dict) and row.get("name") == name:
            values = row.get("picklistValues")
            if not isinstance(values, list):
                return []
            return [dict(v) for v in values if isinstance(v, dict)]
    return []


def sf_text_or_raise(value: Any, what: str, limit: int = 255) -> str:
    return _require(_text(value, limit), f"salesforce {what}")


def sf_optional_id_or_none(value: Any, what: str) -> Optional[str]:
    if value is None:
        return None
    return sf_record_id_or_raise(value, what)


def sf_amount_or_raise(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid salesforce amount")
    amount = float(value)
    if not math.isfinite(amount) or abs(amount) > 10 ** 15:
        raise ValueError("invalid salesforce amount")
    return amount


def sf_date_or_raise(value: Any, what: str = "close_date") -> str:
    text = _token(value, 10)
    if text is None:
        raise ValueError(f"invalid salesforce {what}")
    try:
        parsed = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(f"invalid salesforce {what}") from exc
    if parsed.isoformat() != text:
        raise ValueError(f"invalid salesforce {what}")
    return text


def sf_query_filter_or_raise(value: Any) -> str:
    """query_users 的 WHERE 片段由调用方负责语义，此处只判形状。"""
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > 5000 or "\x00" in value \
            or ";" in value:
        raise ValueError("invalid query_filter")
    return value.strip()


def sf_search_term_or_raise(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > 255 or "\x00" in value:
        raise ValueError("invalid search_term")
    return value


def sf_retry_after(value: Any, default: float = 10.0) -> float:
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(seconds):
        return default
    return min(max(seconds, 0.0), 3600.0)


def sf_error_message(data: Any, fallback: str) -> str:
    """Salesforce 错误载荷读面：list/dict 形，message 有界文字。"""
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return _text(data[0].get("message"), 500) or fallback
    if isinstance(data, dict):
        return _text(data.get("message"), 500) or fallback
    return fallback
