"""Model Hub OAuth：订阅快捷预设 + 自定义 OAuth/OIDC 授权码流程（PKCE S256）。

诚实态原则（2026-12-26 订阅登录核查，docs/SUBSCRIPTION-LOGIN-20261226.md）：
- 只有 ChatGPT 有面向第三方应用的官方订阅流程（Sign in with
  ChatGPT plan usage，官方 authorization/token 端点 + plan-usage
  scopes）；仍要求调用方提供自己注册/动态注册的 ``client_id``，
  未提供时明确报错，绝不内置冒充的 client_id 假装可连。
- Claude（身份/Linked billing 不是订阅推理，Anthropic 明文禁止
  第三方路由 Pro/Max 凭证）、Gemini（无官方第三方订阅额度流程）
  与 Grok / Copilot / Qwen / Kimi / GLM 同标 ``pending_official``：
  明确返回不支持 + API Key 回退提示，绝不绕过（不抓 cookie、
  不模拟登录、不借用他人 client_id）。
- Token 只经 SecretStore 接口（get/set/delete）存取，函数返回值与异常
  绝不回显 access_token / refresh_token / code / code_verifier。

HTTP 经可注入 transport 发出（便于测试）；默认 transport 优先 httpx
（仓库声明依赖），不可用时回退 urllib 且禁用重定向跟随。
"""
from __future__ import annotations

import math
import json
import os
import re
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol
from urllib.parse import urlencode

# PKCE S256 计算唯一权威在 src/common/pkce（Authlib rfc7636 委托，
# 全球扩展第十三批分片 B 真替换手写 sha256+base64url）；此处只
# re-export 保既有调用面，非法 verifier 在单出口 fail-closed。
from src.common.atomic_value import strict_json_loads
from src.common.duration_value import bounded_duration
from src.common.hub_value import (
    bundle_or_none, clock_or_none,
    token_or_none,
)
from src.common.oauth_value import (
    MAX_CODE, MAX_EXPIRES_AHEAD, MAX_NAME, MAX_STATE,
    bundle_raw_or_none,
    authorize_url_has_reserved_query,
    client_id_or_none, declared_list_or_none,
    discovery_doc_or_none, discovery_scopes_cleaned,
    error_code_or_default,
    error_message_or_default, extra_params_judged,
    known_fields_or_none,
    oauth_label_or_none, opaque_or_none, scopes_judged,
    endpoint_text_or_none, secret_name_or_none, secret_ref_or_none,
    status_or_none,
    timeout_or_none, token_payload_judged,
)
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    challenge_or_none, declared_s256_or_none, verifier_or_none)
from src.common.session_value import scope_id_or_none
from src.common.preset_value import (
    preset_id_for_message,
    preset_id_or_none,
    subscription_fields_or_none,
)
from src.common.url_parse import UrlParseError, parse_absolute_url
from src.common.policy_value import HTTP_SCHEMES

__all__ = [
    "HttpResponse",
    "Transport",
    "OAuthTransportError",
    "TransportTimeout",
    "default_transport",
    "SecretStoreLike",
    "OAuthError",
    "OAuthUnsupportedError",
    "SubscriptionPreset",
    "SUBSCRIPTION_PRESETS",
    "list_subscription_presets",
    "get_subscription_preset",
    "CustomOAuthConfig",
    "validate_custom_oauth_config",
    "generate_state",
    "generate_code_verifier",
    "code_challenge_s256",
    "build_authorization_url",
    "exchange_code",
    "refresh_token",
    "resolve_oauth_config",
    "config_from_stored",
    "discover_oidc_config",
    "parse_token_bundle",
    "bundle_expired",
    "ensure_fresh_access_token",
    "is_loopback_url",
]

# ---------------------------------------------------------------------------
# 可注入 HTTP transport
# ---------------------------------------------------------------------------


@dataclass
class HttpResponse:
    status_code: int
    json_data: Any = None
    text: str = ""

    def __post_init__(self) -> None:
        # oauth-check: garbage status/text never repr-ride into
        # error messages; unknown status reads 0 (not success).
        judged = status_or_none(self.status_code)
        self.status_code = judged if judged is not None else 0
        # oauth-check-c: exact text only; an evil str slice hook
        # must never manufacture the retained body.
        self.text = self.text[:2000] if type(self.text) is str else ""


class OAuthTransportError(RuntimeError):
    """网络层失败。消息已脱敏：不含 URL 查询串（可能带 Key）、不含凭据。"""


class TransportTimeout(OAuthTransportError):
    """请求超时。"""


# transport(method, url, *, headers, params, data, timeout) -> HttpResponse
# data 为表单 dict（application/x-www-form-urlencoded）或 None。
Transport = Callable[..., HttpResponse]


def _env_proxy_for(url: str) -> Optional[str]:
    """该 URL 按环境配置应走的代理（无则 None；回环目标永不走代理）。

    判定唯一权威 ``src.common.proxy_value.env_proxy_for_url``
    （proxy-check 收敛：exact scheme 不跨回退、NO_PROXY 并集口径、
    回环全形、垃圾代理读直连）。此前自写版跨 scheme 回退把只为
    http 配的代理挂到 https 凭证请求上，且不认 NO_PROXY 通配。
    """
    from src.common.proxy_value import env_proxy_for_url

    return env_proxy_for_url(url)


