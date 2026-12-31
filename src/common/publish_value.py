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

import ipaddress
import json
import math
import re
import unicodedata
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, urlsplit

from src.common.catalog_value import squashed_key
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.crm_value import crm_retry_after
from src.common.distill_value import secret_shaped
from src.common.integration_value import credential_or_none
from src.common.social_value import (
    soc_id_value, soc_text_or_raise, soc_text_value,
    soc_url_or_raise,
)
from src.common.social_value import soc_id_or_raise
from src.common.policy_value import int_in_range_or_none

__all__ = [
    "pub_base_url_or_raise", "pub_count", "pub_data_dict",
    "pub_data_list", "pub_epoch_ms", "pub_extra", "pub_id",
    "pub_number", "pub_retry_after", "pub_strict_json",
    "pub_tags", "pub_tags_or_raise", "pub_text", "pub_id_or_raise",
    "pub_token_value", "pub_username_or_raise",
    "pub_username_value", "pub_image_bytes", "pub_errors_present",
    "pub_content_type", "pub_image_path", "MAX_IMAGE_BYTES",
    "pub_text_or_raise", "pub_url", "MEDIUM_BASE_URL",
]

MEDIUM_BASE_URL = "https://api.medium.com/v1"
_USERNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,254}$")
_CRED_QUERY = frozenset({
    "accesstoken", "apikey", "token", "secret", "password",
    "authorization", "clientsecret", "refreshtoken", "jwt",
    "cookie", "sessionid", "xapikey", "auth", "credential",
    "credentials", "privatetoken", "idtoken", "csrftoken",
})

_SECRET_HINTS = ("key", "token", "secret", "password",
                 "credential", "auth")


def pub_data_dict(result: Any) -> Dict[str, Any]:
    """响应信封只认 plain dict + plain dict data。"""
    if type(result) is not dict:
        return {}
    data = result.get("data")
    return data if type(data) is dict else {}


def pub_data_list(result: Any) -> List[Any]:
    """行表有界扫真行：垃圾前缀绝不吃光帽藏真行
    （medium-check-b：10000 垃圾行藏 real 此前读空）。"""
    if type(result) is not dict:
        return []
    data = result.get("data")
    if type(data) is not list:
        return []
    # 垃圾 dict 行同样不许藏真行：有界扫满 10 万，输出端
    # 按真身份去重封顶（适配器面）。
    return [row for row in data[:100000] if type(row) is dict]


def pub_text(value: Any, limit: int = 10000) -> str:
    text = soc_text_value(value, limit)
    # secret 形文本绝不骑行读面（name/title 此前照回）。
    return "" if text and secret_shaped(text) else text


def pub_text_or_raise(value: Any, what: str,
                      limit: int = 100000) -> str:
    text = soc_text_or_raise(value, what, limit)
    # secret 形标题/正文绝不照发 Medium（写面零调用拒绝）。
    if secret_shaped(text):
        raise ValueError(f"invalid publish {what}")
    return text


def pub_id(value: Any) -> str:
    return soc_id_value(value)


def pub_url(value: Any) -> str:
    """对外链接：凭据查询参数/secret 形/内网主机绝不骑行
    （medium-check-b：?access_token= 与 metadata canonical
    此前照收照发）。"""
    try:
        text = soc_url_or_raise(value)
    except ValueError:
        return ""
    if secret_shaped(text):
        return ""
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").lower()
        query_keys = {squashed_key(k)
                      for k, _v in parse_qsl(parts.query,
                                             keep_blank_values=True)}
    except ValueError:
        return ""
    if query_keys & _CRED_QUERY:
        return ""
    if host in ("localhost",) or host.endswith(
            (".localhost", ".local", ".internal", ".intranet")):
        return ""
    # 编码/尾点/数字形主机是第二身份：%65vil、example.com.、
    # 十进制/十六进制/八进制/短写回环（2130706433、0x7f000001、
    # 0177.0.0.1、127.1）此前照骑 canonical/读面链接
    # （publish-check-b）。规范点分四段走下方 ipaddress 判定。
    if "%" in host or host.endswith("."):
        return ""
    labels = host.split(".")
    if all(re.fullmatch(r"0[xX][0-9a-fA-F]+|[0-9]+", label)
           for label in labels):
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return ""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return text
    if ip.is_private or ip.is_loopback or ip.is_link_local \
            or ip.is_reserved or ip.is_multicast \
            or ip.is_unspecified:
        return ""
    return text


