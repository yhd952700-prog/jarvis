"""CRM（HubSpot）面判定唯一权威（crm-check 20261226）。

联系人/公司/交易/工单/通用 CRM 对象/管道/邮件/分析/表单的
写面形状与读面解析同走本模块。Salesforce/Bulk 面归
salesforce_value/bulk_value 既有权威，不重判；路径段转义归
path_quote 既有权威。
"""
from __future__ import annotations

from src.common.policy_value import (
    CONTROL_FORMAT_SURROGATE_CATEGORIES,
    JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS, HTTP_SCHEME_PREFIXES)
from src.common.policy_value import int_in_range_or_raise
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES

from decimal import Decimal
from fractions import Fraction

import json
import math
import re
import unicodedata
from datetime import date, datetime
from typing import Any, Optional

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_OBJECT_TYPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_MAX_PROPERTIES = 500
_MAX_PROPERTY_LIST = 200
_MAX_TEXT = 10000


def _clean_text(value: Any, limit: int) -> Optional[str]:
    if not type(value) is str or type(limit) is not int:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES for ch in text):
        return None
    return text


def _require(value: Optional[str], what: str) -> str:
    if value is None:
        raise ValueError(f"invalid crm {what}")
    return value


def bool_or_default(value: Any, default: bool = False) -> bool:
    """Read-face flag: only real True reads true; absent (None)
    takes default, a stored "false" string never reads true
    (sole authority, ci-other-cluster-a16)."""
    if value is None:
        return default
    return value is True


def nested_dict_value(result: Any, key: str) -> dict:
    """Nested response object: non-dict reads empty, never crashes
    .get (sole authority, ci-other-cluster-a16)."""
    if type(result) is not dict or type(key) is not str:
        return {}
    data = result.get(key)
    return data if type(data) is dict else {}


def dict_copy_value(value: Any) -> dict:
    """Deep-copied dict read face: non-dict reads empty
    (sole authority, ci-other-cluster-a16)."""
    if not isinstance(value, dict):
        return {}
    copied = crm_deep_copy(value)
    return copied if isinstance(copied, dict) else {}


def crm_bool_or_raise(value: Any, what: str) -> bool:
    if not type(value) is bool:
        raise ValueError(f"crm {what} must be bool")
    return value


def crm_limit_or_raise(value: Any, maximum: int) -> int:
    if type(value) is not int or type(maximum) is not int \
            or not 1 <= value <= maximum:
        raise ValueError("invalid crm limit")
    return value


def crm_offset_or_raise(value: Any) -> int:
    return int_in_range_or_raise(value, 0, 1_000_000, "invalid crm offset")


def crm_id_or_raise(value: Any, what: str = "id") -> str:
    """记录 id：文字 token（邮箱形 id 亦可），拒容器/空白/斜杠。"""
    if type(value) is bool:
        raise ValueError(f"invalid crm {what}")
    if isinstance(value, int):
        if value <= 0:
            raise ValueError(f"invalid crm {what}")
        return str(value)
    text = _clean_text(value, 320)
    if text is None or any(ch.isspace() or ch in "/\\" for ch in text):
        raise ValueError(f"invalid crm {what}")
    return text


def crm_object_type_or_raise(value: Any) -> str:
    text = _clean_text(value, 128)
    if text is None or not _OBJECT_TYPE.match(text):
        raise ValueError("invalid crm object_type")
    return text


def crm_token_or_raise(value: Any, what: str, limit: int = 128) -> str:
    text = _clean_text(value, limit)
    if text is None or not _TOKEN.match(text):
        raise ValueError(f"invalid crm {what}")
    return text


def crm_text_or_raise(value: Any, what: str, limit: int = 255) -> str:
    return _require(_clean_text(value, limit), what)


def crm_optional_text_or_raise(value: Any, what: str,
                               limit: int = 255) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return crm_text_or_raise(value, what, limit)


def crm_email_or_raise(value: Any) -> str:
    text = _clean_text(value, 320)
    if text is None or text.count("@") != 1 \
            or any(ch.isspace() for ch in text):
        raise ValueError("invalid crm email")
    local, _, domain = text.partition("@")
    if not local or "." not in domain or domain.startswith(".") \
            or domain.endswith("."):
        raise ValueError("invalid crm email")
    return text