def default_transport(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, str]] = None,
    data: Optional[Dict[str, str]] = None,
    timeout: float = 10.0,
) -> HttpResponse:
    """真实 HTTP：httpx 优先，urllib 回退；不跟随重定向（防 SSRF 跳转）。

    出站代理：按环境代理配置（HTTP_PROXY/HTTPS_PROXY/NO_PROXY，与
    ``net_guard.request_uses_proxy`` 同口径）显式挂载——许多部署环境
    只允许经代理出站，``trust_env=False`` 直连会全部 network_error
    （W3 真联调实测）。代理地址只进 httpx 挂载，绝不进日志/异常；
    目标 SSRF 校验在调用方（discovery）发请求前已完成，回环目标
    不走代理。
    """
    proxy = _env_proxy_for(url)
    try:
        import httpx
    except ImportError:
        httpx = None  # type: ignore[assignment]
    if httpx is not None:
        # trust_env=False 会连 SSL_CERT_FILE 一起忽略：企业/代理环境
        # 自定义 CA 时证书校验必失败（W3 真联调实测）。显式按
        # SSL_CERT_FILE 建上下文，其余仍不读环境。
        verify: Any = True
        ca_file = (os.environ.get("SSL_CERT_FILE") or "").strip()
        # ci40: plain-http (loopback fake provider) never
        # uses TLS; a garbage CA file must not break it.
        if ca_file and url.casefold().startswith("https://"):
            # cert-check-b: garbage/missing CA fails closed neutral,
            # never traceback, never silent system-trust fallback.
            from src.common.cert_value import judged_ca_context

            verify = judged_ca_context(ca_file)
            if verify is None:
                raise OAuthTransportError("自定义 CA 证书不可用。") from None
        try:
            with httpx.Client(
                timeout=timeout,
                follow_redirects=False,
                trust_env=False,
                proxy=proxy,
                verify=verify,
            ) as client:
                resp = client.request(
                    method, url, headers=headers or {}, params=params, data=data
                )
        except httpx.TimeoutException:
            raise TransportTimeout("请求上游服务超时。") from None
        except httpx.HTTPError:
            raise OAuthTransportError("无法连接上游服务。") from None
        # oauth-check-c: duplicate-key/NaN upstream JSON never
        # swaps the token payload (strict sole authority).
        ok, payload = strict_json_loads(resp.text[:1_000_000])
        return HttpResponse(resp.status_code, payload if ok else None,
                            resp.text[:2000])

    import urllib.error
    import urllib.request

    full_url = url
    if params:
        sep = "&" if "?" in url else "?"
        full_url = url + sep + urlencode(params)
    body = urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(full_url, data=body, method=method)
    for key, value in (headers or {}).items():
        req.add_header(key, value)
    if body is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args: Any, **kwargs: Any) -> None:
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(1_000_000)
            status = resp.status
    except urllib.error.HTTPError as exc:  # 4xx/5xx/3xx 也是真实响应
        raw = exc.read(1_000_000) if hasattr(exc, "read") else b""
        status = exc.code
    except TimeoutError:
        raise TransportTimeout("请求上游服务超时。") from None
    except (urllib.error.URLError, OSError):
        raise OAuthTransportError("无法连接上游服务。") from None
    text = raw.decode("utf-8", "replace")
    ok, payload = strict_json_loads(text) if text else (False, None)
    if not ok:
        payload = None
    return HttpResponse(status, payload, text[:2000])


class SecretStoreLike(Protocol):
    """与 src.security.secret_store.SecretStore 对齐的最小接口。

    get 可选 space_id（secret-space-ui）：给定（含 ""）时跨 Space
    不可见；旧式注入 store 无此 kwarg 时调用方退回普通 get。
    """

    def get(self, name: str, space_id: Any = None) -> Optional[str]:
        ...

    def set(self, name: str, value: str) -> None:
        ...

    def delete(self, name: str) -> bool:
        ...


# ---------------------------------------------------------------------------
# 错误
# ---------------------------------------------------------------------------


class OAuthError(RuntimeError):
    """OAuth 流程错误：``code`` 机器可读，``message`` 可直接展示且已脱敏。"""

    def __init__(self, code: str, message: str) -> None:
        # oauth-check: container code/message judged, never repr.
        self.code = error_code_or_default(code)
        self.message = error_message_or_default(message)
        super().__init__(self.message)


class OAuthUnsupportedError(OAuthError):
    """该订阅无官方授权：明确不支持，并给出 API Key 回退提示。"""

    def __init__(self, preset: "SubscriptionPreset") -> None:
        super().__init__(
            "pending_official",
            f"{preset.display_name} 暂无面向第三方应用的官方订阅授权，"
            "不能通过 OAuth 连接；请改用 API Key 连接（在服务商控制台创建 Key 后填入）。",
        )
        self.preset_id = preset.id
        self.fallback = "api_key"


# ---------------------------------------------------------------------------
# 订阅快捷预设
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SubscriptionPreset:
    id: str
    display_name: str
    # "official_oauth" | "pending_official"
    status: str
    authorization_url: Optional[str] = None
    token_url: Optional[str] = None
    scopes: tuple = ()
    extra_authorize_params: Dict[str, str] = field(default_factory=dict)
    note: str = ""
    # 授权成功后建 provider 用的模型协议与官方 API 基址。注意：订阅
    # OAuth token 是否被官方 API 端点接受以各家政策为准，发现/测试
    # 会如实呈现上游结果（401 即 401），不假装已连接。
    protocol: str = "openai_chat"
    default_base_url: Optional[str] = None

    def __post_init__(self) -> None:
        # preset-check: construction shape judged by the sole
        # authority; extra params become an immutable copy so a
        # caller cannot poison the shared preset (state/PKCE).
        judged = subscription_fields_or_none(
            pid=self.id, display_name=self.display_name,
            status=self.status,
            authorization_url=self.authorization_url,
            token_url=self.token_url, scopes=self.scopes,
            extra_authorize_params=self.extra_authorize_params,
            note=self.note, protocol=self.protocol,
            default_base_url=self.default_base_url)
        if judged is None:
            raise ValueError("subscription preset shape is invalid")
        for key, value in judged.items():
            object.__setattr__(self, key, value)

    @property
    def supported(self) -> bool:
        return self.status == "official_oauth"

    def to_public_dict(self) -> Dict[str, Any]:
        """给 UI 的诚实态视图：pending 预设明确 supported=False + 回退方式。"""
        return {
            "id": self.id,
            "display_name": self.display_name,
            "status": self.status,
            "supported": self.supported,
            # 诚实态显式字段：预设本身永不等于已配置/已连接。
            # official_oauth 须调用方自备 client_id 才可发起
            # （未提供时 start 返回 client_id_required）；
            # pending_official 无官方授权。configured 恒 False：
            # 真实连接状态只看 provider 行 status（真实测试置位）。
            "requires_client_id": self.supported,
            "configured": False,
            "connection_state": (
                "not_configured" if self.supported else "pending_official"),
            "fallback": None if self.supported else "api_key",
            "message": (
                "官方 OAuth 授权（需提供自己注册的 client_id）"
                if self.supported
                else "暂无官方订阅授权，请改用 API Key 连接"
            ),
            "note": self.note,
            "protocol": self.protocol,
            "default_base_url": self.default_base_url,
        }


