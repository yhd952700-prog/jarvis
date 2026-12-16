"""Model Hub OAuth：订阅快捷预设 + 自定义 OAuth/OIDC 授权码流程（PKCE S256）。

诚实态原则：
- ChatGPT / Claude / Gemini 为官方授权类预设（官方 authorization/token 端点）；
  官方端点仍要求调用方提供自己注册的 ``client_id``，未提供时明确报错，
  绝不内置冒充的 client_id 假装可连。
- Grok / Copilot / Qwen / Kimi / GLM 无面向第三方应用的官方订阅授权，
  标 ``pending_official``：明确返回不支持 + API Key 回退提示，绝不绕过
  （不抓 cookie、不模拟登录、不借用他人 client_id）。
- Token 只经 SecretStore 接口（get/set/delete）存取，函数返回值与异常
  绝不回显 access_token / refresh_token / code / code_verifier。

HTTP 经可注入 transport 发出（便于测试）；默认 transport 优先 httpx
（仓库声明依赖），不可用时回退 urllib 且禁用重定向跟随。
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol
from urllib.parse import urlencode, urlparse

__all__ = [
    "HttpResponse",
    "Transport",
    "TransportError",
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
]

# ---------------------------------------------------------------------------
# 可注入 HTTP transport
# ---------------------------------------------------------------------------


@dataclass
class HttpResponse:
    status_code: int
    json_data: Any = None
    text: str = ""


class TransportError(RuntimeError):
    """网络层失败。消息已脱敏：不含 URL 查询串（可能带 Key）、不含凭据。"""


class TransportTimeout(TransportError):
    """请求超时。"""


# transport(method, url, *, headers, params, data, timeout) -> HttpResponse
# data 为表单 dict（application/x-www-form-urlencoded）或 None。
Transport = Callable[..., HttpResponse]


def _env_proxy_for(url: str) -> Optional[str]:
    """该 URL 按环境配置应走的代理（无则 None；回环目标永不走代理）。"""
    try:
        import urllib.request

        parsed = urlparse(url or "")
        host = (parsed.hostname or "").lower()
        scheme = (parsed.scheme or "").lower()
        if not host or host in ("localhost", "127.0.0.1", "::1"):
            return None
        proxies = urllib.request.getproxies()
        proxy = proxies.get(scheme) or proxies.get(
            "https" if scheme == "http" else "http"
        )
        if not proxy or urllib.request.proxy_bypass_environment(host):
            return None
        return proxy
    except Exception:  # noqa: BLE001 - 代理判断异常按直连处理
        return None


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
        if ca_file and os.path.isfile(ca_file):
            import ssl

            verify = ssl.create_default_context(cafile=ca_file)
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
            raise TransportError("无法连接上游服务。") from None
        try:
            payload = resp.json()
        except ValueError:
            payload = None
        return HttpResponse(resp.status_code, payload, resp.text[:2000])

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
        raise TransportError("无法连接上游服务。") from None
    text = raw.decode("utf-8", "replace")
    try:
        payload = json.loads(text) if text else None
    except ValueError:
        payload = None
    return HttpResponse(status, payload, text[:2000])


class SecretStoreLike(Protocol):
    """与 src.security.secret_store.SecretStore 对齐的最小接口。"""

    def get(self, name: str) -> Optional[str]: ...

    def set(self, name: str, value: str) -> None: ...

    def delete(self, name: str) -> bool: ...


# ---------------------------------------------------------------------------
# 错误
# ---------------------------------------------------------------------------


class OAuthError(RuntimeError):
    """OAuth 流程错误：``code`` 机器可读，``message`` 可直接展示且已脱敏。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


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
            "fallback": None if self.supported else "api_key",
            "message": (
                "官方 OAuth 授权（需提供自己注册的 client_id）"
                if self.supported
                else "暂无官方订阅授权，请改用 API Key 连接"
            ),
            "note": self.note,
        }


