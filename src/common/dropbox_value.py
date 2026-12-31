"""Dropbox 面判定唯一权威（dropbox-check 20261226）。

file/folder/shared-link/search/revision/user/team/paper 的
写面形状与读面解析同走本模块。通用布尔/计数/深拷贝判定
委托 crm_value 既有权威，不重判；配置形状归
integration_value。垃圾写形状抛 ValueError，零调用拒绝；
读面垃圾清洗读空/跳过坏行，绝不崩整表、绝不 repr 身份
骑行、假值字符串绝不读真、kwargs 绝不覆盖具名字段、
approval_id 绝不进载荷。
"""
from __future__ import annotations

from src.common.policy_value import DOT_SEGMENTS, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.crm_value import bool_or_default as _bool_or_default

import json
import os
import stat
import unicodedata
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import unquote, urlsplit

from src.common.atomic_value import strict_json_loads
from src.common.export_value import clean_export_value
from src.common.integration_value import credential_or_none
from src.common.redaction import contains_secret
from src.common.crm_value import (
    crm_bool_or_raise, crm_deep_copy, crm_int_value,
    crm_limit_or_raise,
)
from src.common.crm_value import (
    cleaned_text_or_raise, exact_enum_or_raise,
)

__all__ = [
    "crm_bool_or_raise", "crm_deep_copy", "crm_int_value",
    "crm_limit_or_raise",
    "dbx_bool_value", "dbx_count_value", "dbx_cursor_value",
    "dbx_dict_value", "dbx_doc_ids_value", "dbx_entries",
    "dbx_enum_or_raise", "dbx_id_list_or_raise",
    "dbx_id_or_raise", "dbx_id_value", "dbx_kwargs_or_raise",
    "dbx_optional_path", "dbx_optional_text",
    "dbx_path_or_raise", "dbx_path_value",
    "dbx_settings_or_raise", "dbx_text_or_raise",
    "dbx_text_value", "dbx_url_or_raise", "dbx_url_value",
    "dbx_api_base_or_raise", "dbx_bounded_body",
    "dbx_content_base", "dbx_highlights_value",
    "dbx_local_path_or_raise", "dbx_response_json",
    "dbx_token_or_raise", "dbx_write_mode_value",
    "DBX_MAX_DOWNLOAD_BYTES", "DBX_MAX_PAPER_BYTES",
    "DBX_MAX_RESPONSE_BYTES", "DBX_MAX_UPLOAD_BYTES",
]

#: Dropbox 单次上传官方上限 150MB；下载/应答同口径封顶，
#: 此前 r.read() 无界整读（dropbox-check-b）。
DBX_MAX_UPLOAD_BYTES = 150 * 1024 * 1024
DBX_MAX_DOWNLOAD_BYTES = 150 * 1024 * 1024
DBX_MAX_RESPONSE_BYTES = 10 * 1024 * 1024
DBX_MAX_PAPER_BYTES = 10 * 1024 * 1024
_API_HOST = "api.dropboxapi.com"
_CONTENT_HOST = "content.dropboxapi.com"
_LINK_HOSTS = {"dropbox.com", "www.dropbox.com",
               "dl.dropbox.com", "dl.dropboxusercontent.com"}

_VISIBILITY = {"public", "team_only", "password",
               "team_and_password", "shared_folder_only"}
_ACCESS = {"viewer", "editor", "owner", "viewer_no_comment"}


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


def dbx_text_or_raise(value: Any, what: str, limit: int = 255,
                      multiline: bool = False,
                      allow_secret: bool = False) -> str:
    return cleaned_text_or_raise(_clean(value, limit, multiline, allow_secret), "dropbox", what)


def dbx_optional_text(value: Any, what: str, limit: int = 255,
                      multiline: bool = False) -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return dbx_text_or_raise(value, what, limit, multiline)


def dbx_text_value(value: Any, limit: int = 10000) -> str:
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