SUBSCRIPTION_PRESETS: Dict[str, SubscriptionPreset] = {
    preset.id: preset
    for preset in (
        SubscriptionPreset(
            id="chatgpt",
            display_name="ChatGPT (OpenAI)",
            status="official_oauth",
            authorization_url="https://auth.openai.com/api/accounts/authorize",
            token_url="https://auth.openai.com/api/accounts/oauth/token",
            scopes=("openid", "profile", "email", "offline_access",
                    "resource.invoke", "chatgpt.tokens.use.direct"),
            extra_authorize_params={"resource": "https://api.openai.com/v1"},
            note="Sign in with ChatGPT 官方订阅流程（plan usage）；client_id 须为调用方自己注册/动态注册的应用，授权后用订阅额度走 Responses API，未验证前不算已连接。",
            protocol="openai_chat",
            default_base_url="https://api.openai.com/v1",
        ),
        SubscriptionPreset(
            id="claude",
            display_name="Claude (Anthropic)",
            status="pending_official",
            note="Claude 订阅无第三方推理授权（Sign in with Claude 只做身份、Linked billing 按组织计费，Anthropic 明文禁止第三方路由 Pro/Max 凭证）；请用 Anthropic API Key。",
            protocol="anthropic_messages",
            default_base_url="https://api.anthropic.com",
        ),
        SubscriptionPreset(
            id="gemini",
            display_name="Gemini (Google)",
            status="pending_official",
            note="Google AI 订阅无官方第三方额度流程（借用 Gemini CLI 登录已被 Google 明文禁止）；请用 AI Studio / Vertex AI API Key。",
            protocol="gemini_generate",
            default_base_url="https://generativelanguage.googleapis.com",
        ),
        SubscriptionPreset(
            id="grok",
            display_name="Grok (xAI)",
            status="pending_official",
            note="xAI 未开放第三方订阅 OAuth；请用 xAI API Key。",
        ),
        SubscriptionPreset(
            id="copilot",
            display_name="Microsoft Copilot",
            status="pending_official",
            note="Copilot 订阅无第三方 OAuth 接入；请用 Azure OpenAI / GitHub Models API Key。",
        ),
        SubscriptionPreset(
            id="qwen",
            display_name="Qwen (通义千问)",
            status="pending_official",
            note="通义订阅无第三方 OAuth 接入；请用 DashScope API Key。",
        ),
        SubscriptionPreset(
            id="kimi",
            display_name="Kimi (Moonshot)",
            status="pending_official",
            note="Kimi 订阅无第三方 OAuth 接入；请用 Moonshot API Key。",
        ),
        SubscriptionPreset(
            id="glm",
            display_name="GLM (智谱)",
            status="pending_official",
            note="智谱订阅无第三方 OAuth 接入；请用智谱开放平台 API Key。",
        ),
    )
}


def list_subscription_presets() -> List[Dict[str, Any]]:
    return [p.to_public_dict() for p in SUBSCRIPTION_PRESETS.values()]


def get_subscription_preset(preset_id: str) -> SubscriptionPreset:
    judged = preset_id_or_none(preset_id, lower=True)
    preset = SUBSCRIPTION_PRESETS.get(judged) if judged else None
    if preset is None:
        raise OAuthError(
            "unknown_preset",
            f"未知的订阅预设：{preset_id_for_message(preset_id)}。")
    return preset


# ---------------------------------------------------------------------------
# 自定义 OAuth / OIDC 配置校验
# ---------------------------------------------------------------------------

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
# scope/extra 参数形状与保留参数判定唯一权威
# src/common/oauth_value（oauth-check）：裸串 scopes 绝不逐字拆、
# extra 绝不覆盖 state/PKCE 保留参数。


def is_loopback_url(url: str) -> bool:
    """URL 主机是否为 loopback 字面量（127.0.0.1/localhost/::1）。

    只认字面量不做 DNS：owner 显式配置的本机端点（本地 IdP、本地
    模型服务）可走 http 且豁免 SSRF 地址层；私网 LAN/元数据地址
    不在此列，仍一律拦截。
    """
    if type(url) is not str:
        return False
    try:
        host = parse_absolute_url(url).host
    except UrlParseError:
        return False
    return host in _LOOPBACK_HOSTS


@dataclass
class CustomOAuthConfig:
    name: str
    authorization_url: str
    token_url: str
    client_id: str
    scopes: List[str]
    redirect_uri: str
    # 公共客户端（PKCE）可无 secret；保密客户端经 SecretStore 引用，不明文存配置。
    client_secret_ref: Optional[str] = None
    extra_authorize_params: Dict[str, str] = field(default_factory=dict)


def _validate_endpoint(url: str, label: str, *,
                       allow_http_loopback: bool) -> str:
    # URL 校验解析唯一权威 src/common/url_parse（yarl 单出口，
    # 第二十批分片 A）：坏端口/空格主机/控制字符在此 fail-closed，
    # 旧面从不访问 .port、坏端口照收。策略与文案不变。
    judged_url = endpoint_text_or_none(url)
    if judged_url is None:
        raise OAuthError(
            "invalid_config", f"{label} 必须是完整的 https URL。")
    try:
        parsed = parse_absolute_url(judged_url, allowed_schemes=HTTP_SCHEMES)
    except UrlParseError:
        raise OAuthError(
            "invalid_config", f"{label} 必须是完整的 https URL。"
        ) from None
    if parsed.has_userinfo:
        raise OAuthError("invalid_config", f"{label} 不能包含用户名或密码。")
    if parsed.has_fragment:
        raise OAuthError("invalid_config", f"{label} 不能包含 fragment。")
    if parsed.scheme == "http" and not (
        allow_http_loopback and parsed.host in _LOOPBACK_HOSTS
    ):
        raise OAuthError(
            "invalid_config",
            f"{label} 必须使用 https（仅本机回调允许 http://127.0.0.1）。",
        )
    return judged_url


