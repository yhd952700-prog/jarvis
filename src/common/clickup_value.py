"""ClickUp 面判定唯一权威（adapter-check 20261227）。

任务/清单/文件夹/空间/工作区/评论/工时/清单项/自定义字段
的写面形状与读面解析同走本模块。通用布尔/重试判定委托
crm_value、secret 键清洗委托 token_value、secret 文字委托
distill_value.secret_shaped、公网 URL 委托 callback_value、
凭据形状委托 integration_value 既有权威，不重判；路径段
转义归 path_quote，multipart 编码归 multipart_form。垃圾写
形状抛 ValueError 零调用拒绝；读面垃圾清洗读空/跳过坏行，
绝不崩整表、绝不 repr 身份骑行、假值字符串绝不读真、
kwargs 绝不覆盖具名字段、approval_id 绝不进载荷、空应答
绝不假连接。clickup-check-b：base_url 只认官方 https（凭据
绝不发任意主机）、id 第二拼写拒绝、secret 文字不发不骑、
影子 kwargs 拒绝、垃圾前缀不藏真行、err 信封不假成功。
"""
from __future__ import annotations
from src.common.policy_value import int_in_range_or_raise, DOT_SEGMENTS

from .crm_value import nested_dict_value as _nested_dict_value
from .enum_value import enum_raw_or_none

import json
import math
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.callback_value import webhook_url_or_none
from src.common.crm_value import crm_bool_or_raise, crm_retry_after
from src.common.distill_value import secret_shaped
from src.common.integration_value import credential_or_none
from src.common.token_value import judged_token_params
from src.common.policy_value import true_bool
from src.common.policy_value import CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES

__all__ = [
    "crm_bool_or_raise", "crm_retry_after",
    "clickup_attachment_or_raise", "clickup_base_url_or_raise",
    "clickup_bool_value", "clickup_credential_or_none",
    "clickup_dict_value", "clickup_epoch_or_raise",
    "clickup_epoch_value", "clickup_extra_clean",
    "clickup_features_or_raise", "clickup_id_list_or_raise",
    "clickup_id_or_raise", "clickup_id_value",
    "clickup_int_or_raise", "clickup_int_value",
    "clickup_json_loads", "clickup_kwargs_or_raise",
    "clickup_order_by_or_raise", "clickup_page_or_raise",
    "clickup_priority_or_raise", "clickup_priority_value",
    "clickup_result_or_raise", "clickup_rows",
    "clickup_string_list_or_raise", "clickup_tag_names",
    "clickup_text_or_raise", "clickup_text_value",
    "clickup_url_value", "clickup_value_or_raise",
]

CLICKUP_BASE_URL = "https://api.clickup.com/api/v2"
_MAX_ITEMS = 100
_MAX_ROWS = 1000
_MAX_SCAN = 100_000
_MAX_EPOCH = 10 ** 15
_MAX_EPOCH_MS = 4102444800000  # 2100-01-01 UTC in ms
_ORDER_BY = frozenset({"id", "created", "updated", "due_date"})
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
_KWARG_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_INT_TEXT = re.compile(r"^-?(0|[1-9][0-9]{0,15})$")
_CONTENT_TYPE = re.compile(
    r"^[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+"
    r"(\s*;\s*[A-Za-z0-9!#$&^_.+-]+=[^;\r\n]+)?$")


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    # clickup-check-b: exact str only (evil strip hook rode),
    # PUA shadow glyphs refused like Cf controls.
    if type(limit) is not int:
        return None
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline is True else ""
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES
           and ch not in allowed for ch in text):
        return None
    return text


def clickup_base_url_or_raise(value: Any) -> str:
    """API base：只认 ClickUp 官方 https，凭据绝不发任意主机。

    空串读官方默认；api.clickup.com 根路径归一到 /api/v2。
    clickup-check-b 探针：evil/http/metadata 此前照收且构造
    后篡改照发 Authorization。
    """
    if value is None or (type(value) is str and not value.strip()):
        return CLICKUP_BASE_URL
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid clickup base_url")
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise ValueError("invalid clickup base_url") from None
    if parts.scheme != "https" \
            or parts.hostname != "api.clickup.com" \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or parts.path not in ("", "/", "/api/v2", "/api/v2/") \
            or parts.query or parts.fragment:
        raise ValueError("invalid clickup base_url")
    return CLICKUP_BASE_URL


def clickup_credential_or_none(value: Any) -> Optional[str]:
    """凭据形状委托 integration_value；容器/evil 读 None。"""
    return credential_or_none(value)