def _tag_fold(tag: str) -> str:
    decomposed = unicodedata.normalize("NFKD", tag)
    stripped = "".join(ch for ch in decomposed
                       if not unicodedata.combining(ch))
    return stripped.casefold()


def pub_tags(value: Any) -> List[str]:
    """tags 只认 list 的有界真文本，去重封顶；
    裸串绝不逐字拆、容器绝不骑行。影子拼写（Café/café/CAFE）
    是同一 tag，绝不三计（publish-check-b）。"""
    from src.common.tag_value import tags_or_empty as _judged
    out: List[str] = []
    seen = set()
    for tag in _judged(value, cap=25, chars=100, containers=(list,)):
        folded = _tag_fold(tag)
        if folded not in seen:
            seen.add(folded)
            out.append(tag)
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
    number = _finite_number_or_none(value)
    if number is not None and 0 <= number <= 10 ** 9:
        return number + 0.0  # -0.0 归一
    return 0.0


def pub_epoch_ms(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, 4102444800000)


def pub_extra(data: Any, fields: Any) -> Dict[str, Any]:
    """extra 白名单：只留已知字段的清洗标量，
    secret 名/容器/嵌套绝不骑行。"""
    if type(data) is not dict or type(fields) not in (
            tuple, list, set, frozenset, dict):
        return {}
    out: Dict[str, Any] = {}
    for field in fields:
        if type(field) is not str:
            continue
        if any(h in field.lower() for h in _SECRET_HINTS):
            continue
        value = data.get(field)
        if type(value) is str:
            # 白名单字段值同判：secret 形/url 凭据/username
            # 第二拼写绝不借 extra 骑行（medium-check-b）。
            if field in ("url", "imageUrl", "canonicalUrl"):
                text = pub_url(value)
            elif field == "username":
                text = pub_username_value(value)
            elif field == "id" or field.endswith("Id"):
                text = pub_id(value)
            else:
                text = pub_text(value, 10000)
            if text:
                out[field] = text
        elif field == "publishedAt":
            epoch = pub_epoch_ms(value)
            if epoch is not None:
                out[field] = epoch
        elif field == "readingTime":
            number = pub_number(value)
            if number:
                out[field] = number
        elif field == "wordCount":
            if type(value) is int and 0 <= value <= 10 ** 12:
                out[field] = value
        elif type(value) is int and abs(value) <= 10 ** 15:
            out[field] = value
        elif type(value) is float and math.isfinite(value) \
                and abs(value) <= 10 ** 15:
            out[field] = value + 0.0
        elif type(value) is bool:
            out[field] = value
    return out


# --- medium-check 20261227 残留面 ---

# svg 可带脚本，绝不照发上传（medium-check-b）。
_IMAGE_TYPES = ("image/png", "image/jpeg", "image/gif",
                "image/webp")
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def pub_id_or_raise(value: Any, what: str = "id") -> str:
    """入口 ID 先判定：容器绝不 str() repr 进路径。"""
    return soc_id_or_raise(value, what)


def pub_username_value(value: Any) -> str:
    """读面 username 只认规范形：a/b、@bob 第二拼写读空。"""
    if type(value) is not str:
        return ""
    text = value.strip()
    if not _USERNAME.fullmatch(text) or ".." in text \
            or secret_shaped(text):
        return ""
    return text


def pub_username_or_raise(value: Any) -> str:
    text = soc_text_or_raise(value, "username", 256)
    if text.startswith("@"):
        text = text[1:]
    judged = pub_username_value(text)
    if not judged:
        raise ValueError("invalid publish username")
    return judged


