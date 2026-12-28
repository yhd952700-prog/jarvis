"""Trello 面判定唯一权威（adapter-check-c 20261228）。

看板/列表/卡片/清单/标签/成员/动作/webhook 的写面形状与
读面解析同走本模块。通用布尔/id/重试判定委托 crm_value、
secret 键清洗委托 token_value、webhook URL 委托
callback_value 既有权威，不重判；路径段转义归 path_quote，
配置形状归 integration_value。垃圾写形状抛 ValueError
零调用拒绝；读面垃圾清洗读空/跳过坏行，绝不崩整表、
绝不 repr 身份骑行、假值字符串绝不读真、裸字符串
ids/fields 绝不逐字拆、空应答绝不假连接、kwargs 绝不
覆盖具名字段/凭据、附件文件绝不静默忽略假成功。
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from urllib.parse import urlsplit

from src.common.callback_value import webhook_url_or_none
from src.common.distill_value import secret_shaped
from src.common.crm_value import (
    crm_bool_or_raise, crm_retry_after,
)
from src.common.token_value import judged_token_params

__all__ = [
    "crm_bool_or_raise", "crm_retry_after",
    "trello_base_url_or_raise", "trello_body_or_raise",
    "trello_bool_param", "trello_bool_result", "trello_bool_value",
    "trello_choice_or_raise", "trello_color_or_raise",
    "trello_date_value", "trello_path_or_raise",
    "trello_squashed_key",
    "trello_dict_rows_value", "trello_dict_value",
    "trello_due_or_raise", "trello_error_envelope",
    "trello_extra_clean", "trello_fields_or_raise",
    "trello_id_list_or_raise", "trello_id_list_value",
    "trello_id_or_raise", "trello_id_value",
    "trello_int_value", "trello_kwargs_or_raise",
    "trello_limit_or_raise", "trello_optional_id_or_raise",
    "trello_optional_text_or_raise", "trello_params_or_raise",
    "trello_pos_or_raise", "trello_pos_value", "trello_rows",
    "trello_text_or_raise", "trello_text_value",
    "trello_url_or_raise", "trello_url_value",
]

TRELLO_BASE_URL = "https://api.trello.com/1/"

_MAX_ITEMS = 1000
_MAX_ROWS = 1000
_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")
_PARAM_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_AUTH_KEYS = frozenset({
    "key", "token", "api_key", "apiKey", "access_token",
    "accessToken", "webhook_secret", "secret", "passcode",
})
_LABEL_COLORS = frozenset({
    "", "green", "yellow", "orange", "red", "purple", "blue",
    "sky", "lime", "pink", "black",
    "green_dark", "yellow_dark", "orange_dark", "red_dark",
    "purple_dark", "blue_dark", "sky_dark", "lime_dark",
    "pink_dark", "black_dark",
    "green_light", "yellow_light", "orange_light", "red_light",
    "purple_light", "blue_light", "sky_light", "lime_light",
    "pink_light", "black_light",
})


def _clean(value: Any, limit: int,
           multiline: bool = False) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    allowed = "\n\t\r" if multiline else ""
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in allowed for ch in text):
        return None
    # trello-check: plain/split/encoded secret and PUA shadow
    # glyphs rode board/card/comment text to the external
    # service; secret judgement delegates to distill authority.
    if secret_shaped(text):
        return None
    return text


def trello_text_or_raise(value: Any, what: str, limit: int = 255,
                         multiline: bool = False) -> str:
    text = _clean(value, limit, multiline)
    if text is None:
        raise ValueError(f"invalid trello {what}")
    return text


def trello_optional_text_or_raise(value: Any, what: str,
                                  limit: int = 10000,
                                  multiline: bool = True) -> str:
    """可选文字：None/空串读空，容器/控制字符拒绝不骑行。"""
    if value is None or (type(value) is str and not value.strip()):
        return ""
    return trello_text_or_raise(value, what, limit, multiline)


def trello_text_value(value: Any, limit: int = 10000) -> str:
    """读面文字：非文字/控制字符读空，绝不 repr 骑行。"""
    if type(value) is int:
        return str(value) if abs(value) <= 10 ** 15 else ""
    if type(value) is not str:
        return ""
    text = value.strip()
    if len(text) > limit:
        text = text[:limit]
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf", "Co", "Cn")
           and ch not in "\n\t\r" for ch in text):
        return ""
    if secret_shaped(text):
        return ""
    return text


_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")


def trello_id_or_raise(value: Any, what: str = "id") -> str:
    """Trello id/username: one spelling only (trello-check).

    Encoded/entity/ADS/wrapped/edge/namespace/comma/query
    spellings (``%61lice``/``(alice)``/``human:alice``/
    ``alice,bob``) posed beside the bare id; Trello ids and
    usernames are alphanumeric plus ``-``/``_`` (``me`` keeps).
    """
    if type(value) is int:
        if not 0 < value <= 10 ** 15:
            raise ValueError(f"invalid trello {what}")
        return str(value)
    if type(value) is not str or not _ID.match(value.strip()):
        raise ValueError(f"invalid trello {what}")
    return value.strip()


def trello_optional_id_or_raise(value: Any,
                                what: str) -> Optional[str]:
    if value is None or (type(value) is str and not value.strip()):
        return None
    return trello_id_or_raise(value, what)


def trello_id_value(value: Any) -> str:
    try:
        return trello_id_or_raise(value)
    except ValueError:
        return ""


def trello_bool_param(value: Any, what: str) -> str:
    """写面布尔参数：只认真 bool，\"false\"/1/容器拒绝。"""
    try:
        judged = crm_bool_or_raise(value, what)
    except ValueError:
        raise ValueError(f"invalid trello {what}") from None
    return "true" if judged else "false"