def validate_custom_oauth_config(config: CustomOAuthConfig) -> CustomOAuthConfig:
    """校验自定义 OAuth/OIDC 配置；不合法抛 OAuthError(invalid_config)。

    端点必须 https；唯一例外是 loopback 字面量 http（本机 IdP /
    本地开发授权服务，凭证只发往本机）。私网/公网 http 一律拒绝。
    """
    # oauth-check: direct-construct shapes judged by the sole
    # authority; containers refuse instead of crashing/repr.
    # oauth-check-c: read the instance dict (evil subclass
    # property hooks never run) and return a fresh exact config.
    fields = getattr(config, "__dict__", None)
    if type(fields) is not dict:
        raise OAuthError("invalid_config", "自定义 OAuth 配置形状不合法。")
    name = oauth_label_or_none(fields.get("name"), MAX_NAME)
    if name is None:
        raise OAuthError("invalid_config", "自定义 OAuth 必须填写名称（≤80 字）。")
    client_id = client_id_or_none(fields.get("client_id"))
    if client_id is None:
        raise OAuthError(
            "invalid_config",
            "自定义 OAuth 必须填写 client_id（不含空白/控制字符）。")
    authorization_url = _validate_endpoint(
        fields.get("authorization_url"), "authorization_url",
        allow_http_loopback=True)
    # pkce-check-c: a reserved param already in the URL query
    # duplicates the real state/PKCE pair appended later.
    if authorize_url_has_reserved_query(authorization_url):
        raise OAuthError(
            "invalid_config",
            "authorization_url 查询串不得预置 state/PKCE 等保留参数。")
    token_url = _validate_endpoint(
        fields.get("token_url"), "token_url", allow_http_loopback=True)
    redirect_uri = _validate_endpoint(
        fields.get("redirect_uri"), "redirect_uri",
        allow_http_loopback=True)
    scopes = scopes_judged(fields.get("scopes"))
    if scopes is None:
        raise OAuthError(
            "invalid_config",
            "自定义 OAuth 需要 1–32 个不重复的合法 scope（列表）。")
    extra = extra_params_judged(fields.get("extra_authorize_params"))
    if extra is None:
        raise OAuthError(
            "invalid_config",
            "extra_authorize_params 不合法或覆盖了保留参数"
            "（state/PKCE 等绝不许覆盖）。")
    secret_ref = None
    if fields.get("client_secret_ref") is not None:
        secret_ref = secret_ref_or_none(fields.get("client_secret_ref"))
        if secret_ref is None:
            raise OAuthError(
                "invalid_config",
                "client_secret_ref 必须是 SecretStore 中的键名（不含空白），"
                "不能直接填写 client_secret 明文。",
            )
    return CustomOAuthConfig(
        name=name, authorization_url=authorization_url,
        token_url=token_url, client_id=client_id, scopes=scopes,
        redirect_uri=redirect_uri, client_secret_ref=secret_ref,
        extra_authorize_params=extra)


def _config_from_preset(
    preset: SubscriptionPreset, *, client_id: Optional[str], redirect_uri: str
) -> CustomOAuthConfig:
    if not preset.supported:
        raise OAuthUnsupportedError(preset)
    if type(client_id) is not str or not client_id.strip():
        raise OAuthError(
            "client_id_required",
            f"{preset.display_name} 官方授权需要你自己注册应用的 client_id，"
            "Jarvis 不内置或借用他人的 client_id；没有 client_id 时请改用 API Key 连接。",
        )
    return validate_custom_oauth_config(
        CustomOAuthConfig(
            name=preset.display_name,
            authorization_url=preset.authorization_url or "",
            token_url=preset.token_url or "",
            client_id=client_id or "",
            scopes=list(preset.scopes),
            redirect_uri=redirect_uri,
            extra_authorize_params=dict(preset.extra_authorize_params),
        )
    )


def resolve_oauth_config(
    *,
    preset_id: Optional[str] = None,
    custom: Optional[CustomOAuthConfig] = None,
    client_id: Optional[str] = None,
    redirect_uri: str = "",
) -> CustomOAuthConfig:
    """预设或自定义二选一，统一成已校验的 CustomOAuthConfig。"""
    # oauth-check-b: preset+custom ambiguity must never silently
    # send tokens to a custom endpoint under a preset name.
    if custom is not None and preset_id:
        raise OAuthError(
            "invalid_config", "订阅预设与自定义 OAuth 配置只能选一种。")
    if custom is not None:
        validated = validate_custom_oauth_config(custom)
        if client_id and (type(client_id) is not str
                          or client_id != validated.client_id):
            raise OAuthError(
                "invalid_config", "client_id 与自定义 OAuth 配置不一致。")
        if redirect_uri and (type(redirect_uri) is not str
                             or redirect_uri != validated.redirect_uri):
            raise OAuthError(
                "invalid_config", "redirect_uri 与自定义 OAuth 配置不一致。")
        return validated
    if preset_id:
        if type(preset_id) is not str or type(redirect_uri) is not str:
            raise OAuthError("invalid_config", "订阅预设配置形状不合法。")
        return _config_from_preset(
            get_subscription_preset(preset_id),
            client_id=client_id,
            redirect_uri=redirect_uri,
        )
    raise OAuthError("invalid_config", "必须提供订阅预设或自定义 OAuth 配置。")