_IMAGE_MAGIC = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/gif": (b"GIF87a", b"GIF89a"),
}


def pub_image_bytes(value: Any,
                    content_type: Any = None) -> bytes:
    """图片字节须与声明类型魔数一致：脚本/任意文件冒充
    png 此前照发上传（publish-check-b）。"""
    if type(value) is not bytes or not value \
            or len(value) > MAX_IMAGE_BYTES:
        raise ValueError("invalid publish image data")
    if content_type is not None:
        judged = pub_content_type(content_type)
        if judged == "image/webp":
            ok = len(value) >= 12 and value[:4] == b"RIFF" \
                and value[8:12] == b"WEBP"
        else:
            ok = value.startswith(_IMAGE_MAGIC[judged])
        if not ok:
            raise ValueError("invalid publish image data")
    return value


def pub_errors_present(result: Any) -> bool:
    """errors 信封且无可用 data：显式失败绝不读空成功。"""
    if type(result) is not dict:
        return False
    errors = result.get("errors")
    if not errors:
        return False
    data = result.get("data")
    return type(data) not in (dict, list) or not data


def pub_content_type(value: Any) -> str:
    if type(value) is not str or value not in _IMAGE_TYPES:
        raise ValueError("invalid publish image content type")
    return value


def pub_image_path(value: Any) -> str:
    if type(value) is not str or not value or len(value) > 4096 \
            or "\x00" in value:
        raise ValueError("invalid publish image path")
    return value


# --- medium-check-b 20261228 残留新形状 ---

def pub_base_url_or_raise(value: Any) -> str:
    """API base 只认 Medium 官方 https，凭据不发任意主机。

    空串读官方默认；evil/http/metadata/仿冒子域此前照收，
    Authorization 照发（探针实证）。
    """
    if value is None or (type(value) is str and not value.strip()):
        return MEDIUM_BASE_URL
    if type(value) is not str or len(value) > 2048 \
            or any(ch.isspace() for ch in value):
        raise ValueError("invalid publish base_url")
    try:
        parts = urlsplit(value.strip())
        port = parts.port
    except ValueError:
        raise ValueError("invalid publish base_url") from None
    if parts.scheme != "https" \
            or parts.hostname != "api.medium.com" \
            or parts.username or parts.password \
            or port not in (None, 443) \
            or parts.path not in ("", "/", "/v1", "/v1/") \
            or parts.query or parts.fragment:
        raise ValueError("invalid publish base_url")
    return MEDIUM_BASE_URL


def pub_token_value(token: Any) -> str:
    """凭据发送前复判：篡改 CRLF/空白读空，调用方零发送。"""
    return credential_or_none(token, space=True) or ""


def pub_retry_after(value: Any, default: float = 60.0) -> float:
    """Retry-After 委托 crm 唯一权威，不另立副本。"""
    return crm_retry_after(value, default)


def pub_strict_json(body: bytes) -> Any:
    """应答 JSON：重复/影子重复键、NaN/Infinity/溢出拒绝。"""
    def _no_dupes(pairs: list) -> dict:
        out, seen = {}, set()
        for key, item in pairs:
            folded = unicodedata.normalize("NFKC", key)
            if key in out or folded in seen:
                raise ValueError("duplicate json key")
            seen.add(folded)
            out[key] = item
        return out

    def _no_const(name: str) -> Any:
        raise ValueError(f"invalid json constant {name}")

    def _finite_float(text: str) -> float:
        number = float(text)
        if not math.isfinite(number):
            raise ValueError("invalid json number")
        return number

    if type(body) is not bytes:
        raise ValueError("json body must be bytes")
    try:
        return json.loads(body.decode("utf-8"),
                          object_pairs_hook=_no_dupes,
                          parse_constant=_no_const,
                          parse_float=_finite_float)
    except RecursionError:
        raise ValueError("json nesting too deep") from None