def trello_bool_value(value: Any) -> bool:
    """读面布尔：只有真 True 读真，\"false\" 绝不真值骑行。"""
    return value is True


def trello_choice_or_raise(value: Any, choices: Any,
                           what: str) -> str:
    """枚举/字符串选择：Enum 取 value，裸字符串同判，垃圾拒绝。"""
    if isinstance(value, Enum):
        value = value.value
    if type(value) is not str or value not in choices:
        raise ValueError(f"invalid trello {what}")
    return value


def trello_limit_or_raise(value: Any, maximum: int = 1000) -> int:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("invalid trello limit")
    return value


def trello_pos_or_raise(value: Any) -> str:
    """位置：top/bottom 或有限数值，容器/NaN 拒绝。"""
    if type(value) is str and value in ("top", "bottom"):
        return value
    if type(value) not in (int, float):
        raise ValueError("invalid trello pos")
    number = float(value)
    if not math.isfinite(number) or abs(number) > 10 ** 15:
        raise ValueError("invalid trello pos")
    return str(int(number)) if number == int(number) \
        else repr(number)


def trello_pos_value(value: Any) -> float:
    """读面位置：容器/NaN/巨数读 0，-0.0 归一。"""
    if type(value) in (int, float):
        number = float(value)
    elif type(value) is str and re.fullmatch(
            r"-?\d{1,16}(\.\d{1,10})?", value.strip()):
        number = float(value.strip())
    else:
        return 0.0
    if not math.isfinite(number) or abs(number) > 10 ** 15:
        return 0.0
    return number + 0.0


def trello_int_value(value: Any) -> int:
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else 0
    if type(value) is str \
            and re.fullmatch(r"-?\d{1,16}", value.strip()):
        parsed = int(value.strip())
        return parsed if abs(parsed) <= 10 ** 15 else 0
    return 0