def custom_config_from_dict(raw: Optional[Dict[str, Any]]) -> Optional[CustomOAuthConfig]:
    """API/落库的 custom dict → CustomOAuthConfig（不丢 secret_ref/extra）。"""
    if raw is None:
        return None
    # hub-check: containers never str()-ify into endpoints/ids.
    # oauth-check-e: evil/shadow duplicate keys refuse here,
    # never silently ignored beside the true field.
    raw = known_fields_or_none(raw, {
        "name", "authorization_url", "token_url", "client_id",
        "redirect_uri", "scopes", "client_secret_ref",
        "extra_authorize_params"})
    if raw is None:
        raise OAuthError("invalid_config", "自定义 OAuth 配置形状不合法。")
    if not raw:
        return None
    fields = {}
    for key, high in (("name", 200), ("authorization_url", 2000),
                      ("token_url", 2000), ("client_id", 512),
                      ("redirect_uri", 2000)):
        value = raw.get(key)
        # oauth-check-c: secret-shaped identity/endpoint fields
        # refuse at dict entry, not only at later validate.
        if type(value) is str and value:
            if key in ("authorization_url", "token_url", "redirect_uri"):
                judged = endpoint_text_or_none(value)
            elif key == "client_id":
                judged = client_id_or_none(value)
            else:
                judged = oauth_label_or_none(value, high)
        else:
            judged = None
        if value is not None and value != "" and judged is None:
            raise OAuthError(
                "invalid_config", f"自定义 OAuth {key} 形状不合法。")
        fields[key] = judged or ""
    raw_scopes = raw.get("scopes")
    if raw_scopes is None:
        scopes = []
    elif type(raw_scopes) is str:
        scopes = scopes_judged([raw_scopes])
    else:
        scopes = scopes_judged(raw_scopes)
    if scopes is None:
        raise OAuthError("invalid_config", "自定义 OAuth scopes 形状不合法。")
    secret_ref_raw = raw.get("client_secret_ref")
    # oauth-check-e: store the judged canonical spelling, a
    # fullwidth ref stored raw was a second SecretStore key.
    secret_ref = secret_ref_or_none(secret_ref_raw) \
        if type(secret_ref_raw) is str else None
    if secret_ref_raw is not None and secret_ref is None:
        raise OAuthError(
            "invalid_config", "client_secret_ref 形状不合法。")
    return CustomOAuthConfig(
        scopes=scopes,
        client_secret_ref=secret_ref,
        extra_authorize_params=_extra_from_dict(raw),
        **fields,
    )


def _extra_from_dict(raw: Dict[str, Any]) -> Dict[str, str]:
    # oauth-check-b: reserved/garbage extra params refuse here,
    # never silently dropped (config altered) or kept (state/PKCE
    # override riding into a later validate-free caller).
    extra = extra_params_judged(raw.get("extra_authorize_params"))
    if extra is None:
        raise OAuthError(
            "invalid_config",
            "extra_authorize_params 不合法或覆盖了保留参数。")
    return extra


def config_from_stored(oauth_config: Optional[Dict[str, Any]]) -> CustomOAuthConfig:
    """provider 落库的 oauth_config → 已校验配置（刷新/取 token 时重建）。

    落库形状与 callback 写入一致：{preset_id, custom, client_id,
    redirect_uri}。缺失/损坏时诚实抛 invalid_config，不猜端点。
    """
    stored = {} if oauth_config is None else oauth_config
    stored = known_fields_or_none(stored, {
        "preset_id", "custom", "client_id", "redirect_uri"})
    if stored is None:
        raise OAuthError("invalid_config", "落库 OAuth 配置形状不合法。")

    def _stored_label(key: str, high: int):
        raw = stored.get(key)
        if type(raw) is not str or not raw:
            return None
        if key == "client_id":
            return client_id_or_none(raw)
        if key == "redirect_uri":
            return endpoint_text_or_none(raw)
        return oauth_label_or_none(raw, high)
    preset_id = _stored_label("preset_id", 100)
    client_id = _stored_label("client_id", 512)
    redirect_uri = _stored_label("redirect_uri", 2000)
    if (stored.get("preset_id") and preset_id is None) or (
            stored.get("client_id") and client_id is None) or (
            stored.get("redirect_uri") and redirect_uri is None):
        raise OAuthError("invalid_config", "落库 OAuth 配置形状不合法。")
    return resolve_oauth_config(
        preset_id=preset_id,
        custom=custom_config_from_dict(stored.get("custom")),
        client_id=client_id,
        redirect_uri=redirect_uri or "",
    )


# ---------------------------------------------------------------------------
# OIDC discovery（自定义 OIDC 校验）
# ---------------------------------------------------------------------------


def _resp_fields(resp: Any):
    """Transport response fields without property hooks."""
    fields = getattr(resp, "__dict__", None)
    if type(fields) is dict and "status_code" in fields:
        return status_or_none(fields.get("status_code")), fields.get("json_data")
    try:
        return status_or_none(getattr(resp, "status_code", None)), \
            getattr(resp, "json_data", None)
    except Exception:
        return None, None


