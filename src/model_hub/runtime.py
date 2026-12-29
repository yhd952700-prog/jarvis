"""Model Hub → 聊天运行时桥（W3 真联调补齐）。

此前 Model Hub 的供应商/模型/全局默认/员工绑定只落库展示，聊天
provider 仍只读旧模型配置中心/env——用户在工作台连了模型，聊天
还是 mock「未配置模型」引导（W3 走查实测）。本桥把 resolve 结果
构造成真实 provider 注入聊天链：

- 员工独立绑定 > 全局默认（``ModelHubService.resolve`` 口径）；
- 协议映射：openai_chat→OpenAI 兼容、anthropic_messages→Anthropic、
  gemini_generate→Google、ollama→Ollama；custom 协议无运行时实现，
  明确抛错不假装；
- 凭证只经 ``fetch_credential`` 取入内存构造 provider，绝不进
  日志/异常/返回值；
- 备用模型按 fallback_policy=on_error/on_rate_limit 用
  FailoverProvider 串联（主模型失败换备用，记账按实际应答模型）；
- 未配置（no_model_configured）返回 None，调用方须诚实呈现
  未配置（B-13：工作台聊天不再回落旧 ai_model_configs 链）；
  绑定失效（模型删/停用/供应商停用/缺凭证）原样抛
  BindingInvalidError，不静默换模型；
- model_pk 显式选中（composer pk:<model_pk>）优先于绑定/全局
  默认，失效同样原样抛错。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from src.common.hub_value import (
    base_url_or_none, hub_flag_or_false, hub_label_or_none)

from .service import BindingInvalidError, ModelHubService

logger = logging.getLogger(__name__)

_PROTOCOL_PROVIDER = {
    "openai_chat": "openai",
    "anthropic_messages": "anthropic",
    "gemini_generate": "google",
    "ollama": "ollama",
}


def _provider_from_resolved(
    service: ModelHubService, resolved: Dict[str, Any]
) -> Any:
    from src.ai.providers import ProviderFactory

    # hub-check: resolved shapes judged, never bool()/str() truth --
    # is_mock="false" must not route to mock, containers never repr.
    if not isinstance(resolved, dict):
        raise BindingInvalidError("模型解析结果形状不合法",
                                  code="binding_invalid")
    upstream = hub_label_or_none(resolved.get("upstream_model_id"), 500)
    if upstream is None and resolved.get("upstream_model_id") is not None:
        raise BindingInvalidError("上游模型名形状不合法",
                                  code="binding_invalid")
    if hub_flag_or_false(resolved.get("is_mock")):
        provider = ProviderFactory.create_provider(
            "mock",
            name="jarvis-assistant",
            model=upstream or "mock-model",
        )
        provider.model_config_id = hub_label_or_none(
            resolved.get("model_pk")) or ""
        return provider
    protocol = hub_label_or_none(resolved.get("protocol"), 100) or ""
    provider_type = _PROTOCOL_PROVIDER.get(protocol)
    if provider_type is None:
        raise BindingInvalidError(
            f"协议 {protocol!r} 暂无聊天运行时实现，请改用受支持协议的供应商",
            code="protocol_runtime_unsupported",
        )
    credential = None
    account_id = hub_label_or_none(resolved.get("account_id"))
    if resolved.get("account_id") is not None and account_id is None:
        raise BindingInvalidError("账号标识形状不合法",
                                  code="binding_invalid")
    if account_id:
        # 订阅 OAuth 取 access_token（过期自动刷新），绝不把 token
        # 束 JSON 当 api_key；过期无 refresh 诚实报错，不静默换模型。
        from .oauth import OAuthError

        try:
            # secret-space-ui 收敛：resolve 已按员工 Space 门控，
            # 取凭证再按凭证归属复核，不不限域（legacy eff=""）。
            _own = resolved.get("credential_ownership")
            _own = _own if isinstance(_own, dict) else {}
            credential = service.fetch_bearer_credential(
                hub_label_or_none(resolved.get("provider_id")) or "",
                account_id,
                space_id=hub_label_or_none(_own.get("space_id")) or "")
        except OAuthError as exc:
            raise BindingInvalidError(exc.message, code=exc.code) from None
    if resolved.get("auth_kind") != "none" and not credential:
        raise BindingInvalidError(
            f"供应商缺少凭证: {resolved.get('provider_display_name') or ''}",
            code="missing_credential",
        )
    kwargs: Dict[str, Any] = {
        "name": "jarvis-assistant",
        "model": upstream or "default",
        "api_key": credential,
    }
    # base_url is a URL, not an identity label: the label
    # judge refuses "https://..." and the provider silently
    # fell back to the default endpoint (w3). URL judge only.
    base_url = base_url_or_none(resolved.get("base_url")) or ""
    if base_url:
        kwargs["base_url"] = base_url
    # 机器出站策略：环境代理 + SSL_CERT_FILE 自定义 CA（与模型发现
    # 同口径）。显式传 proxy，守卫传输层仍做目标校验；代理地址不
    # 进日志。无环境代理时保持直连原行为。
    if provider_type == "openai" and base_url:
        import os

        from .oauth import _env_proxy_for

        proxy = _env_proxy_for(base_url)
        if proxy:
            kwargs["proxy"] = proxy
            cafile = (os.environ.get("SSL_CERT_FILE") or "").strip()
            if cafile:
                # cert-check-b: judged CA only, fail closed neutral.
                from src.common.cert_value import judged_ca_context

                verify = judged_ca_context(cafile)
                if verify is None:
                    raise BindingInvalidError("自定义 CA 证书不可用。")
                kwargs["verify"] = verify
    provider = ProviderFactory.create_provider(provider_type, **kwargs)
    # 运行期归属标记：账本按 Key 归集 + 用量归员工（session 口径另算）。
    provider.model_config_id = hub_label_or_none(
        resolved.get("model_pk")) or ""
    provider.owner_principal = ""
    provider.model_hub_source_label = hub_label_or_none(
        resolved.get("source_label"), 500) or ""
    return provider


def provider_for_agent(
    agent_id: str, service: Optional[ModelHubService] = None,
    model_pk: Optional[str] = None,
) -> Optional[Any]:
    """按显式模型/员工绑定/全局默认构造聊天 provider；未配置 None。

    ``service`` 缺省用网关单例（与 Model Hub API 同一库/密钥仓）。
    """
    if service is None:
        from src.gateway.model_hub_api import get_service

        service = get_service()
    if model_pk:
        resolved = service.resolve_explicit_model(model_pk,
                                                  agent_id=agent_id)
        return _provider_from_resolved(service, resolved)
    try:
        resolved = service.resolve(agent_id)
    except BindingInvalidError as exc:
        if exc.code == "no_model_configured":
            return None
        raise
    primary = _provider_from_resolved(service, resolved)
    fallback = resolved.get("fallback")
    policy = hub_label_or_none(resolved.get("fallback_policy"), 50) \
        or "never"
    if isinstance(fallback, dict) and fallback \
            and policy in ("on_error", "on_rate_limit"):
        try:
            backup = _provider_from_resolved(service, fallback)
        except BindingInvalidError:
            logger.warning(
                "model hub fallback unavailable for agent %s; primary only",
                agent_id,
            )
            return primary
        from src.ai.providers import FailoverProvider

        return FailoverProvider(
            [primary, backup],
            labels=[
                hub_label_or_none(
                    resolved.get("upstream_model_id"), 500) or "主模型",
                hub_label_or_none(
                    fallback.get("upstream_model_id"), 500) or "备用模型",
            ],
            name="jarvis-assistant",
        )
    return primary
