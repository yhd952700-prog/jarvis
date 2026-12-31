"""Model Hub 模型发现 + 连接测试：按 protocol 真实拉上游模型列表。

协议端点：
- ``openai_chat``        GET {base}/models            （Authorization: Bearer）
- ``anthropic_messages`` GET {base}/v1/models         （x-api-key + anthropic-version）
- ``gemini_generate``    GET {base}/v1beta/models?key=（Key 只进查询串，
  绝不进日志/异常/返回值）
- ``ollama``             GET {base}/api/tags

统一模型形状：{upstream_model_id, display_name, capabilities,
capability_source, context_length}。能力默认全开放并标
``capability_source="unknown"``；上游明确给出能力信息时标 ``"provider"``。
不支持的 protocol 返回 ``discovery_supported: False``，不假装。

SSRF：每次请求前复用仓库 ``src/ai/net_guard.py`` 校验；私网 LAN/
链路本地/元数据 endpoint 仅本地类型（ollama / lm_studio / vllm）
可达，其余类型在发请求前即拒绝。loopback 字面量（127.0.0.1/
localhost/::1）是 owner 显式配置的本机端点，任何类型放行——
凭证只发往本机；域名解析到私网仍由 net_guard 拦截。
HTTP 经可注入 transport（见 oauth.py）。
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from src.model_gateway.provider_normalization import (
    UnknownProviderError,
    normalize_provider_id,
)

from src.common.catalog_value import context_length_or_none
from src.common.discovery_value import (
    MAX_MODELS, MAX_SCAN, display_name_or_none, host_class_or_none,
    model_id_or_none, protocol_or_empty, status_or_none,
    string_set_or_empty, upstream_text_or_empty,
)
from src.common.provider_value import (
    api_key_or_empty, base_url_or_none, timeout_or_none,
)

from .oauth import HttpResponse, Transport, OAuthTransportError, TransportTimeout, default_transport

__all__ = [
    "SUPPORTED_PROTOCOLS",
    "LOCAL_PROVIDER_TYPES",
    "discover_models",
    "test_connection",
]

SUPPORTED_PROTOCOLS = ("openai_chat", "anthropic_messages", "gemini_generate", "ollama")
LOCAL_PROVIDER_TYPES = frozenset({"ollama", "lm_studio", "vllm"})

_DEFAULT_CAPABILITIES = {"text": True, "tools": True, "vision": True, "streaming": True}


def _error(code: str, message: str) -> Dict[str, str]:
    return {"code": code, "message": message}


def _model(
    upstream_id: str,
    display_name: Optional[str] = None,
    *,
    capabilities: Optional[Dict[str, bool]] = None,
    capability_source: str = "unknown",
    context_length: Optional[int] = None,
) -> Dict[str, Any]:
    return {
        "upstream_model_id": upstream_id,
        "display_name": display_name_or_none(display_name) or upstream_id,
        "capabilities": capabilities or dict(_DEFAULT_CAPABILITIES),
        "capability_source": capability_source,
        "context_length": context_length_or_none(context_length),
    }


# ---------------------------------------------------------------------------
# 各协议响应解析
# ---------------------------------------------------------------------------


def _parse_openai(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if type(payload) is not dict or type(payload.get("data")) is not list:
        return None
    models = []
    seen = set()
    for item in payload["data"][:MAX_SCAN]:
        if len(models) >= MAX_MODELS:
            break
        if type(item) is not dict:
            continue
        upstream_id = model_id_or_none(item.get("id"))
        if not upstream_id or upstream_id in seen:
            continue
        seen.add(upstream_id)
        models.append(
            _model(
                upstream_id,
                display_name_or_none(item.get("display_name"))
                or display_name_or_none(item.get("name")),
                context_length=context_length_or_none(
                    item.get("context_length"))
                or context_length_or_none(item.get("max_model_len")),
            )
        )
    return models


def _parse_anthropic(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if type(payload) is not dict or type(payload.get("data")) is not list:
        return None
    models = []
    seen = set()
    for item in payload["data"][:MAX_SCAN]:
        if len(models) >= MAX_MODELS:
            break
        if type(item) is not dict:
            continue
        upstream_id = model_id_or_none(item.get("id"))
        if not upstream_id or upstream_id in seen:
            continue
        seen.add(upstream_id)
        models.append(
            _model(
                upstream_id,
                item.get("display_name"),
                context_length=item.get("max_input_tokens"),
            )
        )
    return models


def _parse_gemini(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if type(payload) is not dict or type(payload.get("models")) is not list:
        return None
    models = []
    seen = set()
    for item in payload["models"][:MAX_SCAN]:
        if len(models) >= MAX_MODELS:
            break
        if type(item) is not dict:
            continue
        upstream_id = model_id_or_none(item.get("name"))
        if not upstream_id:
            continue
        if upstream_id.startswith("models/"):
            upstream_id = upstream_id[len("models/"):]
            if not upstream_id:
                continue
        if upstream_id in seen:
            continue
        seen.add(upstream_id)
        raw_methods = item.get("supportedGenerationMethods")
        methods = string_set_or_empty(raw_methods)
        if type(raw_methods) in (list, tuple):
            # Method names judge case-insensitively, same as
            # ollama families: a case variant is not "no text".
            lowered = {m.lower() for m in methods}
            caps = {
                "text": "generatecontent" in lowered,
                "tools": "generatecontent" in lowered,
                "vision": "generatecontent" in lowered,
                "streaming": "streamgeneratecontent" in lowered,
            }
            models.append(
                _model(
                    upstream_id,
                    item.get("displayName"),
                    capabilities=caps,
                    capability_source="provider",
                    context_length=item.get("inputTokenLimit"),
                )
            )
        else:
            models.append(
                _model(
                    upstream_id,
                    item.get("displayName"),
                    context_length=item.get("inputTokenLimit"),
                )
            )
    return models


def _parse_ollama(payload: Any) -> Optional[List[Dict[str, Any]]]:
    if type(payload) is not dict or type(payload.get("models")) is not list:
        return None
    models = []
    seen = set()
    for item in payload["models"][:MAX_SCAN]:
        if len(models) >= MAX_MODELS:
            break
        if type(item) is not dict:
            continue
        upstream_id = model_id_or_none(item.get("name")) \
            or model_id_or_none(item.get("model"))
        if not upstream_id or upstream_id in seen:
            continue
        seen.add(upstream_id)
        details = item.get("details") if type(item.get("details")) is dict else {}
        families = string_set_or_empty(details.get("families"))
        if families:
            caps = dict(_DEFAULT_CAPABILITIES)
            caps["vision"] = "clip" in {f.lower() for f in families}
            models.append(
                _model(upstream_id, capabilities=caps, capability_source="provider")
            )
        else:
            models.append(_model(upstream_id))
    return models


_PARSERS = {
    "openai_chat": _parse_openai,
    "anthropic_messages": _parse_anthropic,
    "gemini_generate": _parse_gemini,
    "ollama": _parse_ollama,
}


def _request_spec(
    protocol: str, base_url: str, api_key: Optional[str]
) -> tuple:
    """返回 (url, headers, params)。Key 按各协议官方方式携带。"""
    base = (base_url or "").rstrip("/")
    if protocol == "openai_chat":
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return f"{base}/models", headers, None
    if protocol == "anthropic_messages":
        url = f"{base}/models" if base.endswith("/v1") else f"{base}/v1/models"
        headers = {"Accept": "application/json", "anthropic-version": "2023-06-01"}
        if api_key:
            headers["x-api-key"] = api_key
        return url, headers, None
    if protocol == "gemini_generate":
        url = f"{base}/models" if base.endswith("/v1beta") else f"{base}/v1beta/models"
        params = {"key": api_key} if api_key else None
        return url, {"Accept": "application/json"}, params
    # ollama
    return f"{base}/api/tags", {"Accept": "application/json"}, None


# ---------------------------------------------------------------------------
# SSRF 防护
# ---------------------------------------------------------------------------


def _is_private_literal_host(base_url: str) -> bool:
    # Alternate spellings (2130706433, 192.168.1, metadata decimal)
    # classify in discovery_value; garbage fails closed as private.
    return host_class_or_none(base_url) not in ("public", "loopback")


def _is_loopback_literal_host(base_url: str) -> bool:
    return host_class_or_none(base_url) == "loopback"


def _default_validate_target(base_url: str, *, allow_loopback: bool, has_credential: bool) -> None:
    try:
        from ..ai.net_guard import assert_safe_runtime_target
    except ImportError:  # src 在 sys.path 时 model_hub 为顶层包
        from src.ai.net_guard import assert_safe_runtime_target

    assert_safe_runtime_target(
        base_url,
        context="模型服务",
        allow_loopback=allow_loopback,
        has_credential=has_credential,
    )


# ---------------------------------------------------------------------------
# 发现 + 连接测试
# ---------------------------------------------------------------------------

_STATUS_ERRORS = {
    401: ("unauthorized", "上游返回 401：API Key 无效或未提供。"),
    403: ("forbidden", "上游返回 403：该 Key 无权访问此端点。"),
    404: ("not_found", "上游返回 404：发现端点不存在，请检查 Base URL 与协议是否匹配。"),
    429: ("rate_limited", "上游返回 429：请求被限流，请稍后再试。"),
}


def _upstream_error_message(payload: Any, api_key: Optional[str]) -> str:
    """提取上游真错误说明（OpenAI/Anthropic/Gemini 形状），脱敏截断。

    上游偶尔把请求凭证回显进 message——凡含本次 api_key 原文一律
    替换，绝不让 Key 经错误信息回流 UI/日志。
    """
    text = ""
    if type(payload) is dict:
        err = payload.get("error")
        if type(err) is dict:
            text = upstream_text_or_empty(err.get("message")) \
                or upstream_text_or_empty(err.get("status"))
        elif type(err) is str:
            text = upstream_text_or_empty(err)
        if not text:
            text = upstream_text_or_empty(payload.get("message")) \
                or upstream_text_or_empty(payload.get("detail"))
    text = " ".join(text.split())[:240]
    if api_key and api_key in text:
        text = text.replace(api_key, "[redacted]")
    if api_key:
        # Percent-encoded echo (gemini key travels in the query
        # string; an upstream may reflect it encoded) is the same
        # credential -- redact every encoding/case variant (d).
        import re as _re
        from urllib.parse import quote as _quote

        for encoded in {_quote(api_key, safe=""),
                        _quote(api_key, safe="/")}:
            if encoded != api_key:
                pattern = _re.escape(encoded).replace(
                    r"\%", "%").replace("%", "%")
                pattern = _re.sub(
                    r"%([0-9A-Fa-f]{2})",
                    lambda m: "%(?i:" + m.group(1) + ")", pattern)
                text = _re.sub(pattern, "[redacted]", text)
    if api_key and len(api_key) >= 8:
        # Split/entity/percent/base64 echo of this key is the
        # same credential (discovery-check g): compact alnum
        # comparison after decoding/demarking, whole upstream
        # text redacts rather than reassembling past exact
        # replacement.
        import base64 as _base64
        import html as _html
        import unicodedata as _unicodedata
        from urllib.parse import unquote as _unquote

        decoded = text
        for _ in range(3):
            nxt = _html.unescape(_unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt

        def _compact(value: str) -> str:
            return "".join(
                ch for ch in _unicodedata.normalize(
                    "NFKD", value).casefold() if ch.isalnum())

        compact_text = _compact(decoded)
        key_bytes = api_key.encode()
        needles = {
            _compact(api_key),
            _compact(_base64.b64encode(key_bytes).decode()),
            _compact(_base64.urlsafe_b64encode(
                key_bytes).decode()),
            _compact(key_bytes.hex()),
        }
        if any(needle and needle in compact_text
               for needle in needles):
            return "[redacted]"
    # Other credential forms delegate to the redaction sole
    # authority (AIza/x-api-key/api_key=/ghp_/sk-/Bearer/...).
    from src.common.redaction import redact_text

    return redact_text(text)[:240]


def discover_models(
    *,
    protocol: str,
    base_url: str,
    api_key: Optional[str] = None,
    provider_type: Optional[str] = None,
    transport: Optional[Transport] = None,
    timeout: float = 10.0,
    validate_target: Optional[Callable[..., None]] = _default_validate_target,
) -> Dict[str, Any]:
    """真实请求发现端点并解析；永不抛业务异常，错误结构化返回且已脱敏。"""
    proto = protocol_or_empty(protocol)
    if proto not in SUPPORTED_PROTOCOLS:
        return {
            "discovery_supported": False,
            "models": [],
            "error": _error(
                "discovery_unsupported",
                "该协议不支持自动发现模型，请手动填写模型 ID。",
            ),
        }
    # Base URL / key / timeout judged by provider_value sole
    # authority: userinfo/query/fragment base URLs and container or
    # CRLF keys never reach the wire (discovery-check b).
    clean_base = base_url_or_none(base_url)
    if not clean_base:
        # Octal private literal (030052000001) reads phone-like
        # to base-URL PII judgement; classify SSRF first when the
        # numeric host is a real private inet_aton address.
        from urllib.parse import urlparse as _urlparse

        from src.common.discovery_value import numeric_host_ok

        _host = ""
        if type(base_url) is str:
            try:
                _host = _urlparse(base_url).hostname or ""
            except ValueError:
                _host = ""
        if _host and numeric_host_ok(_host) \
                and host_class_or_none(base_url) == "private":
            return {
                "discovery_supported": True,
                "models": [],
                "error": _error(
                    "ssrf_blocked",
                    "该地址指向私网，仅 Ollama / LM Studio / vLLM 本地类型允许，已拒绝请求。"),
            }
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("invalid_config", "缺少 Base URL。"),
        }
    base_url = clean_base
    api_key = api_key_or_empty(api_key) or None
    timeout = timeout_or_none(timeout) or 10.0

    # 本地类型判定经唯一归一核心（LM-Studio -> lm_studio）；未知
    # provider/protocol 一律非本地，私网 SSRF 门 fail-closed。
    try:
        is_local = normalize_provider_id(
            provider_type or proto) in LOCAL_PROVIDER_TYPES
    except UnknownProviderError:
        is_local = False
    is_loopback = _is_loopback_literal_host(base_url)
    # 私网字面量（非 loopback）：非本地类型发请求前即拒（确定性，
    # 不依赖 DNS）。loopback 字面量为显式本机端点，放行。
    if _is_private_literal_host(base_url) and not is_local and not is_loopback:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error(
                "ssrf_blocked",
                "该地址指向私网，仅 Ollama / LM Studio / vLLM 本地类型允许，已拒绝请求。",
            ),
        }
    if validate_target is not None:
        try:
            validate_target(
                base_url, allow_loopback=is_local or is_loopback,
                has_credential=bool(api_key)
            )
        except Exception:
            return {
                "discovery_supported": True,
                "models": [],
                "error": _error(
                    "ssrf_blocked", "目标地址未通过出站安全校验，已拒绝请求。"
                ),
            }

    url, headers, params = _request_spec(proto, base_url, api_key)
    if transport is not None and not callable(transport):
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("network_error", "无法连接上游服务，请检查 Base URL 与网络。"),
        }
    send = transport if transport is not None else default_transport
    try:
        resp: HttpResponse = send(
            "GET", url, headers=headers, params=params, data=None, timeout=timeout
        )
    except TransportTimeout:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("timeout", "请求上游发现端点超时。"),
        }
    except OAuthTransportError:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("network_error", "无法连接上游服务，请检查 Base URL 与网络。"),
        }
    except Exception:
        # Never raise / never echo: a transport failure carrying a
        # credential in its message reads as plain network_error.
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("network_error", "无法连接上游服务，请检查 Base URL 与网络。"),
        }

    try:
        raw_status = getattr(resp, "status_code", None)
        json_data = getattr(resp, "json_data", None)
    except Exception:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("network_error", "无法连接上游服务，请检查 Base URL 与网络。"),
        }
    status = status_or_none(raw_status)
    if status is None:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error("network_error", "无法连接上游服务，请检查 Base URL 与网络。"),
        }
    if status != 200:
        code, message = _STATUS_ERRORS.get(
            status,
            (
                "upstream_error",
                f"上游返回 HTTP {status}，模型发现失败。",
            ),
        )
        upstream = _upstream_error_message(
            json_data, api_key)
        if upstream:
            message = f"{message}上游说明：{upstream}"
        return {"discovery_supported": True, "models": [], "error": _error(code, message)}

    models = _PARSERS[proto](json_data)
    if models is None:
        return {
            "discovery_supported": True,
            "models": [],
            "error": _error(
                "invalid_response", "上游响应不是预期的模型列表形状，请检查协议与 Base URL。"
            ),
        }
    return {"discovery_supported": True, "models": models, "error": None}


def test_connection(
    *,
    protocol: str,
    base_url: str,
    api_key: Optional[str] = None,
    provider_type: Optional[str] = None,
    transport: Optional[Transport] = None,
    timeout: float = 10.0,
    validate_target: Optional[Callable[..., None]] = _default_validate_target,
) -> Dict[str, Any]:
    """真实请求发现端点验证连通性与凭据；返回 {ok, error{code,message}}。"""
    result = discover_models(
        protocol=protocol,
        base_url=base_url,
        api_key=api_key,
        provider_type=provider_type,
        transport=transport,
        timeout=timeout,
        validate_target=validate_target,
    )
    if result["error"] is not None:
        return {
            "ok": False,
            "discovery_supported": result["discovery_supported"],
            "model_count": 0,
            "error": result["error"],
        }
    return {
        "ok": True,
        "discovery_supported": True,
        "model_count": len(result["models"]),
        "error": None,
    }