def discover_oidc_config(
    issuer_url: str,
    *,
    transport: Optional[Transport] = None,
    timeout: float = 10.0,
    validate_target: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """拉 {issuer}/.well-known/openid-configuration 并校验后返回端点。

    校验：issuer 必须 https（loopback 字面量可 http）、无内嵌凭据/
    fragment；文档 issuer 与请求 issuer 一致（防张冠李戴）；授权/
    token 端点齐全且同等校验；声明支持 authorization code；若文档
    明示 PKCE 方法则必须含 S256（未声明时 pkce_s256=None 诚实标注
    未知，不假装支持）。返回值不含任何凭证。
    """
    judged_timeout = timeout_or_none(timeout)
    if judged_timeout is None:
        raise OAuthError("invalid_config", "请求超时参数不合法。")
    if type(issuer_url) is not str:
        raise OAuthError("invalid_config", "issuer_url 必须是完整的 https URL。")
    issuer = issuer_url.strip().rstrip("/")
    # oauth-check-h: an issuer carrying a query string built a
    # well-known URL inside the query; OIDC issuers have no
    # query/fragment, refuse before any request.
    if "?" in issuer:
        raise OAuthError(
            "invalid_config", "issuer_url 必须是完整的 https URL。")
    _validate_endpoint(issuer, "issuer_url", allow_http_loopback=True)
    well_known = issuer + "/.well-known/openid-configuration"
    validator = validate_target or _default_validate_target
    try:
        validator(well_known)
    except OAuthError:
        raise
    except Exception:
        raise OAuthError(
            "ssrf_blocked", "issuer 地址未通过出站安全校验，已拒绝请求。"
        ) from None
    send = transport or default_transport
    try:
        resp = send(
            "GET", well_known,
            headers={"Accept": "application/json"},
            params=None, data=None, timeout=judged_timeout,
        )
    except TransportTimeout:
        raise OAuthError("timeout", "请求 OIDC discovery 文档超时。") from None
    except OAuthTransportError:
        raise OAuthError("network_error", "无法连接 OIDC issuer。") from None
    except Exception:
        # oauth-check-b: a generic transport failure may carry
        # URLs/keys in its message; never echo it.
        raise OAuthError("network_error", "无法连接 OIDC issuer。") from None
    # oauth-check: transport/doc shapes judged; containers never
    # str()-ify into endpoints, bare-string declarations never
    # silently skip the code-flow / PKCE checks.
    status, raw_doc = _resp_fields(resp)
    # pkce-check-c: shadow declaration keys / evil keys refuse
    # the whole document instead of hiding plain-only PKCE.
    doc = discovery_doc_or_none(raw_doc)
    if status != 200 or doc is None:
        raise OAuthError(
            "oidc_discovery_failed",
            f"OIDC discovery 返回 HTTP {status if status else '未知'}，"
            "请确认 issuer 地址正确且支持 OpenID Connect Discovery。",
        )
    doc_issuer_raw = doc.get("issuer")
    doc_issuer = doc_issuer_raw.rstrip("/") \
        if type(doc_issuer_raw) is str else ""
    if doc_issuer != issuer:
        raise OAuthError(
            "oidc_issuer_mismatch",
            "discovery 文档声明的 issuer 与填写的 issuer 不一致，已拒绝。",
        )
    authorization_url = doc.get("authorization_endpoint")
    token_url = doc.get("token_endpoint")
    authorization_url = _validate_endpoint(
        authorization_url, "authorization_endpoint",
        allow_http_loopback=True)
    # oauth-check-h: a discovery authorization_endpoint
    # pre-loaded with evil state/code_challenge duplicated the
    # real pair appended later (custom config already refused
    # this; discovery returned it clean).
    if authorize_url_has_reserved_query(authorization_url):
        raise OAuthError(
            "oidc_unsupported",
            "discovery 文档的 authorization_endpoint 预置了"
            " state/PKCE 等保留参数，已拒绝。")
    token_url = _validate_endpoint(
        token_url, "token_endpoint", allow_http_loopback=True)
    if "response_types_supported" in doc:
        response_types = declared_list_or_none(
            doc.get("response_types_supported"))
        if response_types is None or "code" not in response_types:
            raise OAuthError(
                "oidc_unsupported",
                "该 issuer 不支持 authorization code 流程，无法用订阅授权连接。",
            )
    if "code_challenge_methods_supported" in doc:
        # pkce-check-c: exact S256 token only; a shadow spelling
        # must not fabricate S256 support.
        declared_s256 = declared_s256_or_none(
            doc.get("code_challenge_methods_supported"))
        if declared_s256 is not True:
            raise OAuthError(
                "oidc_unsupported",
                "该 issuer 不支持 PKCE S256，Jarvis 不降级为无 PKCE 授权。",
            )
        pkce_s256: Optional[bool] = True
    else:
        pkce_s256 = None
    return {
        "issuer": issuer,
        "authorization_url": authorization_url,
        "token_url": token_url,
        "scopes_supported": discovery_scopes_cleaned(
            doc.get("scopes_supported")),
        "pkce_s256": pkce_s256,
    }


# ---------------------------------------------------------------------------
# PKCE / state
# ---------------------------------------------------------------------------


def generate_state() -> str:
    return secrets.token_urlsafe(32)


# generate_code_verifier / code_challenge_s256 见文件头 re-export
# （单出口 src/common/pkce，Authlib rfc7636 唯一权威）。


# ---------------------------------------------------------------------------
# 授权码流程
# ---------------------------------------------------------------------------


def build_authorization_url(
    *,
    preset_id: Optional[str] = None,
    custom: Optional[CustomOAuthConfig] = None,
    client_id: Optional[str] = None,
    redirect_uri: str = "",
    state: str,
    code_challenge: str,
) -> str:
    """拼官方授权页 URL（response_type=code + PKCE S256 + state 防 CSRF）。"""
    config = resolve_oauth_config(
        preset_id=preset_id, custom=custom, client_id=client_id, redirect_uri=redirect_uri
    )
    # oauth-check: container/control state or challenge never
    # repr-rides into the authorization URL.
    if opaque_or_none(state, MAX_STATE) is None:
        raise OAuthError("invalid_config", "授权请求必须带合法 state。")
    # pkce-check: only a real S256 digest shape may ride the URL;
    # garbage or the plain verifier itself voids PKCE.
    judged_challenge = challenge_or_none(code_challenge)
    if judged_challenge is None:
        raise OAuthError(
            "invalid_config", "授权请求必须带合法 PKCE code_challenge。")
    code_challenge = judged_challenge
    # 附加参数先放、核心参数后放：即便校验被绕过，state/PKCE 等
    # 保留参数也绝不被覆盖。
    params = dict(config.extra_authorize_params or {})
    params.update({
        "response_type": "code",
        "client_id": config.client_id,
        "redirect_uri": config.redirect_uri,
        "scope": " ".join(config.scopes),
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    })
    sep = "&" if "?" in config.authorization_url else "?"
    return config.authorization_url + sep + urlencode(params)


def _default_validate_target(url: str) -> None:
    """复用仓库 SSRF 校验（src/ai/net_guard.py），每次请求前执行。

    窄例外：loopback 字面量端点（owner 显式配置的本机 IdP）允许
    http + 回环；私网 LAN/链路本地/元数据地址仍一律拦截。
    """
    try:
        from ..ai.net_guard import assert_safe_runtime_target
    except ImportError:  # src 在 sys.path 时 model_hub 为顶层包
        from src.ai.net_guard import assert_safe_runtime_target

    assert_safe_runtime_target(
        url, context="OAuth token 端点", has_credential=True,
        allow_loopback=is_loopback_url(url),
    )


_SAFE_ERROR_CODE_RE = re.compile(r"^[a-z0-9_\-]{1,64}$")


def _token_request(
    config: CustomOAuthConfig,
    form: Dict[str, str],
    *,
    secret_store: SecretStoreLike,
    secret_name: str,
    transport: Optional[Transport],
    timeout: float,
    validate_target: Optional[Callable[[str], None]],
    previous_refresh_token: Optional[str] = None,
) -> Dict[str, Any]:
    """POST token 端点；token 束只写入 SecretStore，返回仅元数据。"""
    # oauth-check: garbage secret_name/timeout refuse before
    # any transport call.
    judged_name = secret_name_or_none(secret_name)
    judged_timeout = timeout_or_none(timeout)
    if judged_name is None or judged_timeout is None:
        raise OAuthError("invalid_config", "token 请求参数不合法。")
    if validate_target is not None:
        try:
            validate_target(config.token_url)
        except OAuthError:
            raise
        except Exception:
            raise OAuthError(
                "ssrf_blocked", "token 端点地址未通过出站安全校验，已拒绝请求。"
            ) from None
    if config.client_secret_ref:
        try:
            stored_secret = secret_store.get(config.client_secret_ref)
        except Exception:
            raise OAuthError(
                "invalid_config", "client_secret 引用不可用。") from None
        if stored_secret:
            # oauth-check-b: a container secret never rides the form.
            client_secret = token_or_none(stored_secret) \
                if type(stored_secret) is str else None
            if client_secret is None:
                raise OAuthError(
                    "invalid_config", "client_secret 引用不可用。")
            form = {**form, "client_secret": client_secret}
    send = transport or default_transport
    try:
        resp = send(
            "POST",
            config.token_url,
            headers={"Accept": "application/json"},
            params=None,
            data=form,
            timeout=judged_timeout,
        )
    except TransportTimeout:
        raise OAuthError("timeout", "请求 token 端点超时。") from None
    except OAuthTransportError:
        raise OAuthError("network_error", "无法连接 token 端点。") from None
    except Exception:
        raise OAuthError("network_error", "无法连接 token 端点。") from None

    # oauth-check: payload whitelist judged; a container
    # access_token is a failed exchange, never a credential.
    status, raw_payload = _resp_fields(resp)
    payload = raw_payload if type(raw_payload) is dict else {}
    judged = token_payload_judged(payload) if status == 200 else None
    if judged is None:
        upstream = payload.get("error")
        detail = (
            f"（上游错误码：{upstream}）"
            if type(upstream) is str and _SAFE_ERROR_CODE_RE.match(upstream)
            else ""
        )
        raise OAuthError(
            "token_exchange_failed",
            f"token 端点返回 HTTP {status if status else '未知'}，"
            f"授权未完成{detail}。",
        )
    obtained_at = int(time.time())
    expires_in = _expires_in_seconds(payload.get("expires_in"))
    bundle = {
        "access_token": judged["access_token"],
        "refresh_token": judged["refresh_token"] or (
            token_or_none(previous_refresh_token)
            if type(previous_refresh_token) is str else None),
        "token_type": judged["token_type"] or "Bearer",
        "expires_in": expires_in,
        "obtained_at": obtained_at,
        # 上游没给 expires_in 时过期时刻未知（None）：不编造，
        # 使用时直发、上游 401 如实呈现。
        "expires_at": obtained_at + int(expires_in) if expires_in else None,
        "scope": judged["scope"] or " ".join(config.scopes),
    }
    try:
        secret_store.set(judged_name, json.dumps(bundle))
    except Exception:
        # Token obtained but not stored is not success; the store
        # error may carry paths/secrets, never echo it.
        raise OAuthError(
            "storage_failed", "凭证保存失败，请重新走授权流程。") from None
    return {
        "ok": True,
        "secret_name": judged_name,
        "token_type": bundle["token_type"],
        "expires_in": bundle["expires_in"],
        "expires_at": bundle["expires_at"],
        "scope": bundle["scope"],
        "has_refresh_token": bool(bundle["refresh_token"]),
    }


def _expires_in_seconds(value: Any) -> Optional[int]:
    """Upstream expires_in -> int seconds or None (unknown).

    Non-finite/huge values used to crash int() (inf/nan) or mint an
    effectively-eternal expiry; unknown stays unknown (duration-sweep).
    String values stay unknown, preserving the prior contract.
    """
    if type(value) not in (int, float):
        return None
    seconds = bounded_duration(value, low=1.0, high=10 * 365 * 86400.0)
    return int(seconds) if seconds is not None else None


def exchange_code(
    *,
    preset_id: Optional[str] = None,
    custom: Optional[CustomOAuthConfig] = None,
    client_id: Optional[str] = None,
    redirect_uri: str = "",
    code: str,
    code_verifier: str,
    secret_store: SecretStoreLike,
    secret_name: str,
    transport: Optional[Transport] = None,
    timeout: float = 15.0,
    validate_target: Optional[Callable[[str], None]] = _default_validate_target,
) -> Dict[str, Any]:
    """授权码换 token：结果只进 SecretStore，返回值不含任何 token。"""
    config = resolve_oauth_config(
        preset_id=preset_id, custom=custom, client_id=client_id, redirect_uri=redirect_uri
    )
    if opaque_or_none(code, MAX_CODE) is None:
        raise OAuthError("invalid_config", "缺少合法授权码或 code_verifier。")
    judged_verifier = verifier_or_none(code_verifier)
    if judged_verifier is None:
        raise OAuthError("invalid_config", "code_verifier 形状不合法（RFC 7636）。")
    code_verifier = judged_verifier
    return _token_request(
        config,
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.redirect_uri,
            "client_id": config.client_id,
            "code_verifier": code_verifier,
        },
        secret_store=secret_store,
        secret_name=secret_name,
        transport=transport,
        timeout=timeout,
        validate_target=validate_target,
    )