def trello_fields_or_raise(value: Any) -> Optional[list]:
    """fields：裸字符串是一个字段，绝不逐字拆，去重保序。"""
    if value is None:
        return None
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= 100:
        raise ValueError("invalid trello fields")
    out = []
    for item in value:
        if type(item) is not str or not _FIELD.match(item.strip()):
            raise ValueError("invalid trello fields")
        text = item.strip()
        if text.casefold() in {x.casefold() for x in out}:
            raise ValueError("invalid trello fields")
        out.append(text)
    return out


def trello_id_list_or_raise(value: Any, what: str) -> list:
    """id 列表：裸字符串是一个 id，绝不逐字拆，去重。"""
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_ITEMS:
        raise ValueError(f"invalid trello {what}")
    out = []
    for item in value:
        text = trello_id_or_raise(item, what)
        if text not in out:
            out.append(text)
    return out


def trello_id_list_value(value: Any) -> list:
    """读面 id 列表：裸字符串是一个 id，坏条目跳过有界。"""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:100_000]:
        text = trello_id_value(item)
        if text and text not in out:
            out.append(text)
            if len(out) >= _MAX_ROWS:
                break
    return out


def trello_due_or_raise(value: Any, what: str = "due") -> str:
    """日期：ISO 日期/时刻，年份有界，垃圾拒绝零调用。"""
    text = _clean(value, 64)
    if text is None or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}([T]\d{2}:\d{2}"
            r"(:\d{2}(\.\d{1,9})?)?"
            r"(Z|[+-]\d{2}:?\d{2})?)?", text):
        raise ValueError(f"invalid trello {what}")
    candidate = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        raise ValueError(f"invalid trello {what}") from None
    if not 1970 <= parsed.year <= 2100:
        raise ValueError(f"invalid trello {what}")
    return text


def trello_date_value(value: Any) -> str:
    """Read-face date: garbage/far dates read empty, never ride."""
    text = trello_text_value(value, 64)
    if not text:
        return ""
    try:
        return trello_due_or_raise(text)
    except ValueError:
        return ""


def trello_base_url_or_raise(value: Any) -> str:
    """API base：只认 Trello 官方 https，key+token 绝不发任意主机。

    空串读官方默认；api.trello.com 根路径归一到 /1/。
    adapter-check-c 探针：evil/http 此前照收，key 与 token
    以查询参数发给任意主机。
    """
    if value is None or (type(value) is str and not value.strip()):
        return TRELLO_BASE_URL
    text = _clean(value, 2048)
    if text is None or any(ch.isspace() for ch in text):
        raise ValueError("invalid trello base_url")
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise ValueError("invalid trello base_url") from None
    if parts.scheme != "https" \
            or parts.hostname != "api.trello.com" \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or parts.path not in ("", "/", "/1", "/1/") \
            or parts.query or parts.fragment:
        raise ValueError("invalid trello base_url")
    return TRELLO_BASE_URL


def trello_url_or_raise(value: Any, what: str = "url") -> str:
    """写面 URL（附件/urlSource）：公网 http(s) 无凭据/片段。"""
    judged = webhook_url_or_none(value)
    if judged is None or secret_shaped(judged):
        raise ValueError(f"invalid trello {what}")
    return judged


def trello_url_value(value: Any) -> str:
    """读面 URL：公网 http(s) 无凭据/secret，内网/javascript 读空。

    trello-check: metadata IP + token query rode read faces
    while the write face already judged public-only.
    """
    text = trello_text_value(value, 2048)
    if not text or secret_shaped(text):
        return ""
    judged = webhook_url_or_none(text)
    return judged or ""


def trello_color_or_raise(value: Any) -> str:
    if value is None:
        return ""
    if type(value) is not str or value.strip() not in _LABEL_COLORS:
        raise ValueError("invalid trello color")
    return value.strip()


def trello_rows(result: Any) -> list:
    """应答行表（裸列表）：坏行跳过不崩整表，有界。"""
    if type(result) is not list:
        return []
    out = []
    for row in result[:100_000]:
        if type(row) is dict:
            out.append(row)
            if len(out) >= _MAX_ROWS:
                break
    return out


