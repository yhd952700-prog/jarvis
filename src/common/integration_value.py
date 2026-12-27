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


# ---- connection_center 残留面（integration-check-b 20261227）----

def service_id_or_none(value: Any) -> Optional[str]:
    """连接服务 id：无空白单行有界文字，容器/巨型读 None。"""
    return approval_token_or_none(value)


def service_id(value: Any) -> str:
    sid = service_id_or_none(value)
    if sid is None:
        raise ValueError("invalid service id")
    return sid


def string_list_or_none(value: Any, *, limit: int = 256,
                        item_limit: int = 512) -> Optional[list]:
    """scopes/visible_bots：只认 list/tuple 的无空白文字条目，
    裸串绝不逐字拆、容器条目绝不 repr 骑行；去重保序封顶。"""
    if not isinstance(value, (list, tuple)) or len(value) > limit:
        return None
    out: list = []
    for item in value:
        text = _clean_text(item, item_limit)
        if text is None or any(ch.isspace() for ch in text):
            return None
        if text not in out:
            out.append(text)
    return out


def string_list(value: Any, what: str) -> list:
    cleaned = string_list_or_none(value)
    if cleaned is None:
        raise ValueError(f"invalid {what}")
    return cleaned


def stored_string_list(value: Any) -> list:
    """存量 JSON 文字读面：坏 JSON/非 list/垃圾条目一律丢弃，
    一坏行不崩整表、JSON 字符串不冒充名单（子串借道）。"""
    if not isinstance(value, str) or len(value) > 65536:
        return []
    import json as _json
    try:
        parsed = _json.loads(value)
    except ValueError:
        return []
    if not isinstance(parsed, list):
        return []
    out: list = []
    for item in parsed[:256]:
        text = _clean_text(item, 512)
        if text is None or any(ch.isspace() for ch in text):
            continue
        if text not in out:
            out.append(text)
    return out


def connection_status(value: Any) -> str:
    """连接状态只认登记四态，篡改/未知读 invalid 不冒充已连接。"""
    if value in ("not_connected", "saved_unverified",
                 "connected", "invalid"):
        return value  # type: ignore[return-value]
    return "invalid"


def display_text_or(value: Any, fallback: str = "") -> str:
    """display_name/auth_method 读面：有界单行，垃圾回退。"""
    return _clean_text(value, _MAX_NAME) or fallback


def credential_ref_or_none(value: Any) -> Optional[str]:
    """credential_ref 只认无空白有界文字，垃圾读 None 不取凭据。"""
    text = _clean_text(value, 512)
    if text is None or any(ch.isspace() for ch in text):
        return None
    return text


def token_text_or_none(value: Any) -> Optional[str]:
    """access/refresh token 只认真文字，容器绝不 str() repr 当令牌。"""
    return credential_or_none(value, space=True)


def audit_actor(value: Any) -> str:
    return detail_text(value)[:128]


def state_ttl_seconds(value: Any) -> float:
    """OAuth state TTL：有限正数钳 [1,3600]，inf/垃圾回默认 600，
    绝不永不过期。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 600.0
    num = float(value)
    if not math.isfinite(num) or num <= 0:
        return 600.0
    return min(num, 3600.0)


def revoked_flag(value: Any) -> bool:
    """env_fallback_revoked 只认真 1/True，文本 "false" 不读已撤销。"""
    return value is True or (
        isinstance(value, int) and not isinstance(value, bool)
        and value == 1)