def _scoped_get(secret_store: SecretStoreLike, secret_name: str,
                space_id: Optional[str]) -> Optional[str]:
    """secret-space-ui 收敛：按 Space 读 token 束，不不限域。

    space_id 给定（含 ""）直接门控；省略时按条目自身归属标签推导
    （legacy eff="" 仍可见）；旧式注入 store 无归属面才退回普通 get。
    """
    eff = space_id
    if eff is None:
        get_ownership = getattr(secret_store, "get_ownership", None)
        if get_ownership is None:
            return secret_store.get(secret_name)
        try:
            ownership = get_ownership(secret_name)
            raw_space = ownership.get("space_id") \
                if type(ownership) is dict else None
        except Exception:  # noqa: BLE001 - 归属不可读即 fail-closed 按无 Space
            raw_space = None
        # oauth-check-b: container ownership never str()-rides
        # into the store query; garbage reads legacy "".
        eff = scope_id_or_none(raw_space) or ""
    elif eff != "":
        judged_space = scope_id_or_none(eff) if type(eff) is str else None
        if judged_space is None:
            return None
        eff = judged_space
    try:
        return secret_store.get(secret_name, space_id=eff)  # type: ignore[call-arg]
    except TypeError:  # 旧式注入 store 无 space_id kwarg
        return secret_store.get(secret_name)


