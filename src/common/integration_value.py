"""集成框架层判定唯一权威（integration-check 20261226）。

registry / approval_gate / base_adapter 的名字、旗标、审批
凭单、config 与 status 形状同走本模块；各适配器本体判定归
各自权威，不重判。假值字符串（"false"）永不读成功/已连接/
健康，容器形状永不 str() 化 repr 身份骑行、永不 unhashable
崩面。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES, CONTROL_FORMAT_SURROGATE_CATEGORIES

from src.common.policy_value import finite_number_or_none
from src.common.policy_value import http_status_or_none as _http_status_or_none

import unicodedata
from typing import Any, Optional
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import CONTROL_SURROGATE_CATEGORIES
revoked_flag = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

_MAX_NAME = 128
_MAX_TOKEN = 256
_MAX_DETAIL = 500


def _clean_text(value: Any, limit: int) -> Optional[str]:
    if type(value) is not str or len(value) > limit + 64:
        return None
    text = value.strip()
    if not text or len(text) > limit:
        return None
    from src.common.redaction import contains_secret
    if contains_secret(text):
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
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


def config_text(value: Any, what: str, limit: int = 2048,
                required: bool = False) -> Optional[str]:
    """config 文字字段：None 读 None（必填拒绝），容器拒绝。"""
    if value is None:
        if required:
            raise ValueError(f"invalid integration config {what}")
        return None
    if type(value) is not str:
        raise ValueError(f"invalid integration config {what}")
    text = value.strip()
    if required and not text:
        raise ValueError(f"invalid integration config {what}")
    if type(limit) is not int or len(text) > limit or any(
            unicodedata.category(ch) in CONTROL_SURROGATE_CATEGORIES
            for ch in text):
        raise ValueError(f"invalid integration config {what}")
    return text or None


def config_int_or_default(value: Any, default: int,
                          low: int, high: int) -> int:
    """timeout/max_retries：真整数钳带宽，垃圾回默认不崩。"""
    if type(value) is not int:
        return default
    if type(low) is not int or type(high) is not int \
            or not low <= value <= high:
        return default
    return value


def status_count(value: Any) -> int:
    """status 计数清洗：真整数非负封顶，垃圾读 0。"""
    from src.common.policy_value import clamped_int
    return clamped_int(value, 0, 0, 10 ** 12)


def status_seconds(value: Any) -> float:
    """status 时长/时刻清洗：有限非负数，垃圾读 0.0。"""
    num = finite_number_or_none(value)
    if num is None or num < 0:
        return 0.0
    return min(num, 10 ** 12)


def status_moment_or_none(value: Any) -> Optional[float]:
    num = status_seconds(value)
    return num if num > 0 else None


def detail_text(value: Any) -> str:
    """审计/错误详情进留痕前脱敏有界单行。"""
    text = value if type(value) is str else ""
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
    if type(value) is bool:
        return value
    if type(value) is str:
        # flag-check: off/disabled/none/null read healthy.
        if len(value) > 4096:
            return True
        return value.strip().lower() not in (
            "", "false", "0", "no", "off", "disabled",
            "none", "null")
    if type(value) in (int, float):
        # {"id": 0} 此前键值 0 读健康（adapter-check）。
        number = finite_number_or_none(value)
        return number is not None and number > 0
    # flag-check: only exact containers keep the empty-result
    # contract; arbitrary objects never read healthy.
    return type(value) in (list, tuple, dict)


def metadata_copy(value: Any) -> dict:
    """注册表 metadata / status extra 出参拷贝：JSON 安全有界，
    凭据键掩码，调用方事后改嵌套不毒化存量。"""
    if type(value) is not dict:
        return {}
    from src.common.enterprise_value import ent_plain
    cleaned = ent_plain(value)
    return cleaned if type(cleaned) is dict else {}


def _has_bad_chars(text: str, *, space: bool = False) -> bool:
    for ch in text:
        if unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES:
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
            text, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        raise ValueError(
            "invalid integration config base_url") from None
    if parsed.has_userinfo or "?" in text or "#" in text:
        raise ValueError("invalid integration config base_url")
    return text


def credential_or_none(value: Any, *, space: bool = False) -> Optional[str]:
    """凭据文字：单行有界、无控制/格式字符；令牌类另拒空白
    （请求头注入/双向格式字符此前照收进 Authorization）。"""
    if type(value) is not str or len(value) > 8256:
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
    if type(value) is not dict or _depth > 8:
        return {}

    def _copy(item: Any, depth: int) -> Any:
        if depth > 8:
            return None
        if type(item) is dict:
            return {k: _copy(v, depth + 1)
                    for k, v in list(item.items())[:1000]}
        if type(item) is list:
            return [_copy(v, depth + 1) for v in item[:1000]]
        if type(item) is tuple:
            return tuple(_copy(v, depth + 1) for v in item[:1000])
        if type(item) in (set, frozenset):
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
    if type(value) is not str or not value:
        return None
    from src.common.redaction import redact_text

    return redact_text(value)[:4000] or None


status_code_or_none = _http_status_or_none


def finite_wait(value: Any, cap: float = 3600.0) -> float:
    """等待秒数：真有限数钳 [0,cap]，bool/字符串/垃圾读 0。"""
    num = finite_number_or_none(value)
    if num is None:
        return 0.0
    cap_n = finite_number_or_none(cap)
    if cap_n is None:
        return 0.0
    return min(max(num, 0.0), cap_n)


_CREDENTIAL_HEADER_PARTS = {
    "authorization", "cookie", "token", "secret", "password",
    "passwd", "pwd", "bearer", "jwt", "otp", "pin", "dsn",
    "csrf", "xsrf", "credential", "credentials", "auth",
}


def header_is_credential(name: Any) -> bool:
    """请求头名是否凭据形（段判定，X-Api-Key-2/Api-Key/
    X-Auth-Token 此前不在三名白名单，日志原样）。"""
    if type(name) is not str:
        return True
    parts = [p for p in name.lower().replace("_", "-").split("-")
             if p]
    if "key" in parts or "apikey" in parts:
        return True
    return any(p in _CREDENTIAL_HEADER_PARTS for p in parts)


def log_line_text(value: Any, limit: int = 500) -> str:
    """日志单行文字：脱敏、折叠空白、截断（URL 查询令牌与
    方法换行伪造日志行此前原样）。"""
    if type(limit) is not int:
        return ""
    if type(value) in (bytes, bytearray):
        text = bytes(value).decode("utf-8", errors="replace")
    elif type(value) is str:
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
    if type(value) not in (list, tuple) or len(value) > limit:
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
    if type(value) is not str or len(value) > 65536:
        return []
    from src.common.atomic_value import strict_json_loads
    ok, parsed = strict_json_loads(value)
    if not ok:
        return []
    if type(parsed) is not list:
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
    if type(value) is str and value in (
            "not_connected", "saved_unverified",
            "connected", "invalid"):
        return value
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
    num = finite_number_or_none(value)
    if num is None or num <= 0:
        return 600.0
    return min(num, 3600.0)


# ---- connect-check-b 残留面（20261227）----


def permission_verdict_or_none(value: Any) -> Optional[dict]:
    """permission_center evaluate 裁定：exact dict、allowed/
    requires_approval 只认真 bool，文字字段脱敏呈现；垃圾
    裁定读 None（调用方 fail-closed 拒绝，绝不假放行）。"""
    if type(value) is not dict:
        return None
    allowed = value.get("allowed")
    requires = value.get("requires_approval")
    if type(allowed) is not bool:
        return None
    if requires is not None and type(requires) is not bool:
        return None
    out: dict = {"allowed": allowed,
                 "requires_approval": requires is True}
    for key in ("capability_state", "reason", "reserved_boundary",
                "sensitive_boundary", "approval_tier",
                "approval_reason"):
        item = value.get(key)
        out[key] = detail_text(item) or None \
            if type(item) is str else None
    return out


def approval_request_out(value: Any) -> Optional[dict]:
    """审批单回吐：exact dict 白名单字段判定，垃圾读 None。"""
    if type(value) is not dict:
        return None
    rid = display_text_or(value.get("request_id"))
    if not rid:
        return None
    return {"request_id": rid,
            "status": display_text_or(value.get("status")) or None,
            "approver": display_text_or(value.get("approver")) or None}


def probe_result_or_none(value: Any) -> Optional[tuple]:
    """健康 probe 结果：exact bool 或 (bool, detail, kind) 元组，
    detail/kind 脱敏有界；假值字符串/容器读 None（fail-closed）。"""
    if type(value) is bool:
        return (value, "upstream_probe_ok" if value else "probe_failed",
                "" if value else "probe_failed")
    if type(value) is tuple and 1 <= len(value) <= 3 \
            and type(value[0]) is bool:
        ok = value[0]
        detail = detail_text(value[1]) if len(value) > 1 else ""
        kind = display_text_or(value[2]) if len(value) > 2 else ""
        return (ok, detail or ("upstream_probe_ok" if ok
                               else "probe_failed"),
                kind or ("" if ok else "probe_failed"))
    return None


def incident_id_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 1, 10 ** 12)


def credential_doc_or_none(value: Any) -> Optional[dict]:
    """存量凭据 JSON：严格解析 exact dict，重复键换令牌拒绝。"""
    if type(value) is not str or len(value) > 65536:
        return None
    from src.common.atomic_value import strict_json_loads
    ok, doc = strict_json_loads(value)
    return doc if ok and type(doc) is dict else None


def context_principal(value: Any) -> str:
    return display_text_or(value)


def context_owners(principal: Any, subtree: Any) -> list:
    """调用者子树：只认 exact list/tuple 判定条目，裸串绝不
    逐字拆、容器/secret 条目丢弃；垃圾回落本人。"""
    me = context_principal(principal)
    if type(subtree) in (list, tuple) and len(subtree) <= 256:
        out: list = []
        for item in subtree:
            text = display_text_or(item)
            if text and text not in out:
                out.append(text)
        if out:
            return out
    return [me] if me else []
