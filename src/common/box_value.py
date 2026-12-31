"""Box 面判定唯一权威（box-check 20261226）。

file/folder/version/shared-link/collaboration/comment/task/
search/user/group 的写面形状与读面解析同走本模块。通用
布尔/计数/深拷贝判定委托 crm_value 既有权威，不重判；
路径段转义归 path_quote，配置形状归 integration_value。
垃圾写形状抛 ValueError，零调用拒绝；读面垃圾清洗读空/
跳过坏行，绝不崩整表、绝不 repr 身份骑行、假值字符串
绝不读真、kwargs 绝不覆盖具名字段、approval_id 绝不进
载荷/参数。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.crm_value import bool_or_default as _bool_or_default

import json
import unicodedata
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import parse_qsl, urlsplit

from src.common.atomic_value import strict_json_loads
from src.common.export_value import clean_export_value
from src.common.integration_value import credential_or_none
from src.common.redaction import contains_secret
from src.common.crm_value import (
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise, crm_offset_or_raise,
)
from src.common.crm_value import (
    cleaned_text_or_raise, exact_enum_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise", "crm_offset_or_raise",
    "box_bool_value", "box_count_value", "box_datetime_or_raise",
    "box_dict_rows", "box_dict_value", "box_entries",
    "box_enum_or_raise", "box_enum_value",
    "box_fields_or_raise", "box_id_list_or_raise",
    "box_id_or_raise", "box_id_value", "box_item_type_or_raise",
    "box_kwargs_or_raise", "box_optional_id",
    "box_optional_text", "box_string_list_or_raise",
    "box_string_list_value", "box_text_or_raise",
    "box_text_value", "box_url_value",
    "box_api_base_or_raise", "box_upload_base",
    "box_token_or_raise", "box_bounded_body",
    "box_response_json", "box_upload_name_or_raise",
    "box_file_bytes_or_raise",
    "BOX_MAX_RESPONSE_BYTES", "BOX_MAX_DOWNLOAD_BYTES",
    "BOX_MAX_UPLOAD_BYTES",
]

BOX_MAX_RESPONSE_BYTES = 10 * 1024 * 1024
BOX_MAX_DOWNLOAD_BYTES = 150 * 1024 * 1024
BOX_MAX_UPLOAD_BYTES = 150 * 1024 * 1024
_API_HOST = "api.box.com"
_UPLOAD_HOST = "upload.box.com"
_LINK_HOSTS = ("box.com", "boxcloud.com")

_MAX_ITEMS = 100


def _clean(value: Any, limit: int,
           multiline: bool = False,
           allow_secret: bool = False) -> Optional[str]:
    # exact str：evil 子类 strip() 钩子造 secret 不跑
    # （drive-check-b）；secret 形名/id/路径不骑行，
    # 共享密码本体合法 secret 单独放行。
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
    if allow_secret is not True and contains_secret(text):
        return None
    return text


def box_text_or_raise(value: Any, what: str, limit: int = 255,
                      multiline: bool = False,
                      allow_secret: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline, allow_secret), "box", what)


def box_optional_text(value: Any, what: str, limit: int = 255,
                      multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return box_text_or_raise(value, what, limit, multiline)


def box_text_value(value: Any, limit: int = 10000) -> str:
    if type(value) is not str or type(limit) is not int:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in "\n\t\r" for ch in text):
        return ""
    if contains_secret(text):
        return ""
    return text


def box_id_or_raise(value: Any, what: str = "id") -> str:
    """资源 id（根文件夹 "0" 亦可）：拒容器/空白/斜杠
    （此前 list id 缓存键 unhashable 崩、repr 路径照发）。"""
    if type(value) is int:
        if value < 0:
            raise ValueError(f"invalid box {what}")
        return str(value)
    text = _clean(value, 255)
    if text is None or any(ch.isspace() or ch in "/\\"
                           for ch in text):
        raise ValueError(f"invalid box {what}")
    return text


def box_optional_id(value: Any, what: str = "id") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return box_id_or_raise(value, what)


def box_id_value(value: Any) -> str:
    try:
        return box_id_or_raise(value)
    except ValueError:
        return ""


def box_item_type_or_raise(value: Any) -> str:
    """共享/协作/评论/任务只认 file/folder（此前任意串拼
    f"{item_type}s/..." 路径照发）。"""
    text = _clean(value, 32)
    if text is None or text.lower() not in ("file", "folder"):
        raise ValueError("invalid box item_type")
    return text.lower()


def box_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（access="open" 此前 AttributeError 崩，
    # 字符串冒充枚举不照收）。
    return exact_enum_or_raise(value, enum_cls, "box", what)


def box_enum_value(value: Any, enum_cls, default):
    if type(value) is enum_cls:
        return value
    text = _clean(value, 64)
    if text is not None:
        try:
            return enum_cls(text.lower())
        except ValueError:
            pass
    return default


def box_fields_or_raise(value: Any) -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid box fields")
    parts = text.split(",")
    if any(not part or not all(
            ch.isalnum() or ch in "._-" for ch in part)
            for part in parts):
        raise ValueError("invalid box fields")
    return text


def box_datetime_or_raise(value: Any, what: str,
                          future: bool = True) -> str:
    # unshared/expires 过去或无时区此前照发（box-check-b）：
    # 只认带时区时刻，过期类须在未来；due_at 显式 future=False。
    text = _clean(value, 64)
    if text is None or type(future) is not bool:
        raise ValueError(f"invalid box {what}")
    try:
        parsed = datetime.fromisoformat(
            text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid box {what}") from exc
    if parsed.tzinfo is None or (future and parsed
                                 <= datetime.now(timezone.utc)):
        raise ValueError(f"invalid box {what}")
    return text


def box_string_list_or_raise(value: Any, what: str,
                             id_items: bool = False) -> Optional[list]:
    """字符串列表：裸字符串是一个条目（此前 content_types
    裸串照发、ancestor_folder_ids 逐字拆风险），去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid box {what}")
    out = []
    for item in value:
        text = box_id_or_raise(item, what) if id_items \
            else box_text_or_raise(item, what, 128)
        if text not in out:
            out.append(text)
    return out or None