def refresh_token(
    *,
    preset_id: Optional[str] = None,
    custom: Optional[CustomOAuthConfig] = None,
    client_id: Optional[str] = None,
    redirect_uri: str = "",
    secret_store: SecretStoreLike,
    secret_name: str,
    transport: Optional[Transport] = None,
    timeout: float = 15.0,
    validate_target: Optional[Callable[[str], None]] = _default_validate_target,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """用 SecretStore 里的 refresh_token 刷新；新 token 束写回同一条目。"""
    config = resolve_oauth_config(
        preset_id=preset_id, custom=custom, client_id=client_id, redirect_uri=redirect_uri
    )
    judged_name = secret_name_or_none(secret_name)
    if judged_name is None:
        raise OAuthError("invalid_config", "token 请求参数不合法。")
    secret_name = judged_name
    raw = bundle_raw_or_none(_scoped_get(secret_store, secret_name, space_id))
    ok, bundle = strict_json_loads(raw) if raw else (False, {})
    if not ok:
        bundle = {}
    refresh_raw = bundle.get("refresh_token") if type(bundle) is dict else None
    stored_refresh = token_or_none(refresh_raw) \
        if type(refresh_raw) is str else None
    if not stored_refresh:
        raise OAuthError(
            "no_refresh_token", "该连接没有可用的 refresh_token，请重新走授权流程。"
        )
    return _token_request(
        config,
        {
            "grant_type": "refresh_token",
            "refresh_token": stored_refresh,
            "client_id": config.client_id,
        },
        secret_store=secret_store,
        secret_name=secret_name,
        transport=transport,
        timeout=timeout,
        validate_target=validate_target,
        previous_refresh_token=stored_refresh,
    )


# ---------------------------------------------------------------------------
# Token 束读取 / 过期 / 按需刷新（发现与聊天运行时的统一入口）
# ---------------------------------------------------------------------------


def parse_token_bundle(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    """SecretStore 原文 → token 束；不是 OAuth 束返回 None。

    订阅凭证存的是 JSON 束，绝不能把整串 JSON 当 Bearer/api_key
    发给上游（此前发现/聊天正是这样断的）。
    """
    judged_raw = bundle_raw_or_none(raw)
    if judged_raw is None:
        return None
    # oauth-check-c: duplicate keys never swap the stored token.
    ok, bundle = strict_json_loads(judged_raw)
    if not ok or type(bundle) is not dict:
        return None
    if type(bundle.get("access_token")) is not str:
        return None
    if bundle.get("refresh_token") is not None \
            and type(bundle.get("refresh_token")) is not str:
        bundle = {**bundle, "refresh_token": None}
    # hub-check: container/whitespace tokens never become Bearer.
    return bundle_or_none(bundle)


def bundle_expired(
    bundle: Dict[str, Any], *, now: Optional[float] = None, skew_seconds: int = 60
) -> bool:
    """已知 expires_at 且已过（含提前量）才判过期；未知不编造。"""
    if type(bundle) is not dict:
        return True
    expires_at = bundle.get("expires_at")
    if expires_at is None:
        return False
    if type(expires_at) not in (int, float):
        return True  # tampered expiry fail-closed, never eternal
    # oauth-check-h: giant-int expires_at/now/skew crashed
    # isfinite/clock conversion (OverflowError) instead of
    # failing closed; bound ints before any float conversion.
    if type(expires_at) is int and not 0 <= expires_at <= 253402300799:
        return True
    if not math.isfinite(expires_at):
        return True  # NaN/inf 过期值按已过期，绝不永不过期
    judged_now = time.time() if now is None else clock_or_none(now)
    judged_skew = clock_or_none(skew_seconds)
    if judged_now is None or judged_skew is None:
        return True  # 垃圾时钟 fail-closed 按已过期，不崩不永不过期
    if expires_at > judged_now + MAX_EXPIRES_AHEAD:
        return True  # 天文过期值按已过期，绝不永不过期
    skew = min(max(judged_skew, 0.0), 86400.0)
    return judged_now >= expires_at - skew


def ensure_fresh_access_token(
    *,
    preset_id: Optional[str] = None,
    custom: Optional[CustomOAuthConfig] = None,
    client_id: Optional[str] = None,
    redirect_uri: str = "",
    secret_store: SecretStoreLike,
    secret_name: str,
    transport: Optional[Transport] = None,
    timeout: float = 15.0,
    validate_target: Optional[Callable[[str], None]] = _default_validate_target,
    now: Optional[float] = None,
    space_id: Optional[str] = None,
) -> str:
    """取可用的 access_token：未过期直返，过期且有 refresh 先刷新。

    诚实失败：无束 → no_credential；过期无 refresh → token_expired
    （请重新授权）；刷新被上游拒绝 → token_exchange_failed 原样抛。
    返回值是凭证原文，仅供受控调用内部使用，绝不进响应/日志。
    """
    judged_name = secret_name_or_none(secret_name)
    if judged_name is None:
        raise OAuthError(
            "no_credential", "该订阅连接没有可用凭证，请重新走授权流程。")
    secret_name = judged_name
    bundle = parse_token_bundle(_scoped_get(secret_store, secret_name, space_id))
    if bundle is None:
        raise OAuthError(
            "no_credential", "该订阅连接没有可用凭证，请重新走授权流程。")
    if not bundle_expired(bundle, now=now):
        return bundle["access_token"]
    if not bundle.get("refresh_token"):
        raise OAuthError(
            "token_expired",
            "订阅授权已过期且没有 refresh_token，请重新走授权流程。")
    refresh_token(
        preset_id=preset_id, custom=custom, client_id=client_id,
        redirect_uri=redirect_uri, secret_store=secret_store,
        secret_name=secret_name, transport=transport, timeout=timeout,
        validate_target=validate_target, space_id=space_id,
    )
    refreshed = parse_token_bundle(
        _scoped_get(secret_store, secret_name, space_id))
    if refreshed is None:
        raise OAuthError(
            "no_credential", "刷新后凭证不可用，请重新走授权流程。")
    if bundle_expired(refreshed, now=now, skew_seconds=0):
        raise OAuthError(
            "token_expired",
            "订阅授权刷新后仍已过期，请重新走授权流程。")
    return refreshed["access_token"]