def clickup_text_or_raise(value: Any, what: str, limit: int = 255,
                          multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    # clickup-check-b: plain/split/encoded secret rode task
    # names and comments straight to the vendor.
    if text is None or secret_shaped(text):
        raise ValueError(f"invalid clickup {what}")
    return text


def clickup_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：非文字/控制/PUA/secret 读空，绝不 repr 骑行。"""
    if type(limit) is not int:
        return ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_PRIVATE_CATEGORIES
           and ch not in "\n\t\r" for ch in text):
        return ""
    if secret_shaped(text):
        return ""
    return text


def clickup_url_value(value: Any) -> str:
    """读面 URL：公网 http(s) 无凭据/secret，javascript/file 读空。"""
    text = clickup_text_value(value, 2048)
    if not text:
        return ""
    return webhook_url_or_none(text) or ""


def clickup_id_or_raise(value: Any, what: str = "id") -> str:
    """记录 id：字母数字加 -/_ 一拼写，第二身份拒绝。

    clickup-check-b：%61/entity/ADS/括号/边缘/human:/逗号/
    问号/../全角/secret/conin$/(null) 此前照作 id 与裸名并存。
    """
    if type(value) is int:
        if value <= 0:
            raise ValueError(f"invalid clickup {what}")
        return str(value)
    text = _clean(value, 128)
    if text is None or not _ID.match(text) or secret_shaped(text):
        raise ValueError(f"invalid clickup {what}")
    return text


def clickup_id_value(value: Any) -> str:
    try:
        return clickup_id_or_raise(value)
    except ValueError:
        return ""


clickup_bool_value = true_bool


def clickup_int_value(value: Any) -> int:
    """读面整数：真整数或规范 ASCII 数字文字，其余读 0。

    clickup-check-b：全角/阿拉伯数字与前导零第二拼写此前
    照读 123，evil int 子类钩子照跑。
    """
    if type(value) is int:
        return value if abs(value) <= _MAX_EPOCH else 0
    if type(value) is str:
        text = value.strip()
        if _INT_TEXT.match(text):
            parsed = int(text)
            return parsed if abs(parsed) <= _MAX_EPOCH else 0
    return 0


def clickup_epoch_value(value: Any) -> Optional[int]:
    """读面毫秒时刻：正整数且不远于 2100，其余读 None。"""
    parsed = clickup_int_value(value)
    return parsed if 0 < parsed <= _MAX_EPOCH_MS else None


def clickup_int_or_raise(value: Any, what: str,
                         minimum: int = 0,
                         maximum: int = _MAX_EPOCH) -> int:
    if type(value) is not int \
            or not minimum <= value <= maximum:
        raise ValueError(f"invalid clickup {what}")
    return value


def clickup_epoch_or_raise(value: Any, what: str) -> int:
    return clickup_int_or_raise(
        value, what, minimum=1, maximum=_MAX_EPOCH_MS)


def clickup_priority_or_raise(value: Any) -> int:
    """写面优先级：枚举或真整数 1–4，文字/bool 拒绝。"""
    raw = enum_raw_or_none(value)
    if type(raw) is not int \
            or raw not in (1, 2, 3, 4):
        raise ValueError("invalid clickup priority")
    return raw


def clickup_priority_value(data: Any) -> Optional[int]:
    """读面优先级 id：1–4 才认，bool 绝不读紧急。"""
    if type(data) is not dict:
        return None
    parsed = clickup_int_value(data.get("id"))
    return parsed if parsed in (1, 2, 3, 4) else None


def clickup_id_list_or_raise(value: Any, what: str) -> Optional[list]:
    """整数 id 列表（assignees）：裸值/文字/bool 拒绝，去重。"""
    if value is None:
        return None
    if type(value) not in (list, tuple) \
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
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid clickup {what}")
    out = []
    seen = set()
    for item in value:
        text = clickup_text_or_raise(item, what)
        # clickup-check-b: fullwidth/case spellings double-counted.
        folded = unicodedata.normalize("NFKC", text).casefold()
        if folded not in seen:
            seen.add(folded)
            out.append(text)
    return out


def _squashed(key: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKC", key).casefold()
        if ch.isalnum())


def clickup_kwargs_or_raise(named: Any, kwargs: Any) -> dict:
    """额外载荷：不得覆盖具名字段，approval_id 不进载荷，
    值须有界有限 JSON（secret 键清洗委托 token_value）。

    clickup-check-b：Name/approvalId/ID/Archived/statuses[0]
    影子拼写此前作第二载荷键与具名字段并存照发。
    """
    if type(kwargs) is not dict:
        raise ValueError("invalid clickup kwargs")
    extra = {k: v for k, v in kwargs.items() if k != "approval_id"}
    named_squashed = {_squashed(k) for k in named
                      if type(k) is str}
    if len(extra) > _MAX_ITEMS:
        raise ValueError("invalid clickup kwargs")
    for key in extra:
        if type(key) is not str or not _KWARG_KEY.match(key) \
                or secret_shaped(key) \
                or _squashed(key) in named_squashed \
                or _squashed(key) in ("approvalid", "id"):
            raise ValueError("invalid clickup kwargs")
    try:
        encoded = json.dumps(extra, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError("invalid clickup kwargs") from None
    if len(encoded) > 1_000_000:
        raise ValueError("invalid clickup kwargs")
    cleaned = judged_token_params(extra)
    return cleaned if type(cleaned) is dict else {}


def clickup_value_or_raise(value: Any, what: str = "value") -> Any:
    """自定义字段值：有界有限 JSON 原生形状才放行。

    clickup-check-b：标量 secret 文字此前照发外部。
    """
    stack = [value]
    seen = 0
    while stack:
        item = stack.pop()
        seen += 1
        if seen > _MAX_SCAN:
            raise ValueError(f"invalid clickup {what}")
        if type(item) is str:
            if secret_shaped(item):
                raise ValueError(f"invalid clickup {what}")
        elif type(item) is dict:
            stack.extend(item.keys())
            stack.extend(item.values())
        elif type(item) is list:
            stack.extend(item)
        elif type(item) not in (int, float, bool, type(None)):
            raise ValueError(f"invalid clickup {what}")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError(f"invalid clickup {what}") from None
    if len(encoded) > 1_000_000 or (
            type(value) is float and not math.isfinite(value)):
        raise ValueError(f"invalid clickup {what}")
    if type(value) in (dict, list):
        cleaned = judged_token_params({"value": value})
        if type(cleaned) is dict and "value" in cleaned:
            return cleaned["value"]
        return {} if type(value) is dict else []
    return value


def clickup_features_or_raise(value: Any) -> dict:
    """空间 features：须 dict 对象，文字/数字/列表照发拒绝。"""
    if type(value) is not dict:
        raise ValueError("invalid clickup features")
    cleaned = clickup_value_or_raise(value, "features")
    return cleaned if type(cleaned) is dict else {}


def clickup_order_by_or_raise(value: Any) -> str:
    if type(value) is not str or value not in _ORDER_BY:
        raise ValueError("invalid clickup order_by")
    return value


def clickup_page_or_raise(value: Any) -> int:
    return int_in_range_or_raise(value, 0, 100_000, "invalid clickup page")


def clickup_rows(result: Any, key: str) -> list:
    """应答行表：坏行跳过不崩整表，有界扫描收集判定行。

    clickup-check-b：1000 条垃圾前缀吃光切片帽，真行全藏；
    evil dict 子类行照骑。
    """
    rows = result.get(key) if type(result) is dict \
        and type(key) is str else None
    if type(rows) is not list:
        return []
    out = []
    for row in rows[:_MAX_SCAN]:
        if type(row) is dict:
            out.append(row)
            if len(out) >= _MAX_ROWS:
                break
    return out


def clickup_tag_names(data: Any) -> list:
    """标签名表：垃圾前缀不藏真标签，折叠去重，有界。"""
    raw = data.get("tags") if type(data) is dict else None
    if type(raw) is not list:
        return []
    out = []
    seen = set()
    for tag in raw[:_MAX_SCAN]:
        if type(tag) is not dict:
            continue
        # tag-check-c: one tag judgement (injection/entity tags
        # rode, fullwidth names stayed a second spelling).
        from src.common.tag_value import tag_or_none
        name = tag_or_none(tag.get("name"), 255) or ""
        folded = unicodedata.normalize("NFKC", name).casefold()
        if name and folded not in seen:
            seen.add(folded)
            out.append(name)
            if len(out) >= _MAX_ITEMS:
                break
    return out


clickup_dict_value = _nested_dict_value


def clickup_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret 键丢弃，不别名原载荷。"""
    if type(data) is not dict:
        return {}
    cleaned = judged_token_params(data)
    return cleaned if type(cleaned) is dict else {}


def clickup_result_or_raise(result: Any) -> dict:
    """应答信封：err/error/errors 在场绝不假成功。

    clickup-check-b：delete/set_custom_field 收到
    {"err": "not found"} 此前照读 True。
    """
    if type(result) is not dict:
        raise ValueError("invalid clickup response")
    for key in ("err", "error", "errors"):
        value = result.get(key)
        if value not in (None, "", [], {}):
            raise ValueError("clickup response error")
    return result


def clickup_json_loads(text: Any) -> Any:
    """应答 JSON：重复键/NaN/Infinity 拒绝，不换 id 不骑行。"""
    if type(text) is not str:
        raise ValueError("invalid clickup response")

    def _pairs(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate clickup response key")
            out[key] = value
        return out

    def _constant(_value):
        raise ValueError("invalid clickup response constant")

    from src.common.json_codec import finite_parse_float
    return json.loads(
        text, object_pairs_hook=_pairs, parse_constant=_constant, parse_float=finite_parse_float)


def clickup_attachment_or_raise(filename: Any, file_data: Any,
                                content_type: Any) -> tuple:
    """附件写面：文件名无路径/CRLF，字节非空有界，MIME 形状。"""
    name = clickup_text_or_raise(filename, "filename")
    if any(ch in name for ch in "/\\") or name in DOT_SEGMENTS:
        raise ValueError("invalid clickup filename")
    if type(file_data) not in (bytes, bytearray) \
            or not 0 < len(file_data) <= 50 * 1024 * 1024:
        raise ValueError("invalid clickup file_data")
    ctype = clickup_text_or_raise(content_type, "content_type")
    if not _CONTENT_TYPE.match(ctype):
        raise ValueError("invalid clickup content_type")
    return name, bytes(file_data), ctype