def crm_cursor_or_none(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and not value.strip()):
        return None
    from src.common.cursor_value import cursor_or_raise
    return cursor_or_raise(value, 1024, "crm cursor")


def crm_property_list_or_none(value: Any) -> Optional[list]:
    """属性列表：裸字符串是一个属性，逐项标识，去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_PROPERTY_LIST:
        raise ValueError("invalid crm properties list")
    out = []
    for item in value:
        text = _clean_text(item, 128)
        if text is None or not _IDENT.match(text):
            raise ValueError("invalid crm property name")
        if text not in out:
            out.append(text)
    return out or None


def _json_bounded(value: Any, what: str) -> Any:
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ValueError(f"crm {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"crm {what} exceeds size limit")
    return value


def crm_properties_or_raise(properties: Any) -> dict:
    """写面 properties：非空有界 dict，键标识，值有限 JSON。"""
    if type(properties) is not dict or not properties:
        raise ValueError("crm properties must be a non-empty dict")
    if len(properties) > _MAX_PROPERTIES:
        raise ValueError("crm properties exceed limit")
    out = {}
    for key, value in properties.items():
        text = _clean_text(key, 128)
        if text is None or not _IDENT.match(text):
            raise ValueError("invalid crm property name")
        out[text] = value
    return _json_bounded(out, "properties")


def crm_named_properties_or_raise(named: dict, kwargs: dict) -> dict:
    """便利面：kwargs 不得覆盖具名 properties，空值丢弃保 0/False。"""
    if type(kwargs) is not dict or not isinstance(named, dict):
        raise ValueError("invalid crm properties")
    # Unbound items + exact keys (guard-value cluster20).
    plain_named = {}
    for k, v in dict.items(named):
        if type(k) is not str:
            raise ValueError("invalid crm properties")
        plain_named[k] = v
    named = plain_named
    overlap = set(named) & set(kwargs)
    if overlap:
        raise ValueError(
            f"crm property {sorted(overlap)[0]} given twice")
    merged = dict(named)
    merged.update(kwargs)
    merged = {k: v for k, v in merged.items()
              if v is not None
              and not (type(v) is str and v == "")}
    return crm_properties_or_raise(merged)


def crm_amount_or_raise(value: Any) -> str:
    """交易金额：空或有限数（文字/数值），归一文字。"""
    if value is None or (type(value) is str and value == ""):
        return ""
    if type(value) is bool:
        raise ValueError("invalid crm amount")
    if isinstance(value, (int, float)):
        try:
            amount = float(value)
        except OverflowError:
            raise ValueError("invalid crm amount") from None
    elif type(value) is str:
        try:
            amount = float(value.strip())
        except ValueError as exc:
            raise ValueError("invalid crm amount") from exc
    else:
        raise ValueError("invalid crm amount")
    if not math.isfinite(amount) or abs(amount) > 10 ** 15:
        raise ValueError("invalid crm amount")
    return value.strip() if type(value) is str else repr(amount)


def crm_date_or_raise(value: Any, what: str = "date") -> str:
    """日期：空或真 ISO 日期/日期时间。"""
    if value is None or (type(value) is str and value == ""):
        return ""
    text = _clean_text(value, 64)
    if text is None:
        raise ValueError(f"invalid crm {what}")
    try:
        date.fromisoformat(text)
        return text
    except ValueError:
        pass
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid crm {what}") from exc
    return text


def crm_query_or_raise(value: Any) -> str:
    return crm_text_or_raise(value, "search query", 1000)


def crm_filter_groups_or_raise(value: Any) -> list:
    """搜索 filterGroups：有界组/过滤器，属性标识、算子 token。"""
    if type(value) not in (list, tuple) or not value \
            or len(value) > 10:
        raise ValueError("invalid crm filterGroups")
    out = []
    for group in value:
        if type(group) is not dict:
            raise ValueError("invalid crm filter group")
        filters = group.get("filters")
        if type(filters) not in (list, tuple) or not filters \
                or len(filters) > 20:
            raise ValueError("invalid crm filters")
        clean_filters = []
        for item in filters:
            if type(item) is not dict:
                raise ValueError("invalid crm filter")
            clean = dict(item)
            name = _clean_text(item.get("propertyName"), 128)
            if name is None or not _IDENT.match(name):
                raise ValueError("invalid crm filter propertyName")
            clean["propertyName"] = name
            clean["operator"] = crm_token_or_raise(
                item.get("operator"), "filter operator", 64)
            clean_filters.append(clean)
        clean_group = dict(group)
        clean_group["filters"] = clean_filters
        out.append(clean_group)
    return _json_bounded(out, "filterGroups")


def crm_sorts_or_none(value: Any) -> Optional[list]:
    if value is None:
        return None
    if type(value) not in (list, tuple) or len(value) > 10:
        raise ValueError("invalid crm sorts")
    out = []
    for item in value:
        if type(item) is not dict:
            raise ValueError("invalid crm sort")
        name = _clean_text(item.get("propertyName"), 128)
        if name is None or not _IDENT.match(name):
            raise ValueError("invalid crm sort propertyName")
        direction = item.get("direction", "ASCENDING")
        if direction not in ("ASCENDING", "DESCENDING"):
            raise ValueError("invalid crm sort direction")
        out.append({"propertyName": name, "direction": direction})
    return out or None


def crm_analytics_or_raise(report_type: Any, start_date: Any,
                           end_date: Any, metrics: Any,
                           dimensions: Any, filters: Any) -> tuple:
    report = crm_token_or_raise(report_type, "report_type")
    start = crm_date_or_raise(start_date, "start_date")
    end = crm_date_or_raise(end_date, "end_date")
    if not start or not end or start[:10] > end[:10]:
        raise ValueError("invalid crm analytics date range")
    clean_filters = None
    if filters is not None:
        if type(filters) not in (list, tuple) or len(filters) > 50 \
                or any(type(f) is not dict for f in filters):
            raise ValueError("invalid crm analytics filters")
        clean_filters = _json_bounded(
            [dict(f) for f in filters], "analytics filters") or None
    return (report, start, end,
            crm_property_list_or_none(metrics),
            crm_property_list_or_none(dimensions),
            clean_filters)


def crm_form_or_raise(name: Any, fields: Any, action: Any,
                      submit_text: Any, redirect: Any,
                      kwargs: dict) -> dict:
    """表单写面：fields 须 dict 列表（裸串不逐字），kwargs 不覆盖。"""
    form_name = crm_text_or_raise(name, "form name")
    if type(fields) not in (list, tuple) or not fields \
            or len(fields) > 100 \
            or any(type(f) is not dict for f in fields):
        raise ValueError("invalid crm form fields")
    form: dict = {
        "name": form_name,
        "formFieldGroups": [{"fields": [dict(f)]} for f in fields],
        "submitText": crm_optional_text_or_raise(
            submit_text, "submit_text") or "Submit",
    }
    for key, value in (("action", action), ("redirect", redirect)):
        text = crm_optional_text_or_raise(value, key, 2048)
        if text:
            if not text.startswith(HTTP_SCHEME_PREFIXES) \
                    or any(ch.isspace() for ch in text):
                raise ValueError(f"invalid crm form {key}")
            form[key] = text
    if type(kwargs) is not dict:
        raise ValueError("invalid crm form properties")
    overlap = set(form) & set(kwargs)
    if overlap:
        raise ValueError(f"crm form {sorted(overlap)[0]} given twice")
    for key in kwargs:
        if not type(key) is str or not _IDENT.match(key):
            raise ValueError("invalid crm form property name")
    form.update(kwargs)
    return _json_bounded(form, "form")


def crm_webhook_timestamp_ok(value: Any, now: float) -> bool:
    """重放窗：时间戳须真有限数（秒或毫秒），垃圾/NaN 拒。"""
    if not type(value) is str:
        return False
    try:
        ts = float(value.strip())
    except ValueError:
        return False
    if not math.isfinite(ts) or ts <= 0:
        return False
    if ts > 10 ** 11:  # HubSpot 真头为毫秒
        ts /= 1000.0
    return abs(now - ts) <= 300


def crm_retry_after(value: Any, default: float = 10.0) -> float:
    if type(value) not in (int, float, str, Decimal, Fraction):
        return default
    try:
        seconds = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(seconds):
        return default
    return min(max(seconds, 0.0), 3600.0)


def string_list_value(value: Any) -> list:
    """Bare string is one item; exact-str list entries stripped,
    capped 255 chars / 200 items, garbage dropped (sole
    authority, ci-other-cluster-a20)."""
    if type(value) is str:
        text = value.strip()
        return [text[:255]] if text else []
    if type(value) is not list:
        return []
    out = []
    for item in value[:200]:
        if type(item) is str and item.strip():
            out.append(item.strip()[:255])
    return out


def cleaned_text_or_raise(text: Any, family: str, what: str) -> str:
    """Cleaned text or ValueError (sole authority,
    ci-guard-value-cluster24): per-family _clean judgement
    stays in each family module; the raise shape was copied
    in 12 text_or_raise faces."""
    if text is None:
        raise ValueError(f"invalid {family} {what}")
    return text


def exact_enum_or_raise(value: Any, enum_cls: Any, family: str,
                        what: str) -> Any:
    """Exact enum member only, else ValueError (sole
    authority, ci-guard-value-cluster24)."""
    if type(value) is enum_cls:
        return value
    raise ValueError(f"invalid {family} {what}")


def enum_word_or_raise(value: Any, what: str, allowed: tuple,
                       default: Optional[str], family: str,
                       clean: Any) -> str:
    """Enum word vocabulary judgement (sole authority,
    ci-guard-value-cluster24): raw extraction via
    enum_value, family _clean bounds the word, unknown
    words refused, never sent."""
    from src.common.enum_value import enum_raw_or_none

    raw = enum_raw_or_none(value)
    if (raw is None or raw == "") and default is not None:
        return default
    text = clean(raw, 64)
    if text is None or text.lower() not in allowed:
        raise ValueError(f"invalid {family} {what}")
    return text.lower()


def json_bounded_or_raise(value: Any, family: str,
                          what: str) -> Any:
    """Bounded JSON round-trip (sole authority,
    ci-guard-value-cluster24): non-JSON / NaN / over
    100000 chars refused."""
    try:
        encoded = json.dumps(value, allow_nan=False)
    except Exception:
        raise ValueError(f"invalid {family} {what}") from None
    if len(encoded) > 100000:
        raise ValueError(f"invalid {family} {what}")
    return json.loads(encoded)


def filename_or_raise(text: Any, family: str,
                      forbidden: str = "/\\") -> str:
    """Single filename, no path separators (sole authority,
    ci-guard-value-cluster24)."""
    if type(forbidden) is not str or text is None \
            or any(ch in text for ch in forbidden) \
            or text in DOT_SEGMENTS:
        raise ValueError(f"invalid {family} filename")
    return text


def crm_error_message(data: Any, fallback: str) -> str:
    if type(data) is dict:
        msg = _clean_text(data.get("message"), 500)
        if msg:
            return msg
        errors = data.get("errors")
        if type(errors) is list and errors \
                and type(errors[0]) is dict:
            return _clean_text(errors[0].get("message"), 500) or fallback
    return fallback


# ----------------------------------------------------------------------
# 读面清洗
# ----------------------------------------------------------------------


def crm_text_value(value: Any, limit: int = _MAX_TEXT) -> str:
    if type(limit) is not int:
        return ""
    if type(value) is str:
        return value[:limit]
    if type(value) is bool:
        return ""
    if isinstance(value, int):
        return str(value)
    return ""


def crm_int_value(value: Any) -> int:
    if type(value) is bool:
        return 0
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is str:
        try:
            parsed = int(value.strip())
        except ValueError:
            return 0
        return parsed if abs(parsed) <= 10 ** 15 else 0
    return 0


def crm_float_value(value: Any) -> float:
    if type(value) is bool:
        return 0.0
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:
            return 0.0
    elif type(value) is str:
        try:
            number = float(value.strip())
        except ValueError:
            return 0.0
    else:
        return 0.0
    return number if math.isfinite(number) and abs(number) <= 10 ** 15 \
        else 0.0


def crm_record_fields(data: Any) -> dict:
    """CRM 记录读面：坏形状读空，archived 只认真 True，副本不别名。"""
    if not type(data) is dict:
        data = {}
    props = data.get("properties")
    props = crm_deep_copy(props) if type(props) is dict else {}
    return {
        "id": crm_text_value(data.get("id"), 320),
        "properties": props,
        "created_at": crm_text_value(data.get("createdAt"), 64),
        "updated_at": crm_text_value(data.get("updatedAt"), 64),
        "archived": data.get("archived") is True,
        "extra": crm_deep_copy(data),
    }


def crm_page(data: Any, key: str = "results") -> tuple:
    """列表页读面：坏行跳过，paging 垃圾读无下一页。"""
    if not isinstance(data, dict) or type(key) is not str:
        return [], None, False
    rows = data.get(key)
    rows = [r for r in rows if isinstance(r, dict)] \
        if type(rows) is list else []
    cursor = None
    paging = data.get("paging")
    if isinstance(paging, dict):
        nxt = paging.get("next")
        if isinstance(nxt, dict):
            from src.common.cursor_value import cursor_or_none
            cursor = cursor_or_none(nxt.get("after"), 1024)
    return rows, cursor, cursor is not None


def crm_total_value(data: Any, key: str = "total") -> int:
    if not isinstance(data, dict) or type(key) is not str:
        return 0
    total = crm_int_value(data.get(key))
    return total if total >= 0 else 0


def crm_dict_rows(data: Any, key: str) -> list:
    rows = data.get(key) if type(data) is dict \
        and type(key) is str else None
    if type(rows) is not list:
        return []
    return [crm_deep_copy(r) for r in rows if type(r) is dict]


def crm_deep_copy(value: Any, _depth: int = 0) -> Any:
    """读面深拷贝：只留 JSON 原生有界形状，嵌套不再别名原载荷。

    Exact types only (vision-check-d): evil dict/list/int/str
    subclass hooks never run; dict keys canonicalise NFKC so a
    fullwidth key cannot shadow the real one (first wins,
    invisible/bidi keys drop); -0.0 normalises to 0.0.
    """
    if _depth > 20:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is float:
        return (value + 0.0) if math.isfinite(value) else None
    if type(value) is str:
        return value[:100000]
    if type(value) is dict:
        out = {}
        for k, v in list(value.items())[:1000]:
            if type(k) is not str or len(k) > 1024:
                continue
            key = unicodedata.normalize("NFKC", k)[:256]
            if not key or key in out or any(
                    unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
                    and ch not in JOINER_CHARS for ch in key):
                continue
            out[key] = crm_deep_copy(v, _depth + 1)
        return out
    if type(value) is list:
        return [crm_deep_copy(v, _depth + 1) for v in value[:1000]]
    return None


def crm_config_text(value: Any, default: str, limit: int = 256) -> str:
    """适配器配置文字：垃圾形状回默认，绝不 repr 身份骑行。"""
    text = _clean_text(value, limit)
    return text if text is not None else default


def crm_config_token(value: Any) -> Optional[str]:
    """配置令牌：只认无空白有界文字，容器/空白读无令牌。"""
    text = _clean_text(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def crm_config_base_url(value: Any) -> str:
    """配置 base_url：只认 http(s) 有 host 无 userinfo，垃圾回
    HubSpot 官方默认（此前 list/垃圾原样进 _build_url）。"""
    text = _clean_text(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        return "https://api.hubapi.com/"
    from urllib.parse import urlsplit
    try:
        parts = urlsplit(text)
    except ValueError:
        return "https://api.hubapi.com/"
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname \
            or parts.username or parts.password:
        return "https://api.hubapi.com/"
    return text if text.endswith("/") else text + "/"


def crm_config_timeout(value: Any, default: float = 30.0) -> float:
    """配置超时：有限数钳 0.2..600，字符串/NaN/负数回默认。"""
    if type(value) not in (int, float):
        return default
    try:
        number = float(value)
    except OverflowError:
        return default
    if not math.isfinite(number):
        return default
    return min(max(number, 0.2), 600.0)