def trello_dict_value(result: Any, key: str) -> dict:
    if type(result) is not dict:
        return {}
    data = result.get(key)
    return data if type(data) is dict else {}


def _extra_walk(value: Any, depth: int = 0) -> Any:
    if depth > 16:
        return None
    if type(value) is dict:
        out = {}
        for key, item in list(value.items())[:_MAX_ROWS]:
            if type(key) is not str or key in _AUTH_KEYS:
                continue
            if key in _URL_KEYS:
                out[key] = trello_url_value(item)
            else:
                out[key] = _extra_walk(item, depth + 1)
        return out
    if type(value) is list:
        return [_extra_walk(item, depth + 1)
                for item in value[:_MAX_ROWS]]
    if type(value) is str:
        text = trello_text_value(value, 100_000)
        if re.match(r"(?i)(javascript|data|file|vbscript):",
                    text.strip()):
            return ""
        return text
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 15 else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    return None


def trello_extra_clean(data: Any) -> dict:
    """extra 读面：有界副本，secret/凭据键丢弃，嵌套 URL 清洗。"""
    if type(data) is not dict:
        return {}
    items = list(data.items())[:100_000]
    if len(items) > _MAX_ROWS:
        # Garbage-prefix keys hid the real id past the cap.
        priority_keys = ("id", "name", "url", "shortUrl",
                         "callbackURL", "type", "state")
        priority = [(k, v) for k, v in items
                    if k in priority_keys]
        rest = [(k, v) for k, v in items
                if k not in priority_keys]
        items = (priority + rest)[:_MAX_ROWS]
    cleaned = judged_token_params(dict(items))
    if type(cleaned) is not dict:
        return {}
    walked = _extra_walk(cleaned)
    return walked if type(walked) is dict else {}


_URL_KEYS = frozenset({
    "url", "shortUrl", "avatarUrl", "previewUrl", "callbackURL",
    "thumbnailUrl", "imageUrl",
})


def trello_dict_rows_value(value: Any) -> list:
    """嵌套行表读面（labels/checkItems/attachments）。

    坏行跳过、secret 键清洗、URL 字段只认 http(s)、有界。
    """
    if type(value) is not list:
        return []
    out = []
    for row in value[:_MAX_ROWS]:
        if type(row) is not dict:
            continue
        cleaned = trello_extra_clean(row)
        for key in _URL_KEYS & set(cleaned):
            cleaned[key] = trello_url_value(cleaned[key])
        out.append(cleaned)
    return out


def _scalar_param(key: str, item: Any) -> Any:
    if type(item) is bool:
        return "true" if item else "false"
    if type(item) is int:
        if abs(item) > 10 ** 15:
            raise ValueError("invalid trello params")
        return item
    if type(item) is float:
        if not math.isfinite(item):
            raise ValueError("invalid trello params")
        return item
    if type(item) is str:
        text = _clean(item, 100_000, multiline=True)
        if text is None and item != "":
            raise ValueError("invalid trello params")
        return text or ""
    raise ValueError("invalid trello params")


def trello_squashed_key(key: Any) -> str:
    """Shadow key fold: NFKC/case/separator spellings are one key."""
    if type(key) is not str:
        return ""
    folded = unicodedata.normalize("NFKC", key).casefold()
    return "".join(ch for ch in folded if ch.isalnum())


_AUTH_SQUASHED = frozenset(
    trello_squashed_key(k) for k in _AUTH_KEYS)


def trello_params_or_raise(value: Any) -> dict:
    """query params：exact 标量有界，容器 secret 绝不 repr 进 URL，
    凭据键绝不覆盖 auth。"""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 100:
        raise ValueError("invalid trello params")
    out = {}
    for key, item in value.items():
        if type(key) is not str or not _PARAM_KEY.match(key) \
                or trello_squashed_key(key) in _AUTH_SQUASHED \
                or trello_squashed_key(key) == "approvalid":
            raise ValueError("invalid trello params")
        out[key] = _scalar_param(key, item)
    return out


