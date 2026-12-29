"""统一错误类体系 for Jarvis AI OS.

errorcode-check 2026-12-27: every constructor input is judged by
src.common.errorcode_value (sole authority); garbage fails closed
to neutral fallbacks, container repr (secrets included) never
rides into exception text, classify_error never crashes on evil
exception attributes/text.
"""
from src.common.errorcode_value import (
    attempts_count, config_key_or_none, error_kind, error_label,
    error_code as _judged_code, error_severity, error_status,
    error_text, exc_attr, exc_phrase_kind,
    retry_after_seconds, safe_exc_text)


class JarvisError(Exception):
    """Jarvis AI OS 基础异常"""
    def __init__(self, message: str, error_code: str = "UNKNOWN", severity: str = "medium"):
        self.message = error_text(message, "服务内部错误")
        self.error_code = _judged_code(error_code, "UNKNOWN")
        self.severity = error_severity(severity)  # low, medium, high, critical
        super().__init__(self.message)


class ProviderError(JarvisError):
    """Provider基础异常"""
    def __init__(self, message: str, provider: str = "unknown", error_code: str = "PROVIDER_ERROR", severity: str = "medium"):
        self.provider = error_label(provider, "unknown")
        super().__init__(
            f"[{self.provider}] {error_text(message, 'provider error')}",
            _judged_code(error_code, "PROVIDER_ERROR"), severity)


class ProviderAPIError(ProviderError):
    """Provider API 请求错误"""
    def __init__(self, provider: str, api_error: str, status_code: int = None):
        self.api_error = error_text(api_error, "provider api error")
        self.status_code = error_status(status_code)
        judged_provider = error_label(provider, "unknown")
        super().__init__(
            f"Provider {judged_provider} API error: {self.api_error}",
            judged_provider,
            "API_ERROR"
        )


class ProviderRateLimitError(ProviderError):
    """速率限制错误"""
    def __init__(self, provider: str, retry_after: int = None):
        self.retry_after = retry_after_seconds(retry_after)
        judged_provider = error_label(provider, "unknown")
        super().__init__(
            f"Provider {judged_provider} rate limit exceeded",
            judged_provider,
            "RATE_LIMIT_ERROR"
        )


class ProviderEmptyResponseError(ProviderError):
    """Provider returned a syntactically valid but EMPTY completion.

    Why this exists
    ---------------
    Several providers normalise a missing completion to ``""`` (e.g.
    ``response.choices[0].message.content or ""``) because the SDK type permits
    ``None``. Returning that ``""`` as a normal result is a silent fake success:
    the caller reports the task as completed and stores an empty string as if it
    were the model's answer. Nothing downstream can tell "the model said
    nothing" from "the model said something".

    It is deliberately distinct from :class:`ProviderAPIError` -- the request
    SUCCEEDED (HTTP 200, valid envelope). The failure is that no usable content
    came back, which is a different operator action (check model filters,
    content policy, max_tokens truncation, or upstream health) than a transport
    failure. Collapsing the two would make the diagnosis misleading.
    """
    def __init__(self, provider: str, detail: str = "empty response", attempts: int = 1):
        self.detail = error_text(detail, "empty response")
        self.attempts = attempts_count(attempts)
        judged_provider = error_label(provider, "unknown")
        # 用户可见的结论必须是中文、可行动；技术细节放在括号里供排障使用。
        self.user_message = "模型没有返回内容，请重试或换一个模型。"
        super().__init__(
            f"{self.user_message}（提供方：{judged_provider}；{self.detail}；尝试 {self.attempts} 次）",
            judged_provider,
            "EMPTY_RESPONSE",
            severity="high",
        )


class ConfigurationError(JarvisError):
    """配置错误"""
    def __init__(self, message: str, config_key: str = None):
        self.config_key = config_key_or_none(config_key)
        super().__init__(
            f"Configuration error: {error_text(message, 'configuration error')}",
            "CONFIG_ERROR")


class MemoryError(JarvisError):
    """Memory系统错误"""
    def __init__(self, message: str, backend: str = "unknown"):
        self.backend = error_label(backend, "unknown")
        super().__init__(
            f"Memory error [{self.backend}]: "
            f"{error_text(message, 'memory error')}", "MEMORY_ERROR")


# 工厂函数，根据环境自动分类错误
def classify_error(exc: Exception, provider: str = "unknown") -> ProviderError:
    """将任意异常分类为 ProviderError。

    **只信机器信号**：优先读 provider 在**脱敏前**算好的
    ``upstream_kind``，其次读 ``status_code``；不再对已经中性化的消息做
    字符串二次分类。

    旧实现会对异常消息匹配 ``"429"``/``"401"`` 等数字：可中性化文案本身就
    含 "HTTP 429"，于是"额度耗尽"被一律退化成 ``rate_limited``，401 也会
    被错误归入 ``API_ERROR`` 后重试 4 次。

    errorcode-check: attribute/text reads are judged (evil
    properties/__str__ never crash, secrets redacted), garbage
    kind/status/retry_after fail closed.
    """
    judged_provider = error_label(provider, "unknown")
    if not isinstance(exc, BaseException):
        return ProviderError("provider error", judged_provider)
    kind = error_kind(exc_attr(exc, "upstream_kind"))
    status = error_status(exc_attr(exc, "status_code"))
    text = safe_exc_text(exc)

    if kind:
        if kind == "rate_limited":
            return ProviderRateLimitError(
                judged_provider,
                retry_after=retry_after_seconds(exc_attr(exc, "retry_after")))
        if kind == "quota_exhausted":
            return ProviderAPIError(judged_provider, text, 402)
        if kind in ("invalid_key", "key_revoked"):
            return ProviderAPIError(
                judged_provider, text, status if status is not None else 401)
        if kind == "model_not_found":
            return ProviderAPIError(judged_provider, text, 404)
        if kind == "incomplete_stream":
            return ProviderError(text, judged_provider, "STREAM_INCOMPLETE", "medium")
        return ProviderAPIError(judged_provider, text, status)

    if status is not None:
        if status == 429:
            return ProviderRateLimitError(judged_provider)
        if status in (401, 403):
            return ProviderAPIError(judged_provider, text, status)
        if status == 404:
            return ProviderAPIError(judged_provider, text, 404)
        return ProviderAPIError(judged_provider, text, status)

    # 没有机器信号的非 HTTP 失败：只按异常类型/短语判断，**不匹配数字**。
    # errorcode-check-b: phrase judgement is whole-word and
    # negation-aware in the authority (connectionless / not a
    # rate limit no longer misclassify); only the category
    # crosses, never the raw text.
    if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
        return ProviderAPIError(judged_provider, "timeout", None)
    phrase = exc_phrase_kind(exc)
    if isinstance(exc, (ConnectionError, OSError)) or phrase == "connection":
        return ProviderAPIError(judged_provider, "connection error", None)
    if phrase == "rate_limited":
        return ProviderRateLimitError(judged_provider)
    if phrase == "invalid_key":
        return ProviderAPIError(judged_provider, text, 401)
    if phrase == "model_not_found":
        return ProviderAPIError(judged_provider, text, 404)
    return ProviderError(text, judged_provider)