SUBSCRIPTION_PRESETS: Dict[str, SubscriptionPreset] = {
    preset.id: preset
    for preset in (
        SubscriptionPreset(
            id="chatgpt",
            display_name="ChatGPT (OpenAI)",
            status="official_oauth",
            authorization_url="https://auth.openai.com/oauth/authorize",
            token_url="https://auth.openai.com/oauth/token",
            scopes=("openid", "profile", "email", "offline_access"),
            note="OpenAI 官方 OAuth 端点；client_id 须为调用方在 OpenAI 注册的应用。",
        ),
        SubscriptionPreset(
            id="claude",
            display_name="Claude (Anthropic)",
            status="official_oauth",
            authorization_url="https://claude.ai/oauth/authorize",
            token_url="https://console.anthropic.com/v1/oauth/token",
            scopes=("org:create_api_key", "user:profile", "user:inference"),
            note="Anthropic 官方 OAuth 端点；client_id 须为调用方注册的应用。",
        ),
        SubscriptionPreset(
            id="gemini",
            display_name="Gemini (Google)",
            status="official_oauth",
            authorization_url="https://accounts.google.com/o/oauth2/v2/auth",
            token_url="https://oauth2.googleapis.com/token",
            scopes=(
                "https://www.googleapis.com/auth/generative-language.retriever",
                "openid",
                "email",
            ),
            extra_authorize_params={"access_type": "offline", "prompt": "consent"},
            note="Google 官方 OAuth 2.0 端点；client_id 须为调用方在 Google Cloud 注册的应用。",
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
    preset = SUBSCRIPTION_PRESETS.get((preset_id or "").strip().lower())
    if preset is None:
        raise OAuthError("unknown_preset", f"未知的订阅预设：{preset_id!r}。")
    return preset


# ---------------------------------------------------------------------------
# 自定义 OAuth / OIDC 配置校验
# ---------------------------------------------------------------------------

_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
_SCOPE_RE = re.compile(r"^[\w\-.:/]+$")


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


def _validate_endpoint(url: str, label: str, *, allow_http_loopback: bool) -> None:
    parsed = urlparse(url or "")
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        raise OAuthError("invalid_config", f"{label} 必须是完整的 https URL。")
    if parsed.username or parsed.password:
        raise OAuthError("invalid_config", f"{label} 不能包含用户名或密码。")
    if parsed.fragment:
        raise OAuthError("invalid_config", f"{label} 不能包含 fragment。")
    if parsed.scheme == "http" and not (
        allow_http_loopback and parsed.hostname.lower() in _LOOPBACK_HOSTS
    ):
        raise OAuthError(
            "invalid_config",
            f"{label} 必须使用 https（仅本机回调允许 http://127.0.0.1）。",
        )


def validate_custom_oauth_config(config: CustomOAuthConfig) -> CustomOAuthConfig:
    """校验自定义 OAuth/OIDC 配置；不合法抛 OAuthError(invalid_config)。"""
    if not (config.name or "").strip():
        raise OAuthError("invalid_config", "自定义 OAuth 必须填写名称。")
    if not (config.client_id or "").strip():
        raise OAuthError("invalid_config", "自定义 OAuth 必须填写 client_id。")
    _validate_endpoint(config.authorization_url, "authorization_url", allow_http_loopback=False)
    _validate_endpoint(config.token_url, "token_url", allow_http_loopback=False)
    _validate_endpoint(config.redirect_uri, "redirect_uri", allow_http_loopback=True)
    if not config.scopes:
        raise OAuthError("invalid_config", "自定义 OAuth 至少需要一个 scope。")
    for scope in config.scopes:
        if not isinstance(scope, str) or not _SCOPE_RE.match(scope):
            raise OAuthError("invalid_config", f"scope 不合法：{scope!r}。")
    return config


def _config_from_preset(
    preset: SubscriptionPreset, *, client_id: Optional[str], redirect_uri: str
) -> CustomOAuthConfig:
    if not preset.supported:
        raise OAuthUnsupportedError(preset)
    if not (client_id or "").strip():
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
    if custom is not None:
        return validate_custom_oauth_config(custom)
    if preset_id:
        return _config_from_preset(
            get_subscription_preset(preset_id),
            client_id=client_id,
            redirect_uri=redirect_uri,
        )
    raise OAuthError("invalid_config", "必须提供订阅预设或自定义 OAuth 配置。")


# ---------------------------------------------------------------------------
# PKCE / state
# ---------------------------------------------------------------------------


def generate_state() -> str:
    return secrets.token_urlsafe(32)


def generate_code_verifier() -> str:
    # RFC 7636：43–128 字符的 unreserved 字符集。
    return secrets.token_urlsafe(64)[:96]


def code_challenge_s256(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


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
    if not state:
        raise OAuthError("invalid_config", "授权请求必须带 state。")
    if not code_challenge:
        raise OAuthError("invalid_config", "授权请求必须带 PKCE code_challenge。")
    params = {
        "response_type": "code",
        "client_id": config.client_id,
        "redirect_uri": config.redirect_uri,
        "scope": " ".join(config.scopes),
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    params.update(config.extra_authorize_params)
    sep = "&" if "?" in config.authorization_url else "?"
    return config.authorization_url + sep + urlencode(params)


def _default_validate_target(url: str) -> None:
    """复用仓库 SSRF 校验（src/ai/net_guard.py），每次请求前执行。"""
    try:
        from ..ai.net_guard import assert_safe_runtime_target
    except ImportError:  # src 在 sys.path 时 model_hub 为顶层包
        from src.ai.net_guard import assert_safe_runtime_target

    assert_safe_runtime_target(url, context="OAuth token 端点", has_credential=True)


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
        client_secret = secret_store.get(config.client_secret_ref)
        if client_secret:
            form = {**form, "client_secret": client_secret}
    send = transport or default_transport
    try:
        resp = send(
            "POST",
            config.token_url,
            headers={"Accept": "application/json"},
            params=None,
            data=form,
            timeout=timeout,
        )
    except TransportTimeout:
        raise OAuthError("timeout", "请求 token 端点超时。") from None
    except TransportError:
        raise OAuthError("network_error", "无法连接 token 端点。") from None

    payload = resp.json_data if isinstance(resp.json_data, dict) else {}
    if resp.status_code != 200 or not payload.get("access_token"):
        upstream = payload.get("error")
        detail = (
            f"（上游错误码：{upstream}）"
            if isinstance(upstream, str) and _SAFE_ERROR_CODE_RE.match(upstream)
            else ""
        )
        raise OAuthError(
            "token_exchange_failed",
            f"token 端点返回 HTTP {resp.status_code}，授权未完成{detail}。",
        )
    bundle = {
        "access_token": payload["access_token"],
        "refresh_token": payload.get("refresh_token") or previous_refresh_token,
        "token_type": payload.get("token_type") or "Bearer",
        "expires_in": payload.get("expires_in"),
        "scope": payload.get("scope") or " ".join(config.scopes),
    }
    secret_store.set(secret_name, json.dumps(bundle))
    return {
        "ok": True,
        "secret_name": secret_name,
        "token_type": bundle["token_type"],
        "expires_in": bundle["expires_in"],
        "scope": bundle["scope"],
        "has_refresh_token": bool(bundle["refresh_token"]),
    }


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
    if not code or not code_verifier:
        raise OAuthError("invalid_config", "缺少授权码或 code_verifier。")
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
) -> Dict[str, Any]:
    """用 SecretStore 里的 refresh_token 刷新；新 token 束写回同一条目。"""
    config = resolve_oauth_config(
        preset_id=preset_id, custom=custom, client_id=client_id, redirect_uri=redirect_uri
    )
    raw = secret_store.get(secret_name)
    try:
        bundle = json.loads(raw) if raw else {}
    except ValueError:
        bundle = {}
    stored_refresh = bundle.get("refresh_token") if isinstance(bundle, dict) else None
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