def trello_kwargs_or_raise(named: Any, kwargs: Any) -> dict:
    """额外 query 参数：不得覆盖具名字段/凭据，approval_id
    不进载荷，值须标量有界（secret 键拒绝）。"""
    if type(kwargs) is not dict:
        raise ValueError("invalid trello kwargs")
    extra = {k: v for k, v in kwargs.items()
             if k != "approval_id"}
    # Shadow spellings (Name/approvalId/id_board) are the same
    # field beside the exact one, never a second payload key.
    named_squashed = {trello_squashed_key(k) for k in named}
    seen = set()
    for key in extra:
        squashed = trello_squashed_key(key)
        if squashed in named_squashed or squashed in seen:
            raise ValueError("trello field given twice")
        seen.add(squashed)
    return trello_params_or_raise(extra)


def trello_body_or_raise(value: Any) -> Optional[dict]:
    """请求体：有限 JSON 有界有深度，NaN/容器垃圾零发送。"""
    if value is None:
        return None
    if type(value) is not dict or len(value) > 1000:
        raise ValueError("invalid trello data")
    stack = [(value, 0)]
    seen = 0
    while stack:
        item, depth = stack.pop()
        seen += 1
        if depth > 32 or seen > 100_000:
            raise ValueError("invalid trello data")
        if type(item) is dict:
            for key, sub in item.items():
                if type(key) is not str or len(key) > 256 \
                        or trello_squashed_key(key) in _AUTH_SQUASHED \
                        or secret_shaped(key):
                    raise ValueError("invalid trello data")
                stack.append((sub, depth + 1))
        elif type(item) in (list, tuple):
            stack.extend((v, depth + 1) for v in item)
        elif type(item) is str:
            if len(item) > 100_000 or secret_shaped(item) or any(
                    unicodedata.category(ch) in ("Co", "Cn")
                    for ch in item):
                raise ValueError("invalid trello data")
        elif item is None or type(item) is bool:
            pass
        elif type(item) is int:
            if abs(item) > 10 ** 15:
                raise ValueError("invalid trello data")
        elif type(item) is float:
            if not math.isfinite(item):
                raise ValueError("invalid trello data")
        else:
            raise ValueError("invalid trello data")
    try:
        encoded = json.dumps(value, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError("invalid trello data") from None
    if len(encoded) > 1_000_000:
        raise ValueError("invalid trello data")
    return value


def trello_error_envelope(result: Any) -> bool:
    """200 应答里的错误信封：error/message 错误形。

    adapter-check-c 探针：{"error":"nope"} 此前读假删除成功。
    Trello 合法 {"_value": null} 不是错误。
    """
    if type(result) is not dict:
        return False
    for key, item in result.items():
        squashed = trello_squashed_key(key)
        if squashed == "error" and item not in (None, "", False):
            return True
        if squashed == "errors" and item:
            return True
        if squashed in ("ok", "success") and (
                item is False or type(item) is str
                and item.strip().casefold()
                in ("false", "0", "no")):
            return True
    return False


def trello_bool_result(result: Any) -> bool:
    """Bool-call verdict: error/false/zero/empty never fake True."""
    if result is False or type(result) is int and result == 0:
        return False
    if type(result) is list and not result:
        return False
    if type(result) is str and result.strip().casefold() in (
            "false", "0", "no"):
        return False
    return not trello_error_envelope(result)


def trello_path_or_raise(path: Any) -> str:
    """API path: no query/fragment/empty or ; segments.

    trello-check: ``boards?key=evil`` rode beside the real auth
    query; internal callers quote ids into plain segments.
    """
    if type(path) is not str or not path or len(path) > 2048 \
            or path.startswith("/") or "?" in path or "#" in path \
            or "\\" in path or ";" in path or "//" in path \
            or any(ch.isspace() for ch in path):
        raise ValueError("invalid trello path")
    return path