def box_id_list_or_raise(value: Any, what: str) -> Optional[list]:
    return box_string_list_or_raise(value, what, id_items=True)


def _json_copy(value: Any, what: str) -> Any:
    cleaned = clean_export_value(value)
    if cleaned is None and value is not None:
        raise ValueError(f"box {what} not JSON serializable")
    try:
        encoded = json.dumps(cleaned, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError(
            f"box {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"box {what} exceeds size limit")
    if cleaned != value:
        raise ValueError(f"box {what} contains rejected content")
    return cleaned


def box_kwargs_or_raise(kwargs: dict, allowed: dict) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷/参数
    （此前经 **kwargs 原样进 folder/shared-link/search 等
    载荷并可覆盖具名字段），未知键拒绝。allowed 值是判定
    种类：bool/id/text/multiline/datetime/string_list/json。"""
    if type(kwargs) is not dict or type(allowed) is not dict \
            or len(kwargs) > 100:
        raise ValueError("invalid box kwargs")
    out = {}
    for key, value in dict.items(kwargs):
        if key == "approval_id":
            continue
        if type(key) is not str or key not in allowed:
            raise ValueError("unknown box option")
        kind = allowed[key]
        if kind == "bool":
            out[key] = crm_bool_or_raise(value, key)
        elif kind == "id":
            out[key] = box_id_or_raise(value, key)
        elif kind == "text":
            out[key] = box_text_or_raise(value, key)
        elif kind == "multiline":
            out[key] = box_text_or_raise(
                value, key, 100000, multiline=True)
        elif kind == "datetime":
            out[key] = box_datetime_or_raise(value, key)
        elif kind == "string_list":
            out[key] = box_string_list_or_raise(value, key) or []
        else:
            out[key] = _json_copy(value, key)
    return out


box_bool_value = _bool_or_default


def box_count_value(value: Any) -> int:
    return max(0, crm_int_value(value))


def box_url_value(value: Any) -> str:
    """读面 URL：只认 Box 官方 https 主机（此前 javascript:
    骑行已堵，localhost/任意主机/query secret 仍照收，
    box-check-b）。fragment 永不保留，敏感 query 拒绝。"""
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        return ""
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        return ""
    host = parts.hostname or ""
    if parts.scheme != "https" or parts.username \
            or parts.password or parts.fragment \
            or port not in (None, 443) or not any(
                host == root or host.endswith("." + root)
                for root in _LINK_HOSTS):
        return ""
    for key, val in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in ("access_token", "token", "password",
                           "secret", "api_key", "authorization") \
                or contains_secret(val):
            return ""
    return text


def box_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    copied = clean_export_value(value)
    return copied if type(copied) is dict else {}


def box_dict_rows(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for row in value[:1000]:
        if type(row) is dict:
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out


def box_string_list_value(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        text = box_id_value(item)
        if text and text not in out:
            out.append(text)
    return out


def box_entries(result: Any) -> list:
    """应答 entries 行表：坏行/无 id 行跳过不崩整表。"""
    if type(result) is not dict:
        return []
    rows = result.get("entries")
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:1000]:
        if type(row) is dict and box_id_value(row.get("id")):
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out


def box_api_base_or_raise(value: Any) -> str:
    """API base 钉死官方主机：evil base_url 此前带 Bearer
    令牌外发任意主机（box-check-b）。空串读官方默认，
    官方根路径规范化到 /2.0。"""
    if value is None or (type(value) is str and not value.strip()):
        return f"https://{_API_HOST}/2.0"
    text = _clean(value, 2048)
    if text is None:
        raise ValueError("invalid box api base")
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError as exc:
        raise ValueError("invalid box api base") from exc
    if parts.scheme != "https" or parts.hostname != _API_HOST \
            or parts.username or parts.password or parts.query \
            or parts.fragment or port not in (None, 443) \
            or parts.path not in ("", "/", "/2.0", "/2.0/"):
        raise ValueError("invalid box api base")
    return f"https://{_API_HOST}/2.0"


def box_upload_base() -> str:
    """上传主机常量：篡改 _upload_url 不再外发令牌。"""
    return f"https://{_UPLOAD_HOST}/api/2.0"


def box_token_or_raise(access_token: Any, api_key: Any) -> str:
    """令牌使用时判定：篡改 list/CRLF 在 api_key 有效时
    此前 repr/注入 Authorization 头（box-check-b）。"""
    for raw in (access_token, api_key):
        if raw is None or (type(raw) is str and not raw.strip()):
            continue
        if type(raw) is not str:
            raise ValueError("invalid box token")
        token = credential_or_none(raw, space=True)
        if token is None:
            raise ValueError("invalid box token")
        return token
    return ""


def box_bounded_body(resp: Any, limit: int) -> bytes:
    """有界读应答体：此前 r.read() 无界整读。"""
    if type(limit) is not int or limit <= 0:
        raise ValueError("invalid box response limit")
    body = resp.read(limit + 1)
    if type(body) is not bytes or len(body) > limit:
        raise ValueError("box response too large")
    return body


def box_response_json(body: Any,
                      limit: int = BOX_MAX_RESPONSE_BYTES) -> Any:
    """严格 JSON 应答：重复键/NaN 此前 last-wins 换身份
    （box-check-b），严格判定委托 atomic_value。"""
    if type(body) is bytes:
        if type(limit) is not int or len(body) > limit:
            raise ValueError("box response too large")
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("invalid box response") from exc
    elif type(body) is str and type(limit) is int and len(body) <= limit:
        text = body
    else:
        raise ValueError("invalid box response")
    if not text.strip():
        return {}
    ok, data = strict_json_loads(text)
    if not ok:
        raise ValueError("invalid box response")
    return data


def box_upload_name_or_raise(value: Any,
                             what: str = "name") -> str:
    """上传文件名：../、secret 形、bidi 此前照发
    （box-check-b）。引号/CRLF 仍由 multipart 编码器
    转义（既有等价测契约保留）。"""
    if type(value) is not str or not value.strip() \
            or len(value) > 255 or "\x00" in value \
            or "/" in value or "\\" in value \
            or value.strip() in DOT_SEGMENTS \
            or contains_secret(value) or any(
                unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
                and ch not in "\r\n" for ch in value):
        raise ValueError(f"invalid box {what}")
    return value


def box_file_bytes_or_raise(value: Any) -> bytes:
    """上传字节：exact 类型且封顶（evil 子类/无界此前照收）。"""
    if type(value) not in (bytes, bytearray, memoryview):
        raise ValueError("invalid box file_data")
    data = bytes(value)
    if len(data) > BOX_MAX_UPLOAD_BYTES:
        raise ValueError("box file_data too large")
    return data