def dbx_path_or_raise(value: Any, what: str = "path",
                      allow_root: bool = False) -> str:
    """Dropbox 路径：根 ""（仅 allow_root）、/绝对路径或
    id:/rev: 引用（此前 list path 照发、相对路径照发）。"""
    if allow_root is True and type(value) is str and value == "":
        return ""
    text = _clean(value, 1024)
    if text is None:
        raise ValueError(f"invalid dropbox {what}")
    if text.startswith(("id:", "rev:")):
        if len(text) <= 4 or any(ch.isspace() for ch in text):
            raise ValueError(f"invalid dropbox {what}")
        return text
    if not text.startswith("/") or text == "/" \
            or "//" in text or text.endswith("/") \
            or "\\" in text:
        raise ValueError(f"invalid dropbox {what}")
    for seg in text.split("/"):
        decoded = unquote(seg)
        if decoded in DOT_SEGMENTS or "/" in decoded \
                or "\\" in decoded:
            raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_optional_path(value: Any, what: str = "path") -> str:
    if value is None or (type(value) is str and value == ""):
        return ""
    return dbx_path_or_raise(value, what, allow_root=True)


def dbx_path_value(value: Any) -> str:
    if type(value) is str and value == "":
        return ""
    try:
        return dbx_path_or_raise(value, allow_root=True)
    except ValueError:
        return ""


def dbx_id_or_raise(value: Any, what: str = "id") -> str:
    """account/doc/rev/cursor 等不透明 id：单行无空白
    （此前 list id repr 骑行、cursor 123 照发）。"""
    text = _clean(value, 4096)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_id_value(value: Any) -> str:
    try:
        return dbx_id_or_raise(value)
    except ValueError:
        return ""


