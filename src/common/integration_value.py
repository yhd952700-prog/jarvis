"""集成框架层判定唯一权威（integration-check 20261226）。

registry / approval_gate / base_adapter 的名字、旗标、审批
凭单、config 与 status 形状同走本模块；各适配器本体判定归
各自权威，不重判。假值字符串（"false"）永不读成功/已连接/
健康，容器形状永不 str() 化 repr 身份骑行、永不 unhashable
崩面。
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

_MAX_NAME = 128
_MAX_TOKEN = 256
_MAX_DETAIL = 500


def _clean_text(value: Any, limit: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cs", "Cf")
           for ch in text):
        return None
    return text


def adapter_name_or_none(value: Any) -> Optional[str]:
    """适配器名：单行有界文字，垃圾读 None 不崩不骑行。"""
    return _clean_text(value, _MAX_NAME)


def adapter_name(value: Any) -> str:
    name = adapter_name_or_none(value)
    if name is None:
        raise ValueError("invalid adapter name")
    return name


def approval_token_or_none(value: Any) -> Optional[str]:
    """operation / approval_id 凭单：无空白单行有界文字。"""
    text = _clean_text(value, _MAX_TOKEN)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def true_flag(value: Any) -> bool:
    """开关/成功结论只认真 True，假值字符串绝不开闸。"""
    return value is True


def config_text(value: Any, what: str, limit: int = 2048,
                required: bool = False) -> Optional[str]:
    """config 文字字段：None 读 None（必填拒绝），容器拒绝。"""
    if value is None:
        if required:
            raise ValueError(f"invalid integration config {what}")
        return None
    if not isinstance(value, str):
        raise ValueError(f"invalid integration config {what}")
    text = value.strip()
    if required and not text:
        raise ValueError(f"invalid integration config {what}")
    if len(text) > limit or any(
            unicodedata.category(ch) in ("Cc", "Cs")
            for ch in text):
        raise ValueError(f"invalid integration config {what}")
    return text or None


def config_int_or_default(value: Any, default: int,
                          low: int, high: int) -> int:
    """timeout/max_retries：真整数钳带宽，垃圾回默认不崩。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    if not low <= value <= high:
        return default
    return value


def status_count(value: Any) -> int:
    """status 计数清洗：真整数非负封顶，垃圾读 0。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(value, 10 ** 12))


def status_seconds(value: Any) -> float:
    """status 时长/时刻清洗：有限非负数，垃圾读 0.0。"""
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return 0.0
    num = float(value)
    if not math.isfinite(num) or num < 0:
        return 0.0
    return min(num, 10 ** 12)


def status_moment_or_none(value: Any) -> Optional[float]:
    num = status_seconds(value)
    return num if num > 0 else None


def detail_text(value: Any) -> str:
    """审计/错误详情进留痕前脱敏有界单行。"""
    text = value if isinstance(value, str) else ""
    from src.common.redaction import redact_text
    cleaned = " ".join(redact_text(text).split())
    return cleaned[:_MAX_DETAIL]


def probe_value_ok(value: Any) -> bool:
    """探活键值：None/False/"false"/空串不读健康。

    空 list/dict 保留（hubspot results、medium data 空结果
    仍是真应答）；其余真值读健康。
    """
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in ("", "false", "0", "no")
    if isinstance(value, (int, float)):
        # {"id": 0} 此前键值 0 读健康（adapter-check）。
        return math.isfinite(float(value)) and float(value) > 0
    return True


def metadata_copy(value: Any) -> dict:
    """注册表 metadata / status extra 出参拷贝：JSON 安全有界，
    凭据键掩码，调用方事后改嵌套不毒化存量。"""
    if not isinstance(value, dict):
        return {}
    from src.common.enterprise_value import ent_plain
    cleaned = ent_plain(value)
    return cleaned if isinstance(cleaned, dict) else {}


def _has_bad_chars(text: str, *, space: bool = False) -> bool:
    for ch in text:
        if unicodedata.category(ch) in ("Cc", "Cs", "Cf"):
            return True
        if space and ch.isspace():
            return True
    return False


def base_url_or_raise(value: Any) -> str:
    """config base_url：空串保留（适配器自声明默认），否则只认
    http(s) 绝对地址、无 userinfo/query/fragment/空白格式字符。
    javascript:/file: 此前照收，带凭据请求面只靠 _build_url
    二次拦截，线性 url = config.base_url 的适配器直通。"""
    text = config_text(value, "base_url") or ""
    if not text:
        return ""
    if _has_bad_chars(text, space=True):
        raise ValueError("invalid integration config base_url")
    from src.common.url_parse import UrlParseError, parse_absolute_url

    try:
        parsed = parse_absolute_url(
            text, allowed_schemes=("http", "https"))
    except UrlParseError:
        raise ValueError(
            "invalid integration config base_url") from None
    if parsed.has_userinfo or "?" in text or "#" in text:
        raise ValueError("invalid integration config base_url")
    return text


def credential_or_none(value: Any, *, space: bool = False) -> Optional[str]:
    """凭据文字：单行有界、无控制/格式字符；令牌类另拒空白
    （请求头注入/双向格式字符此前照收进 Authorization）。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 8192:
        return None
    if _has_bad_chars(text, space=space):
        return None
    return text