def dbx_id_list_or_raise(value: Any, what: str) -> list:
    """id 列表：裸字符串是一个条目（此前 account_ids
    裸串照发服务端），去重保序，空拒绝。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not value or len(value) > 100:
        raise ValueError(f"invalid dropbox {what}")
    out = []
    for item in value:
        text = dbx_id_or_raise(item, what)
        if text not in out:
            out.append(text)
    return out


def dbx_enum_or_raise(value: Any, enum_cls, what: str):
    # 写面只认枚举本体（mode="add"/file_status="active"
    # 此前 AttributeError 崩或字符串冒充）。
    return exact_enum_or_raise(value, enum_cls, "dropbox", what)


def dbx_url_or_raise(value: Any, what: str = "url") -> str:
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError(f"invalid dropbox {what}")
    parts = urlsplit(text)
    # 共享链接只认 Dropbox 官方主机 https：localhost/
    # 任意主机此前照收成假链接（dropbox-check-b）。
    if parts.scheme != "https" \
            or parts.hostname not in _LINK_HOSTS \
            or parts.username or parts.password \
            or parts.fragment or parts.port not in (None, 443):
        raise ValueError(f"invalid dropbox {what}")
    return text


def dbx_url_value(value: Any) -> str:
    try:
        return dbx_url_or_raise(value)
    except ValueError:
        return ""


def dbx_settings_or_raise(value: Any) -> dict:
    """共享链接 settings 白名单（此前 list settings 照发、
    任意键/垃圾 visibility 照发）。"""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 100:
        raise ValueError("invalid dropbox settings")
    out = {}
    for key, item in dict.items(value):
        if type(key) is not str:
            raise ValueError("unknown dropbox setting")
        if key == "requested_visibility":
            text = _clean(item, 64)
            if text is None or text not in _VISIBILITY:
                raise ValueError(
                    "invalid dropbox requested_visibility")
            out[key] = text
        elif key == "access":
            text = _clean(item, 64)
            if text is None or text not in _ACCESS:
                raise ValueError("invalid dropbox access")
            out[key] = text
        elif key == "link_password":
            out[key] = dbx_text_or_raise(item, key, 255, allow_secret=True)
        elif key == "expires":
            text = _clean(item, 64)
            if text is None:
                raise ValueError("invalid dropbox expires")
            try:
                moment = datetime.fromisoformat(
                    text.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(
                    "invalid dropbox expires") from exc
            if moment.tzinfo is None or moment <= datetime.now(
                    timezone.utc):
                raise ValueError("invalid dropbox expires")
            out[key] = text
        else:
            raise ValueError("unknown dropbox setting")
    return out


def _json_copy(value: Any, what: str) -> Any:
    # exact 容器/深度/secret 判定委托 clean_export_value：
    # evil dict/list 钩子、深嵌套、secret 键值不进载荷。
    cleaned = clean_export_value(value)
    if cleaned is None and value is not None:
        raise ValueError(f"dropbox {what} not JSON serializable")
    try:
        encoded = json.dumps(cleaned, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError(
            f"dropbox {what} not JSON serializable") from exc
    if len(encoded) > 1_000_000:
        raise ValueError(f"dropbox {what} exceeds size limit")
    if json.loads(encoded) != cleaned:
        raise ValueError(f"dropbox {what} not JSON serializable")
    # 清洗丢弃了 secret/深层内容即拒绝，不静默改载荷
    if cleaned != value:
        raise ValueError(f"dropbox {what} contains rejected content")
    return cleaned


def dbx_kwargs_or_raise(kwargs: dict, allowed: dict) -> dict:
    """kwargs 白名单：approval_id 是审批凭单不进载荷
    （此前经 **kwargs 原样进 list/search/paper/share
    载荷），未知键拒绝。allowed 值是判定种类：
    bool/id/text/path/json。"""
    if type(kwargs) is not dict or type(allowed) is not dict \
            or len(kwargs) > 100:
        raise ValueError("invalid dropbox kwargs")
    out = {}
    for key, value in dict.items(kwargs):
        if key == "approval_id":
            continue
        if type(key) is not str or key not in allowed:
            raise ValueError("unknown dropbox option")
        kind = allowed[key]
        if kind == "bool":
            out[key] = crm_bool_or_raise(value, key)
        elif kind == "id":
            out[key] = dbx_id_or_raise(value, key)
        elif kind == "path":
            out[key] = dbx_path_or_raise(
                value, key, allow_root=True)
        elif kind == "text":
            out[key] = dbx_text_or_raise(value, key)
        else:
            out[key] = _json_copy(value, key)
    return out


dbx_bool_value = _bool_or_default


def dbx_count_value(value: Any) -> int:
    return max(0, crm_int_value(value))


def dbx_dict_value(value: Any) -> dict:
    if type(value) is not dict:
        return {}
    copied = clean_export_value(value)
    return copied if type(copied) is dict else {}


def dbx_cursor_value(value: Any) -> Optional[str]:
    from src.common.cursor_value import cursor_or_none
    return cursor_or_none(value, 4096)


def dbx_cursor_or_raise(value: Any) -> str:
    from src.common.cursor_value import cursor_or_raise
    return cursor_or_raise(value, 4096, "dropbox cursor")


def dbx_doc_ids_value(value: Any) -> list:
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:1000]:
        text = dbx_id_value(item)
        if text and text not in out:
            out.append(text)
    return out


def dbx_entries(result: Any, key: str = "entries") -> list:
    """应答行表：坏行跳过不崩整表；行须 dict 且带
    id 或 name 之一（此前 "bad" 行 AttributeError 崩
    整表、容器 id/name 原样骑行）。"""
    if type(result) is not dict or type(key) is not str:
        return []
    rows = result.get(key)
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:1000]:
        if type(row) is not dict:
            continue
        if dbx_id_value(row.get("id")) \
                or dbx_text_value(row.get("name")):
            # 清洗副本：secret 键值不骑行、活别名不回源行
            cleaned = clean_export_value(row)
            if type(cleaned) is dict:
                out.append(cleaned)
    return out


def dbx_api_base_or_raise(value: Any) -> str:
    """API base 钉死官方主机：evil base 此前照收、令牌
    外发任意主机（dropbox-check-b）。"""
    text = _clean(value, 2048)
    if text is None:
        raise ValueError("invalid dropbox api base")
    parts = urlsplit(text)
    if parts.scheme != "https" or parts.hostname != _API_HOST \
            or parts.username or parts.password or parts.query \
            or parts.fragment or parts.port not in (None, 443) \
            or parts.path not in ("", "/", "/2", "/2/"):
        raise ValueError("invalid dropbox api base")
    return f"https://{_API_HOST}/2"


def dbx_content_base() -> str:
    """内容主机常量：篡改 _content_url 不再外发令牌。"""
    return f"https://{_CONTENT_HOST}/2"


def dbx_token_or_raise(access_token: Any, api_key: Any) -> str:
    """令牌使用时判定：篡改 list/CRLF 此前 repr/注入进
    Authorization 头（dropbox-check-b）。"""
    for raw in (access_token, api_key):
        if raw is None or (type(raw) is str and not raw.strip()):
            continue
        if type(raw) is not str:
            raise ValueError("invalid dropbox token")
        token = credential_or_none(raw, space=True)
        if token is None:
            raise ValueError("invalid dropbox token")
        return token
    return ""


def dbx_write_mode_value(mode: Any, rev: Any = "") -> Any:
    """upload mode union 形：update 须 rev 参数发
    {".tag":"update","update":rev}（首批登记残留，
    此前无 rev 发字符串照发服务端）。"""
    if type(mode) is not str or mode not in (
            "add", "overwrite", "update"):
        raise ValueError("invalid dropbox mode")
    rev_text = dbx_optional_text(rev, "rev", 255)
    if rev_text and any(ch.isspace() for ch in rev_text):
        raise ValueError("invalid dropbox rev")
    if mode == "update":
        if not rev_text:
            raise ValueError("invalid dropbox rev")
        return {".tag": "update", "update": rev_text}
    if rev_text:
        raise ValueError("invalid dropbox rev")
    return mode


def dbx_bounded_body(resp: Any, limit: int) -> bytes:
    """有界读应答体：此前 r.read() 无界整读。"""
    if type(limit) is not int or limit <= 0:
        raise ValueError("invalid dropbox response limit")
    body = resp.read(limit + 1)
    if type(body) is not bytes or len(body) > limit:
        raise ValueError("dropbox response too large")
    return body


def dbx_response_json(body: Any,
                      limit: int = DBX_MAX_RESPONSE_BYTES) -> Any:
    """严格 JSON 应答：重复键/NaN 此前 last-wins 换身份
    （dropbox-check-b），严格判定委托 atomic_value。"""
    if type(body) is bytes:
        if type(limit) is not int or len(body) > limit:
            raise ValueError("dropbox response too large")
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "invalid dropbox response") from exc
    elif type(body) is str and len(body) <= limit:
        text = body
    else:
        raise ValueError("invalid dropbox response")
    ok, data = strict_json_loads(text)
    if not ok:
        raise ValueError("invalid dropbox response")
    return data


def dbx_local_path_or_raise(value: Any,
                            write: bool = False) -> str:
    """本地路径：符号链接此前上传读目标、下载覆写目标
    （dropbox-check-b）。只认普通文件/待建普通文件。"""
    text = dbx_text_or_raise(value, "local_path", 4096)
    try:
        info = os.lstat(text)
    except FileNotFoundError:
        if not write:
            raise ValueError("invalid dropbox local_path") from None
        parent = os.path.dirname(os.path.abspath(text))
        try:
            parent_info = os.lstat(parent)
        except OSError as exc:
            raise ValueError(
                "invalid dropbox local_path") from exc
        if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(
                parent_info.st_mode):
            raise ValueError("invalid dropbox local_path")
        return text
    except OSError as exc:
        raise ValueError("invalid dropbox local_path") from exc
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(
            info.st_mode):
        raise ValueError("invalid dropbox local_path")
    return text


def dbx_highlights_value(rows: Any) -> list:
    """搜索 highlights 清洗副本：secret 此前深拷贝骑行。"""
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:100]:
        if type(row) is dict:
            cleaned = dbx_dict_value(row)
            if cleaned:
                out.append(cleaned)
    return out