def extra_copy(value: Any, _depth: int = 0) -> dict:
    """config extra 拷贝：容器递归拷贝防别名毒化，transport/
    checker 等注入对象按引用保留（不走 JSON 清洗丢对象）。"""
    if not isinstance(value, dict) or _depth > 8:
        return {}

    def _copy(item: Any, depth: int) -> Any:
        if depth > 8:
            return None
        if isinstance(item, dict):
            return {k: _copy(v, depth + 1)
                    for k, v in list(item.items())[:1000]}
        if isinstance(item, list):
            return [_copy(v, depth + 1) for v in item[:1000]]
        if isinstance(item, tuple):
            return tuple(_copy(v, depth + 1) for v in item[:1000])
        if isinstance(item, (set, frozenset)):
            return type(item)(_copy(v, depth + 1)
                              for v in list(item)[:1000])
        return item

    return {k: _copy(v, _depth + 1)
            for k, v in list(value.items())[:1000]}


def error_message(value: Any) -> str:
    """异常消息：脱敏有界单行，容器不 repr 骑行。"""
    return detail_text(value) or "integration error"


def error_body_or_none(value: Any) -> Optional[str]:
    """异常 response_body：脱敏有界，垃圾读 None。"""
    if not isinstance(value, str) or not value:
        return None
    from src.common.redaction import redact_text

    return redact_text(value)[:4000] or None


def status_code_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def finite_wait(value: Any, cap: float = 3600.0) -> float:
    """等待秒数：真有限数钳 [0,cap]，bool/字符串/垃圾读 0。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    num = float(value)
    if not math.isfinite(num):
        return 0.0
    return min(max(num, 0.0), cap)


_CREDENTIAL_HEADER_PARTS = {
    "authorization", "cookie", "token", "secret", "password",
    "passwd", "pwd", "bearer", "jwt", "otp", "pin", "dsn",
    "csrf", "xsrf", "credential", "credentials", "auth",
}


def header_is_credential(name: Any) -> bool:
    """请求头名是否凭据形（段判定，X-Api-Key-2/Api-Key/
    X-Auth-Token 此前不在三名白名单，日志原样）。"""
    if not isinstance(name, str):
        return True
    parts = [p for p in name.lower().replace("_", "-").split("-")
             if p]
    if "key" in parts or "apikey" in parts:
        return True
    return any(p in _CREDENTIAL_HEADER_PARTS for p in parts)


def log_line_text(value: Any, limit: int = 500) -> str:
    """日志单行文字：脱敏、折叠空白、截断（URL 查询令牌与
    方法换行伪造日志行此前原样）。"""
    if isinstance(value, (bytes, bytearray)):
        text = bytes(value).decode("utf-8", errors="replace")
    elif isinstance(value, str):
        text = value
    else:
        return ""
    from src.common.redaction import redact_log_text

    return " ".join(redact_log_text(text).split())[:limit]
