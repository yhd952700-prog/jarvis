"""Provider configuration for Jarvis AI OS.

This module provides configuration and instantiation of AI providers.
Supports both MockProvider for development and real providers
(OpenAI, Anthropic, Google, Ollama, Moonshot, DeepSeek) for production use.
Also integrates with external frameworks: AutoGen, AG2.（LangGraph 集成面已于 B-15 删除）

Usage:
   from ai.providers import get_provider
   provider = get_provider()  # Auto-detects from env config
"""

from src.common import backoff_value as _bv
from src.common import failover_value as _fv
from src.common import interrupt_value as _iv
from src.common import multimodal_value as _mmv
from src.common import provider_value as _pv
from src.common import validator_value as _vv
from src.common.clock_value import monotonic_reading
from src.common.duration_value import clamped_duration
from src.common.interval_value import interval_seconds_or_default
from src.common.env_parse import env_int
from src.common.timeout_value import timeout_seconds_or_default
from functools import partial
import hashlib
import os
import random
import re
import json
import logging
import math
import threading
import time
from typing import List, Optional, Dict, Any, Sequence

from .net_guard import (
    RuntimeTargetRejected,
    assert_safe_runtime_target,
    is_local_service_target,
    request_uses_proxy,
    resolve_connection_target,
)
from .observability import observe
from src.common.policy_value import HTTP_SCHEMES

logger = logging.getLogger("jarvis.ai.providers")


#: 机器信号：判定"额度耗尽"要看上游错误码/关键词，而给用户看的文案必须是中性
#: 中文。两者必须分开算——先按原文分类，再丢弃原文，只把标签带出去。
_UPSTREAM_QUOTA_TOKENS = (
    "insufficient_quota",
    "insufficient balance",
    "insufficient_balance",
    "quota exceeded",
    "exceeded your current quota",
    "billing_hard_limit",
    "out of credits",
    "credit balance",
    "余额不足",
    "配额",
)

_UPSTREAM_REVOKED_TOKENS = (
    "revoked",
    "deactivated",
    "suspended",
    "api key disabled",
    "key disabled",
    "key expired",
    "已吊销",
    "已停用",
    "已被禁用",
)

#: 200 + ``{"error": ...}`` 的厂商（Ollama / Moonshot / DeepSeek 等）不会给
#: HTTP 状态码，只能从错误体里认出"限流 / Key 无效 / 模型不存在"。
_UPSTREAM_RATE_TOKENS = (
    "rate limit",
    "rate_limit",
    "rate_limit_exceeded",
    "too many requests",
    "requests per minute",
    "tokens per minute",
    "并发",
    "限流",
)

_UPSTREAM_INVALID_KEY_TOKENS = (
    "invalid api key",
    "incorrect api key",
    "invalid_api_key",
    "authentication_error",
    "unauthorized",
    "权限不足",
)

_UPSTREAM_MODEL_MISSING_TOKENS = (
    "model not found",
    "model_not_found",
    "model not exist",
    "model_not_exist",
    "does not exist",
    "unknown model",
    "no such model",
    "not_found_error",
    # Ollama 的 404 原话是 "model 'llama3.1:8b' not found"（新版还会追加
    # "try pulling it first"）：模型名夹在引号里，老 token "model not found"
    # 匹配不上，404 会掉进 endpoint_not_found，把用户引去改本来正确的
    # /api/chat 地址（2026-11-10 无 Key 探测实测踩中）。引号 + "not found"
    # 的组合足够特异，泛化的端点 404 文案不会长这样。
    "' not found",
    '" not found',
    "not found, try pulling",
    # DeepSeek 的 400 原话：列出支持的模型名 + "but you passed ..."。
    # 这是**模型名写错**，不是泛化的"请求不合法"。
    "supported api model names",
    "but you passed",
)

#: 上下文超限：上游明确说"这一轮的历史/输入太长"。
#:
#: 它不是网络问题，也不是密钥问题，重试不会让历史变短；混进 ``upstream_error``
#: 会把用户引向"检查密钥与网络"，方向完全相反。OpenAI 兼容服务、Anthropic、
#: Google、Ollama 的原话都要认出来（关键词按小写匹配）。
_UPSTREAM_CONTEXT_TOKENS = (
    "context_length_exceeded",
    "context length exceeded",
    "maximum context length",
    "max context length",
    "context window exceeded",
    "exceeds the maximum number of tokens",
    "prompt is too long",
    "input is too long",
    "request too large",
    "reduce the length of the messages",
    "string_above_max_length",
    "上下文长度",
    "上下文超限",
)


# Hermes A 分类扩面（2026-12-26）：token 组只采 typed facts，
# 判定唯一权威仍是 TS upstream-error 核心；pattern 形态适配自
# Hermes Agent agent/error_classifier.py（MIT, f475d8c5）。
_UPSTREAM_BILLING_HARD_TOKENS = (
    "insufficient_quota", "insufficient balance", "insufficient_balance",
    "billing_hard_limit", "hard billing limit", "out of credits",
    "credit balance", "balance_depleted", "insufficient credits",
    "余额不足",
)
_UPSTREAM_USAGE_TRANSIENT_TOKENS = (
    "try again", "retry after", "resets at", "reset in", "resets in",
    "reset after", "available in", "per minute", "per second",
    "requests remaining", "periodic",
)
_UPSTREAM_OVERLOADED_TOKENS = (
    "overloaded", "server overload", "server_overload", "at capacity",
    "over capacity", "upstream model provider is temporarily unavailable",
)
_UPSTREAM_RATE_UPSTREAM_TOKENS = (
    "upstream_rate_limit", "upstream rate limit", "upstream rate-limit",
    "provider rate limit", "upstream model rate",
)
_UPSTREAM_BLOCKED_TOKENS = (
    "cloudflare", "web application firewall", "waf blocked",
    "blocked by firewall", "access denied by", "bot detection",
    "captcha", "challenge required",
)
_UPSTREAM_REGION_TOKENS = (
    "region_blocked", "not available in your region",
    "not available in your country", "unsupported region",
    "unsupported country", "territory", "地区不支持", "区域不支持",
)
_UPSTREAM_ENTITLEMENT_TOKENS = (
    "model_entitlement", "not entitled to", "no access to model",
    "model access denied", "not authorized to use model",
    "does not have access to model", "无权使用该模型",
)
_UPSTREAM_CONTENT_POLICY_TOKENS = (
    "content_policy", "content policy", "content_filter",
    "safety filter", "flagged by content", "内容审核", "内容政策",
)
_UPSTREAM_GUARDRAIL_TOKENS = (
    "guardrail", "prompt injection detected", "injection guardrail",
)
_UPSTREAM_DATA_POLICY_TOKENS = (
    "data_policy_denied", "data policy", "no-training",
    "zero data retention", "privacy policy excluded",
)
_UPSTREAM_PROVIDER_POLICY_TOKENS = (
    "provider_policy_blocked", "provider policy", "endpoint excluded",
    "no endpoints available matching",
)
_UPSTREAM_PAYLOAD_TOKENS = (
    "request_too_large", "request entity too large", "payload too large",
    "request exceeds the maximum size", "request body too large",
    "error code: 413",
)
_UPSTREAM_IMAGE_TOO_LARGE_TOKENS = (
    "image_too_large", "image too large", "image exceeds",
    "image size exceeds", "图片过大",
)
_UPSTREAM_IMAGE_CORRUPT_TOKENS = (
    "image_corrupt", "could not decode image", "cannot decode image",
    "invalid image", "corrupt image", "图片损坏", "无法解码图片",
)
_UPSTREAM_SSL_TOKENS = (
    "ssl_cert_verification", "certificate verify failed",
    "ssl certificate", "self-signed certificate", "证书验证失败",
)
_UPSTREAM_ROLE_TOKENS = (
    "role_alternation", "alternating roles", "adjacent same-role",
    "roles must alternate",
)
_UPSTREAM_REASONING_CONFIG_TOKENS = (
    "reasoning_configuration", "effort not supported",
    "reasoning effort", "workspace refused",
)
_UPSTREAM_REASONING_MANDATORY_TOKENS = (
    "reasoning_mandatory", "reasoning is required",
    "thinking must be enabled", "reasoning cannot be disabled",
)
_UPSTREAM_TIMEOUT_TOKENS = (
    "timed out", "timeout", "read timeout", "connect timeout", "超时",
)

# 用户可见的中性失败文案：原始异常（URL、堆栈、英文错误）只进日志与诊断，
# 绝不直接展示给用户，也不写进会话历史。
GENERATION_FAILURE_MESSAGE = (
    "这次没有拿到回复，请稍后再试。若持续失败，请到「系统设置 → 模型与 Key」检查密钥与网络连接。"
)

#: 空回复的专属文案。与通用失败分开：用户需要知道"模型这次什么都没说"，
#: 而不是"网络可能有问题"。
EMPTY_RESPONSE_MESSAGE = "模型没有返回内容，请重试或换一个模型。"

#: 流没有正常结束时保留已收到内容，并明确标注不完整。
INCOMPLETE_STREAM_MESSAGE = "回复可能不完整（连接提前结束），请重试。"

#: 超时与"密钥无效"必须是两句不同的话：把超时写成"请检查 API Key"会让用户
#: 在完全正确的配置上来回找错。本地模型首次加载（冷启动）超过 30 秒很正常。
#:
#: 超时本身还分三种：首字迟迟不来（再等等就好）、已经出字后卡住（重试）、
#: 连不上（去检查服务是否启动）。三句话都要带模型名与可执行动作，用户才
#: 知道下一步做什么。
TIMEOUT_MESSAGE = "模型首次加载较慢，还没有返回内容，请稍候或重试。"
#: 已经自动重试过、仍然等不到内容：必须说清"等待超时 + 试了几次"。
#: 只保留"首次加载较慢"会让用户以为再等等就好，实际上两次等待都已经结束。
RETRY_TIMEOUT_MESSAGE = (
    "等待模型响应超时（{timeout:g} 秒内没有返回内容，已自动重试 {retries} 次仍未成功）。"
    "首次加载较慢也会这样，请稍候或重试；若此前一直正常，请检查网络。"
)
STALLED_RESPONSE_MESSAGE = (
    "模型在生成途中卡住了（超过 {timeout:g} 秒没有新内容），请重试。"
)
CONNECTION_FAILURE_MESSAGE = "连不上模型服务，请确认本地服务已启动或网络可用。"
#: 本地/回环目标的连接失败：系统代理会把"服务没启动"包装成 5xx，
#: 这两句必须分开，否则用户会去"稍后重试/联系提供方"而不是启动服务。
LOCAL_CONNECTION_FAILURE_MESSAGE = (
    "连不上本地服务，请确认本地模型服务已启动、端口正确。"
)
INVALID_KEY_MESSAGE = (
    "API Key 无效或已失效，请到「系统设置 → 模型与 Key」更新密钥。"
)

# 「额度/余额不足」「模型不存在」「被限流」各自是一句能行动的话：
# 混进通用失败文案会让用户去改一个完全正确的 Key 或地址。
QUOTA_EXHAUSTED_MESSAGE = "模型账户的额度或余额不足，请到提供方控制台充值后重试。"
MODEL_NOT_FOUND_MESSAGE = "模型不存在或已下线，请核对模型名（可点「测试连接」查看服务端返回）。"
RATE_LIMITED_MESSAGE = "请求被上游限流（短时间内调用过多），请稍后重试。"
#: 上下文超限：动作是"缩短这一轮"，不是"改 Key / 查网络 / 再试一次"。
CONTEXT_LENGTH_EXCEEDED_MESSAGE = (
    "对话太长，请新开会话或分段发送（当前这一轮包含的历史太多了）。"
)

#: 上游自身故障（5xx）：动作是"稍后重试 / 联系服务提供方"，不是检查 Key。
SERVER_ERROR_MESSAGE = "模型服务端出错了（HTTP 5xx），请稍后重试；持续出现请联系服务提供方。"
#: 首次调用就 5xx（此前从未成功）：地址填错经常表现为"对方的 5xx"，
#: 不能一上来就断言"联系提供方"。
SERVER_ERROR_UNVERIFIED_MESSAGE = (
    "模型服务端出错了（HTTP 5xx），请先核对接口地址是否正确"
    "（地址填错时经常表现为对方的 5xx）；若地址无误，请稍后重试。"
)
#: 400 是请求本身不合法（模型名、参数、接口形态），与 Key 无关。
BAD_REQUEST_MESSAGE = "模型服务认为请求不合法（HTTP 400），请检查模型名与参数设置。"
#: 407 只可能是代理认证，不能让用户在 Key 上兜圈子。
PROXY_AUTH_MESSAGE = "代理要求认证（HTTP 407），请检查代理地址/账号，或暂时关闭代理后重试。"
#: 3xx 与 200+HTML 同一类：请求被网关/登录页拦截，根本没到模型接口。
REDIRECT_BLOCKED_MESSAGE = (
    "模型服务返回了重定向或网页（不是模型接口），疑似被网关或登录页拦截；"
    "请核对接口地址是否为真实 API 端点。"
)
#: 404 但上游没说"模型不存在"：多半是 base_url 写错（多写 /chat/completions、漏 /v1）。
#: 不能一句话让所有人"补 /v1"：OpenAI 兼容要带，Anthropic 官方地址偏偏不能带
#: （SDK 自己会拼 /v1/messages），照着旧文案改只会从 404 变成另一个 404。
ENDPOINT_NOT_FOUND_MESSAGE = (
    "模型接口地址不存在（HTTP 404），请核对接口地址是否完整、路径是否正确："
    "OpenAI 兼容端点通常以 /v1 结尾；Anthropic 官方地址是 https://api.anthropic.com（不带 /v1）。"
)
#: 输出被长度上限截断：内容真实但没说完，不能算 completed。
TRUNCATED_RESPONSE_MESSAGE = "回复达到长度上限被截断，请发送「继续」或换用支持更长输出的模型。"
#: 证书问题与"服务没启动"是两回事，方向不能给反。
#:
#: 信任来源按链路分叉：各 provider 现全走 httpx（global29 B16 收
#: Ollama/Moonshot/DeepSeek），默认上下文在 Windows 下加载系统
#: 「受信任的根证书颁发机构」（实测 cert_store_stats 有 35 张 CA，
#: 且尊重 ``SSL_CERT_FILE``）；SDK 链路的上下文构造仍可能不同。
#: 界面不能断言"一定读"或"一定不读"系统商店——文案只说"来源
#: 不同 + 可执行动作"，具体对照进日志/文档。
_CERT_TRUST_LIST_NOTE = (
    "本产品不同链路的证书信任来源不同"
    "（有的读取系统证书商店，有的只用内置证书列表），"
    "在系统里「信任该证书」不一定生效。"
)
CERTIFICATE_UNTRUSTED_MESSAGE = (
    "无法验证模型服务的证书（自签证书、私有 CA 或公司代理）。"
    + _CERT_TRUST_LIST_NOTE
    + "请改用可直连的网络或地址；若必须走公司代理，"
    "请联系网络管理员提供受信任的 HTTPS 入口。"
)
CERTIFICATE_HOSTNAME_MESSAGE = (
    "模型服务的证书与访问地址不匹配（证书上的域名/主机名和填写的地址不一致）。"
    "常见原因是接口地址填错，或公司代理把请求转给了别的站点；"
    "请核对接口地址，必要时联系网络管理员。"
)
CERTIFICATE_EXPIRED_MESSAGE = (
    "模型服务的证书已过期（也可能是本机时间不正确）。"
    "请先核对系统时间；若时间正确，请联系服务提供方或网络管理员更新证书。"
)
CERTIFICATE_NOT_YET_VALID_MESSAGE = (
    "模型服务的证书尚未生效（也可能是本机时间不正确）。"
    "请先核对系统时间；若时间正确，请联系服务提供方或网络管理员。"
)
#: 兜底：认不出具体原因时仍不能退回"检查网络"。
CERTIFICATE_FAILURE_MESSAGE = (
    "模型服务证书校验失败（自签证书或证书链不受信任）。"
    + _CERT_TRUST_LIST_NOTE
    + "请改用可直连的网络或地址，或联系网络管理员。"
)

_CERT_KIND_MESSAGES = {
    "certificate_untrusted": CERTIFICATE_UNTRUSTED_MESSAGE,
    "certificate_hostname": CERTIFICATE_HOSTNAME_MESSAGE,
    "certificate_expired": CERTIFICATE_EXPIRED_MESSAGE,
    "certificate_not_yet_valid": CERTIFICATE_NOT_YET_VALID_MESSAGE,
    "certificate": CERTIFICATE_FAILURE_MESSAGE,
}

#: 上游明确表示"因长度/过滤而停止"的 finish_reason：这些不是正常收尾。
TRUNCATED_FINISH_REASONS = ("length", "max_tokens", "max_output_tokens", "max_completion_tokens")

#: 200 但返回 HTML 时写进「技术详情」的说明（主文案不能拼接英文原文）。
HTML_RESPONSE_DETAIL = "返回非 JSON（可能是 HTML 页面），疑似被网关或登录页拦截"
#: 200 但响应体完全不可解析（乱码/HTML/空壳）：同样是"没到模型接口"。
INVALID_RESPONSE_MESSAGE = (
    "模型服务返回的不是可解析的接口数据（可能是网关或登录页），请核对接口地址后重试。"
)

#: 判断"连不上"用的异常类名片段（SDK 常把连接失败包成自己的类型）。
_CONNECT_ERROR_NAMES = ("connection", "connect", "network", "unreachable")

#: 生成读超时的类默认值（旧版本是 30 秒，冷启动会被误判超时）。
DEFAULT_GENERATION_TIMEOUT = 120.0
#: 首字等待的默认值：只在用户**没有配置**超时时使用。
DEFAULT_FIRST_TOKEN_TIMEOUT = 180.0

#: 低于这个超时值就不再自动重试（秒）。
#:
#: 为什么是 5 秒：一次超时重试 = 两次等待 + 一次退避（0.8~1.2 秒），实测
#: ``timeout=2`` 总共要 4992ms（约 2.5 倍）。用户把超时写到 5 秒以下，表达的
#: 就是"宁可失败也别让我等"；再重试只是把同一句错话推迟 2.5 倍才送到。
#: 5 秒以上的配置还留有一次冷启动重试的余地，这才是重试想救的场景。
DEFAULT_RETRY_MIN_TIMEOUT = 5.0
#: 覆盖上面阈值的环境变量（秒）。设为 0 表示"任何超时都照常重试"。
RETRY_MIN_TIMEOUT_ENV = "JARVIS_RETRY_MIN_TIMEOUT_SECONDS"


def _retry_min_timeout_from_env() -> float:
    """读取重试阈值；非法值退回默认值，坏配置不能让所有请求都不可用。"""
    raw = os.environ.get(RETRY_MIN_TIMEOUT_ENV)
    if raw is None or not str(raw).strip():
        return DEFAULT_RETRY_MIN_TIMEOUT
    try:
        value = float(raw)
    except (TypeError, ValueError):
        logger.warning(
            "invalid %s=%r, falling back to %ss",
            RETRY_MIN_TIMEOUT_ENV,
            raw,
            DEFAULT_RETRY_MIN_TIMEOUT,
        )
        return DEFAULT_RETRY_MIN_TIMEOUT
    return value if value >= 0 else DEFAULT_RETRY_MIN_TIMEOUT


#: 自动重试时给用户看的可见反馈（由流式链路作为 notice 事件下发）。
RETRY_NOTICE_MESSAGE = "生成较慢，正在重试（模型：{model}）…"
#: 跨厂商静默切换是最危险的"看不见"：用户以为还是主模型，账本也该记在主模型上。
#: 切换必须显式告知，并按实际应答的模型计费。
FAILOVER_NOTICE_MESSAGE = (
    "主模型未成功，已自动切换到备用模型（{model}）；本轮按备用模型计费。"
)


def _with_model(message: str, model: Any) -> str:
    """在失败文案里带出实际模型名：用户才知道该换哪个模型。

    只追加一次：消息里已经有 ``（模型：…）`` 时原样返回，避免同一张卡片上
    出现两个模型名（长模型名重复两次会把一句话挤成三行）。
    """
    name = str(model or "").strip()
    if not name or "模型：" in message:
        return message
    return f"{message}（模型：{name}）"


class ProviderStreamIncompleteError(RuntimeError):
    """流式响应没有正常结束（缺 ``[DONE]``/``done``、半截帧、连接中断）。

    已产出的 token 是真实内容，调用方应保留它们，但**不能**把这一轮当成
    ``completed``：否则用户看到的是一段没有结尾的回答，却没有任何提示。
    """

    def __init__(self, label: str, detail: str = "连接提前结束"):
        self.label = label
        self.detail = detail
        self.upstream_kind = "incomplete_stream"
        super().__init__(f"{INCOMPLETE_STREAM_MESSAGE}（{label}：{detail}）")


class ProviderTruncatedError(RuntimeError):
    """上游明确表示输出被长度上限截断（``finish_reason=length/max_tokens``）。

    这不是成功：用户看到的是一个没有结尾的回答。调用方必须保留已产出的
    文本，但状态记 ``truncated``（不能记 ``completed``），并给出中文提示。
    """

    def __init__(self, label: str, finish_reason: str, partial_text: str = ""):
        self.label = label
        self.finish_reason = finish_reason
        self.partial_text = partial_text or ""
        self.upstream_kind = "truncated"
        super().__init__(f"{TRUNCATED_RESPONSE_MESSAGE}（{label}：finish_reason={finish_reason}）")


def _exception_chain(exc: BaseException, limit: int = 8) -> list[BaseException]:
    """沿 ``__cause__`` / ``__context__`` 取异常链（去重、限深）。"""
    seen: list[BaseException] = []
    current: Optional[BaseException] = exc
    while current is not None and len(seen) < limit:
        if any(current is item for item in seen):
            break
        seen.append(current)
        current = current.__cause__ or current.__context__
    return seen


def is_address_rejected_error(exc: BaseException) -> bool:
    """net_guard 的运行时目标拒绝（DNS 不可解析 / 私网端点）。"""
    return isinstance(exc, RuntimeTargetRejected) or "runtimetargetrejected" in type(
        exc
    ).__name__.lower()


def is_certificate_error(exc: BaseException) -> bool:
    """TLS 证书校验失败（SDK 常包成 ``APIConnectionError``，方向极易误诊）。"""
    for err in _exception_chain(exc):
        name = type(err).__name__.lower()
        if "ssl" in name or "cert" in name:
            return True
        text = str(err).lower()
        if "certificate" in text or "self signed" in text or "self-signed" in text:
            return True
    return False


# 兼容内部调用点的短名字（对外统一用上面的公开名）。
_is_address_rejected = is_address_rejected_error
_is_certificate_failure = is_certificate_error


#: OpenSSL ``X509_V_ERR_*`` → 用户下一步该做什么。只映射动作明确的几类，
#: 其余（吊销 / 策略拒绝）走兜底文案，不硬猜。
_CERT_VERIFY_CODE_KINDS = {
    9: "certificate_not_yet_valid",
    10: "certificate_expired",
    18: "certificate_untrusted",  # self signed certificate
    19: "certificate_untrusted",  # self signed certificate in chain
    20: "certificate_untrusted",  # unable to get local issuer certificate
    21: "certificate_untrusted",  # unable to verify the first certificate
    62: "certificate_hostname",  # hostname mismatch
}

#: 拿不到 ``verify_code`` 时（部分 SDK 只保留文案）按顺序匹配关键词：
#: 过期/未生效/域名在前，最后才是"不受信任"——它们的原文都含
#: "certificate verify failed"，先判窄的才不会把过期误报成自签。
_CERT_TEXT_RULES = (
    (
        "certificate_expired",
        ("certificate has expired", "expired certificate", "certificate_expired"),
    ),
    (
        "certificate_not_yet_valid",
        ("not yet valid", "certificate is not yet"),
    ),
    (
        "certificate_hostname",
        (
            "hostname mismatch",
            "ip address mismatch",
            "certificate is not valid for",
            "doesn't match",
            "does not match",
        ),
    ),
    (
        "certificate_untrusted",
        (
            "self signed",
            "self-signed",
            "unable to get local issuer",
            "unable to get issuer certificate",
            "unable to verify the first certificate",
            "unknown ca",
        ),
    ),
)


def certificate_failure_kind(exc: BaseException) -> Optional[str]:
    """把 TLS 失败细分到"用户下一步该做什么"的一类。

    优先读异常链上 ``ssl.SSLCertVerificationError`` 的 ``verify_code`` /
    ``verify_message``（精确），再退回原文字符串。返回值：

    - ``certificate_untrusted`` 自签 / 私有 CA / 公司代理
    - ``certificate_hostname`` 证书域名与访问地址不一致
    - ``certificate_expired`` 证书过期
    - ``certificate_not_yet_valid`` 证书未生效（多为本机时间错）
    - ``certificate`` 是证书问题但认不出具体原因
    - ``None`` 不是证书问题
    """
    if not is_certificate_error(exc):
        return None
    fragments: list[str] = []
    for err in _exception_chain(exc):
        code = getattr(err, "verify_code", None)
        if isinstance(code, int) and not isinstance(code, bool):
            kind = _CERT_VERIFY_CODE_KINDS.get(code)
            if kind:
                return kind
        message = getattr(err, "verify_message", None)
        if isinstance(message, str) and message.strip():
            fragments.append(message.lower())
    fragments.extend(str(err).lower() for err in _exception_chain(exc))
    text = " ".join(fragments)
    for kind, tokens in _CERT_TEXT_RULES:
        if any(token in text for token in tokens):
            return kind
    return "certificate"


def certificate_failure_message(exc: BaseException, model: Any = None) -> str:
    """证书失败的中文可行动文案（技术原文只进日志）。"""
    kind = certificate_failure_kind(exc) or "certificate"
    return _with_model(_CERT_KIND_MESSAGES.get(kind, CERTIFICATE_FAILURE_MESSAGE), model)


def _looks_like_html(text: Any) -> bool:
    lowered = str(text or "").lower()
    return "<html" in lowered or "<!doctype html" in lowered


class TurnCancelled(Exception):
    """本轮生成被主动取消（目前唯一来源：客户端已断开）。

    与真实失败严格区分：它不记 ``llm.call.failed``、不触发重试、不产出错误
    文案，由调用方按「用户中断」收口。
    """

    def __init__(self, reason: str = "client_disconnected"):
        self.reason = _iv.interrupt_mode(reason)
        super().__init__("本轮生成已被取消")


class TurnCancelToken:
    """跨线程取消令牌：网关线程置位，生成线程在检查点退出。

    ``cancel()`` 会顺带执行已登记的关闭回调（provider 的流式 ``response``），
    让阻塞在 ``iter_lines()`` 上的生成线程**立即**抛错退出，而不是干等一次
    读取超时。回调失败一律吞掉：取消本身不能被关闭异常掩盖。
    """

    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._closers: list = []
        self.mode = ""

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()

    def cancel(self, mode: str = "disconnect") -> None:
        with self._lock:
            if self._event.is_set():
                return
            self.mode = _iv.interrupt_mode(mode)
            self._event.set()
            closers = list(self._closers)
            self._closers.clear()
        for closer in closers:
            try:
                closer()
            except Exception:  # noqa: BLE001 - 关闭失败不能掩盖取消
                logger.debug("cancelling provider stream failed", exc_info=True)

    def bind_closer(self, closer) -> None:
        """登记"取消时关闭上游流"的回调；已取消则立即执行。"""
        closer = _iv.closer_or_none(closer)
        if closer is None:
            return
        run_now = False
        with self._lock:
            if self._event.is_set():
                run_now = True
            elif len(self._closers) < _iv.MAX_CLOSERS:
                self._closers.append(closer)
        if run_now:
            try:
                closer()
            except Exception:  # noqa: BLE001
                logger.debug("closing already-cancelled stream failed", exc_info=True)

    def raise_if_cancelled(self) -> None:
        if self._event.is_set():
            raise TurnCancelled(_iv.interrupt_mode(self.mode))


class ProviderTimeoutError(TimeoutError):
    """在超时窗口内没有收到任何**有效内容**（心跳/keepalive 不算）。

    ``httpx`` 的读超时是"每次 read"的：上游持续发
    ``: keepalive`` 时每次 read 都会成功，超时永远不会触发。这里改用
    "最后一次有效内容距今多久"判定。

    ``first_token_timeout`` 与 ``idle_timeout`` 是两个不同的阈值：
    首字之前允许更长等待（本地模型冷启动可能要 1 分钟），首字之后按
    正常节奏判定"卡住"。
    """

    def __init__(
        self,
        label: str,
        timeout: float,
        *,
        before_first_token: bool = False,
        model: Optional[str] = None,
    ):
        self.label = label
        self.timeout = timeout
        self.before_first_token = before_first_token
        self.model = model
        phase = "还没有返回第一个字" if before_first_token else "没有继续返回内容"
        suffix = f"（模型：{model}）" if model else ""
        super().__init__(
            f"{label}在 {timeout:g} 秒内{phase}，可能是首次加载较慢或网络中断{suffix}。"
        )


def _server_detail_text(exc: BaseException) -> str:
    """给用户看的"服务端返回了什么"（已脱敏、已截断）。"""
    detail = getattr(exc, "upstream_detail", None)
    if not isinstance(detail, str):
        return ""
    detail = detail.strip()
    if not detail:
        return ""
    return detail


def technical_detail_for(exc: BaseException) -> str:
    """失败轮次的「技术详情」：只取上游 ``message``（已脱敏、≤120 字）。

    主文案必须是可行动的中文；上游原文只允许出现在界面上**可展开**的
    「技术详情」里。只保留 ``error.message``——``type``、完整响应体、
    请求头一律不进，避免把英文错误码与内部信息当正文展示。
    """
    if isinstance(exc, ProviderChainError):
        # 多模型回落失败：主文案只有中文分类，逐模型的上游原文汇总到这里。
        return "\n".join(
            f"{item.get('model', '未知模型')}: {item['detail']}"
            for item in exc.attempts
            if isinstance(item.get("detail"), str) and item["detail"]
        )
    return sanitize_upstream_detail(_server_detail_text(exc))


def user_facing_failure(exc: BaseException, model: Optional[str] = None) -> str:
    """把 provider 异常翻成用户能行动的中文结论。

    通用文案对空回复/断流/超时都是误导：空回复不是网络问题，断流不是彻底
    失败，超时更不该让用户去查 API Key（配置完全正确也会超时）。
    """
    from error_types import ProviderEmptyResponseError

    # 多模型回落失败：消息里已经逐条列了模型名与真实原因，直接展示，
    # 不能再套一层"这次没有拿到回复"把清单盖掉。
    if isinstance(exc, ProviderChainError):
        return str(exc)
    if isinstance(exc, ProviderEmptyResponseError):
        return _with_model(EMPTY_RESPONSE_MESSAGE, model)
    if isinstance(exc, ProviderTruncatedError):
        return _with_model(TRUNCATED_RESPONSE_MESSAGE, model)
    if isinstance(exc, ProviderStreamIncompleteError):
        return _with_model(INCOMPLETE_STREAM_MESSAGE, model)
    if isinstance(exc, ProviderTimeoutError):
        # 首字慢与"出字后卡住"两种超时给不同建议：前者再等等，后者重试。
        actual = model or exc.model
        attempts = getattr(exc, "_jarvis_retry_attempts", None)
        if isinstance(attempts, int) and attempts > 1:
            # 已经等过两轮：说清"等待超时 + 重试次数"，不再只让用户继续等。
            return _with_model(
                RETRY_TIMEOUT_MESSAGE.format(
                    timeout=exc.timeout, retries=attempts - 1
                ),
                actual,
            )
        if exc.before_first_token:
            return _with_model(TIMEOUT_MESSAGE, actual)
        return _with_model(
            STALLED_RESPONSE_MESSAGE.format(timeout=exc.timeout), actual
        )
    if isinstance(exc, TimeoutError):
        attempts = getattr(exc, "_jarvis_retry_attempts", None)
        if isinstance(attempts, int) and attempts > 1:
            timeout = getattr(exc, "timeout", None)
            if isinstance(timeout, (int, float)):
                return _with_model(
                    RETRY_TIMEOUT_MESSAGE.format(
                        timeout=timeout, retries=attempts - 1
                    ),
                    model,
                )
        return _with_model(TIMEOUT_MESSAGE, model)
    # net_guard 已经写好了可直接展示的中文（"地址当前无法解析"/"指向内网"）。
    # 旧实现把它落到通用文案，等于把最准确的一句诊断丢掉了。
    if _is_address_rejected(exc):
        message = str(exc).strip() or CONNECTION_FAILURE_MESSAGE
        if "内网" in message or "本机" in message:
            message += "如需连接局域网自建服务，请改用 Ollama 类型，或在配置中显式放行该地址。"
        return _with_model(message, model)
    # SDK 把 TLS 失败包成 APIConnectionError（类名含 connection）：必须在
    # "连不上，请确认服务已启动"之前拦下来，否则方向完全相反。再细分到
    # 不受信任 / 域名不匹配 / 过期，用户才知道下一步该做什么。
    if _is_certificate_failure(exc):
        return certificate_failure_message(exc, model)
    name = type(exc).__name__.lower()
    # ReadTimeout/ConnectTimeout 类名带 timeout，若不先判会被下面的
    # 连接分支误吞成「连不上」文案（R3 FI F4）：类名带 timeout 的一律
    # 先归超时，由后面的 timeout 分支给「加载慢/稍后重试」文案。
    is_connect = (
        isinstance(exc, (ConnectionError, OSError))
        or any(token in name for token in _CONNECT_ERROR_NAMES)
    ) and "timeout" not in name
    if is_connect:
        # 代理把"本机端口没开"包装成连接失败/5xx 时，普通文案会让用户去
        # "稍后重试/联系提供方"；回环与本机地址必须直说启动本地服务。
        if getattr(exc, "_jarvis_local_target", False):
            return _with_model(LOCAL_CONNECTION_FAILURE_MESSAGE, model)
        return _with_model(CONNECTION_FAILURE_MESSAGE, model)
    # SDK 会把"请求阶段超时"包成 APITimeoutError（既不是内建 TimeoutError，
    # 也不是 ProviderTimeoutError）。漏掉它就会掉进通用文案，重新引导用户
    # 去查 Key —— 正是 P0 要消除的误导。
    if "timeout" in name:
        attempts = getattr(exc, "_jarvis_retry_attempts", None)
        timeout = getattr(exc, "timeout", None)
        if isinstance(attempts, int) and attempts > 1 and isinstance(timeout, (int, float)):
            return _with_model(
                RETRY_TIMEOUT_MESSAGE.format(timeout=timeout, retries=attempts - 1),
                model,
            )
        return _with_model(TIMEOUT_MESSAGE, model)
    kind = getattr(exc, "upstream_kind", None)
    status = getattr(exc, "status_code", None)
    if kind == "local_unreachable":
        return _with_model(LOCAL_CONNECTION_FAILURE_MESSAGE, model)
    if kind == "context_length_exceeded":
        return _with_model(CONTEXT_LENGTH_EXCEEDED_MESSAGE, model)
    if kind == "quota_exhausted" or status == 402:
        return _with_model(QUOTA_EXHAUSTED_MESSAGE, model)
    if kind in ("invalid_key", "key_revoked") or status in (401, 403):
        return _with_model(INVALID_KEY_MESSAGE, model)
    if kind == "model_not_found":
        # 名字写错时上游原话有用，但只能进「技术详情」（见 technical_detail_for）。
        return _with_model(MODEL_NOT_FOUND_MESSAGE, model)
    if kind == "endpoint_not_found" or status == 404:
        return _with_model(ENDPOINT_NOT_FOUND_MESSAGE, model)
    if kind == "rate_limited" or status == 429:
        return _with_model(RATE_LIMITED_MESSAGE, model)
    if kind == "server_error" or (isinstance(status, int) and status >= 500):
        if getattr(exc, "never_succeeded", False):
            return _with_model(SERVER_ERROR_UNVERIFIED_MESSAGE, model)
        return _with_model(SERVER_ERROR_MESSAGE, model)
    if kind == "bad_request" or status == 400:
        return _with_model(BAD_REQUEST_MESSAGE, model)
    if kind == "proxy_auth" or status == 407:
        return _with_model(PROXY_AUTH_MESSAGE, model)
    if kind == "redirect_blocked" or (isinstance(status, int) and 300 <= status < 400):
        return _with_model(REDIRECT_BLOCKED_MESSAGE, model)
    if kind == "invalid_response":
        return _with_model(INVALID_RESPONSE_MESSAGE, model)
    if kind == "timeout":
        return _with_model(TIMEOUT_MESSAGE, model)
    if kind == "unreachable":
        return _with_model(CONNECTION_FAILURE_MESSAGE, model)
    if kind == "upstream_error":
        return _with_model(GENERATION_FAILURE_MESSAGE, model)
    return _with_model(GENERATION_FAILURE_MESSAGE, model)


def _is_timeout_or_connection(exc: BaseException) -> bool:
    """首次调用的自动重试只针对"再来一次可能就好"的两类失败。

    超时（模型还在加载）与连接中断（keep-alive 被回收）重试一次有意义；
    401/400 重试只会让用户多等几秒再看到同一句错话。
    """
    if isinstance(exc, ProviderTimeoutError):
        return True
    # DNS 不可解析 / 私网拒绝 / 证书不受信任：重试不会变得可解析、可信任，
    # 旧实现把这类 RuntimeError 当"连接问题"重试 4 次，白等约 7 秒。
    if _is_address_rejected(exc) or _is_certificate_failure(exc):
        return False
    if isinstance(exc, ProviderTruncatedError):
        return False
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)):
        return True
    name = type(exc).__name__.lower()
    return "timeout" in name or "connection" in name


class ProviderHTTPError(RuntimeError):
    """上游 HTTP 失败：消息中性、可展示；机器信号单独保留给分类器。

    上游响应体可能包含内部地址、账号信息或英文堆栈，只写服务端日志，
    绝不拼进异常消息（异常消息会进入诊断与部分用户可见路径）。

    ``upstream_kind`` 是**脱敏之前**按状态码 + 上游错误码/关键词算好的分类
    （``context_length_exceeded`` / ``quota_exhausted`` / ``key_revoked`` /
    ``invalid_key`` / ``rate_limited`` / ``model_not_found`` / ``upstream_error``）。
    消费方必须优先读它：中性文案里已经没有 ``insufficient_quota``、
    ``revoked`` 这些词，只看文案会把"去充值"错报成"请稍后重试"。
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        upstream_kind: Optional[str] = None,
        upstream_detail: Optional[str] = None,
        upstream_code: Optional[str] = None,
        upstream_type: Optional[str] = None,
        retry_after: Optional[float] = None,
        upstream_reason: str = "unknown",
        upstream_hints: Optional[dict] = None,
    ):
        super().__init__(message)
        self.status_code = _fv.status_code(status_code)
        #: 上游 ``Retry-After``（秒）；退避时取 ``max(retry_after, 基础退避)``。
        self.retry_after = _fv.retry_after(retry_after)
        #: 服务端错误体里的 ``message``（已脱敏、已截断，≤120 字符）。
        #: 只用于界面「技术详情」；主文案不得拼接它。
        self.upstream_detail = _fv.detail_text(upstream_detail, 512)
        self.upstream_kind = _fv.kind_text(upstream_kind) or None
        #: 上游错误体里的 ``code`` / ``type``，**原样**保留（只能是标识符，绝不含正文）。
        #: 日志据此认出 ``insufficient_quota`` / ``model_not_found`` 这类未来新增错误码。
        self.upstream_code = _fv.kind_text(upstream_code)
        self.upstream_type = _fv.kind_text(upstream_type)
        #: 5xx 且该模型此前从未成功过：文案优先让用户核对接口地址。
        #: 独立于 ``upstream_kind``，避免改变既有的机器分类契约。
        self.never_succeeded = False
        #: Hermes A verdict 传递（B1 纯管道，行为不变）：reason + 四布尔 hints
        #: 只读拷贝，消费方 B2/B3 才用；unknown=无上游判定，不编造。
        #: 形状判定归 failover_value：list hints 不崩、"false" 不读真。
        self.upstream_reason = _fv.reason(upstream_reason)
        self.upstream_hints = _fv.hints(upstream_hints)


def _error_code_type(raw: Any) -> tuple[str, str]:
    """从上游错误体取 ``(code, type)``：只接受短标识符，原样保留、不做翻译。

    错误体可能是已解析的 dict（OpenAI SDK 的 ``exc.body``）或原始 JSON 文本。
    只取 ``error.code`` / ``error.type``（没有 ``error`` 时取顶层同名字段），
    并压缩成单个 token——错误码是给机器认的，不需要也不允许带上正文。
    """
    data: Any = raw
    if isinstance(data, (str, bytes)):
        try:
            data = json.loads(data)
        except (ValueError, TypeError):
            return "", ""
    if not isinstance(data, dict):
        return "", ""
    source = data.get("error")
    if not isinstance(source, dict):
        source = data
    code = source.get("code")
    error_type = source.get("type")
    code_text = str(code).split()[0][:64] if isinstance(code, (str, int)) and str(code).strip() else ""
    type_text = str(error_type).split()[0][:64] if isinstance(error_type, str) and error_type.strip() else ""
    return code_text, type_text


def _neutral_http_message(label: str, status: Optional[int]) -> str:
    if status is not None and 300 <= status < 400:
        return f"{label}返回重定向，已按安全策略拒绝跟随。"
    if status is not None:
        return f"{label}返回 HTTP {status}，详情已记录到服务端日志。"
    return f"{label}请求失败，详情已记录到服务端日志。"


def _upstream_error_text(exc: BaseException) -> str:
    """取上游错误原文，**只用于分类**，绝不进入异常消息或日志正文。"""
    parts: list[str] = []
    body = getattr(exc, "body", None)
    if isinstance(body, (dict, list, str)):
        parts.append(str(body))
    response = getattr(exc, "response", None)
    text = getattr(response, "text", None)
    if isinstance(text, str):
        parts.append(text)
    message = getattr(exc, "message", None)
    if isinstance(message, str):
        parts.append(message)
    parts.append(str(exc))
    return " ".join(parts).lower()


def classify_upstream_error_detailed(
    exc: Optional[BaseException] = None,
    *,
    status: Optional[int] = None,
    text: Optional[str] = None,
) -> dict[str, Any]:
    """在脱敏前给上游 HTTP 失败打机器可读标签。

    ``quota_exhausted`` 与 ``rate_limited`` 在多数厂商都返回 429，
    ``key_revoked`` 与 ``invalid_key`` 都返回 401/403 —— 只能读原文区分。

    判定唯一权威是双引擎 TS 核心 ``sidecar/src/upstream-error.ts``
    （IPC ``upstream.error``，global_legacy 信封，第一百三十批 A）；
    本函数只是适配层，不再保留 Python 判定副本——只采 typed facts
    （已脱敏标签在位布尔、逐 token 组命中布尔、逐状态比较
    outcome/错误 outcome）进 IPC，上游错误原文/异常文案/已有标签
    原文不进 IPC、本地回填。核心不可用时调用抛错 fail-closed，
    绝不回落本地判定编造标签。
    """
    from src.dual_engine import upstream_error as _contract

    code = status
    if not isinstance(code, int) and exc is not None:
        raw = getattr(exc, "status_code", None)
        if not isinstance(raw, int):
            raw = getattr(exc, "status", None)
        if not isinstance(raw, int):
            # google-genai 的 APIError 只暴露 ``code``（HTTP 状态码）。
            raw = getattr(exc, "code", None)
        code = raw if isinstance(raw, int) else None
    # 已经被脱敏过的异常自带机器标签：绝不能拿中性文案再判一次
    # （文案里的 "HTTP 429" 会把 quota_exhausted 退化成 rate_limited）。
    # 标签原文不进 IPC，只传在位布尔，TS 判 existing 优先后本地回填；
    # 此路不采 body/comparison facts，与旧判定短路顺序一致。
    existing = getattr(exc, "upstream_kind", None) if exc is not None else None
    if isinstance(existing, str) and existing:
        verdict = _contract.judge("classify", _contract.GLOBAL_SPACE, {
            "existing_present": True, "hits": {}, "comparisons": {},
        })
        if verdict.get("source") == "existing":
            # 已脱敏标签原文不进 IPC，reason/hints 无从回填：
            # 如实 unknown + 不重试，绝不本地编造判定（B 切片消费时
            # 须以 kind 为准，reason 仅新分类路径可信）。
            return {"kind": existing, "reason": "unknown", "hints": {
                "retryable": False, "should_compress": False,
                "should_rotate_credential": False,
                "should_fallback": False}}
        raise RuntimeError(f"upstream error core verdict drift: {verdict!r}")
    body = (text or "")
    if exc is not None:
        body = f"{body} {_upstream_error_text(exc)}"
    body = body.lower()

    errors: dict[str, BaseException] = {}

    def outcome(name: str, evaluate) -> dict[str, Any]:
        try:
            return {"value": bool(evaluate())}
        except BaseException as err:  # noqa: BLE001 - error outcome fact
            errors[name] = err
            return {"error": True}

    verdict = _contract.judge("classify", _contract.GLOBAL_SPACE, {
        "existing_present": False,
        "hits": {
            "context": any(
                token in body for token in _UPSTREAM_CONTEXT_TOKENS),
            "quota": any(
                token in body for token in _UPSTREAM_QUOTA_TOKENS),
            "model_missing": any(
                token in body for token in _UPSTREAM_MODEL_MISSING_TOKENS),
            "revoked": any(
                token in body for token in _UPSTREAM_REVOKED_TOKENS),
            "rate": any(
                token in body for token in _UPSTREAM_RATE_TOKENS),
            "invalid_key": any(
                token in body for token in _UPSTREAM_INVALID_KEY_TOKENS),
            "html": "<html" in body or "<!doctype html" in body,
            "billing_hard": any(
                token in body for token in _UPSTREAM_BILLING_HARD_TOKENS),
            "usage_transient": any(
                token in body for token in _UPSTREAM_USAGE_TRANSIENT_TOKENS),
            "overloaded": any(
                token in body for token in _UPSTREAM_OVERLOADED_TOKENS),
            "upstream_rate": any(
                token in body for token in _UPSTREAM_RATE_UPSTREAM_TOKENS),
            "upstream_blocked": any(
                token in body for token in _UPSTREAM_BLOCKED_TOKENS),
            "region_blocked": any(
                token in body for token in _UPSTREAM_REGION_TOKENS),
            "model_entitlement": any(
                token in body for token in _UPSTREAM_ENTITLEMENT_TOKENS),
            "content_policy": any(
                token in body for token in _UPSTREAM_CONTENT_POLICY_TOKENS),
            "guardrail": any(
                token in body for token in _UPSTREAM_GUARDRAIL_TOKENS),
            "data_policy": any(
                token in body for token in _UPSTREAM_DATA_POLICY_TOKENS),
            "provider_policy": any(
                token in body for token in _UPSTREAM_PROVIDER_POLICY_TOKENS),
            "payload_too_large": any(
                token in body for token in _UPSTREAM_PAYLOAD_TOKENS),
            "image_too_large": any(
                token in body for token in _UPSTREAM_IMAGE_TOO_LARGE_TOKENS),
            "image_corrupt": any(
                token in body for token in _UPSTREAM_IMAGE_CORRUPT_TOKENS),
            "ssl_cert": any(
                token in body for token in _UPSTREAM_SSL_TOKENS),
            "role_alternation": any(
                token in body for token in _UPSTREAM_ROLE_TOKENS),
            "reasoning_config": any(
                token in body for token in _UPSTREAM_REASONING_CONFIG_TOKENS),
            "reasoning_mandatory": any(
                token in body for token in _UPSTREAM_REASONING_MANDATORY_TOKENS),
            "timeout": any(
                token in body for token in _UPSTREAM_TIMEOUT_TOKENS),
        },
        "comparisons": {
            "eq_402": outcome("eq_402", lambda: code == 402),
            "eq_407": outcome("eq_407", lambda: code == 407),
            "eq_413": outcome("eq_413", lambda: code == 413),
            "range_redirect": outcome(
                "range_redirect",
                lambda: isinstance(code, int) and 300 <= code < 400),
            "range_server": outcome(
                "range_server",
                lambda: isinstance(code, int) and 500 <= code <= 599),
            "eq_400": outcome("eq_400", lambda: code == 400),
            "in_401_403": outcome(
                "in_401_403", lambda: code in (401, 403)),
            "eq_404": outcome("eq_404", lambda: code == 404),
            "eq_429": outcome("eq_429", lambda: code == 429),
            "in_none_200": outcome(
                "in_none_200", lambda: code in (None, 200)),
        },
    })
    if verdict.get("source") == "error":
        # 比较错误只在 TS 判定链走到该比较时重放（原异常对象，
        # 类型/消息与旧判定一致）；链未走到则不抛，与旧短路一致。
        raise errors[verdict["fact"]]
    if verdict.get("source") == "judged":
        return {"kind": str(verdict["kind"]),
                "reason": str(verdict.get("reason") or "unknown"),
                "hints": dict(verdict.get("hints") or {})}
    raise RuntimeError(f"upstream error core verdict drift: {verdict!r}")


def classify_upstream_error(
    exc: Optional[BaseException] = None,
    *,
    status: Optional[int] = None,
    text: Optional[str] = None,
) -> str:
    """旧 kind 面兼容入口：判定在 detailed/TS 核心，本函数只取 kind。"""
    return str(classify_upstream_error_detailed(
        exc, status=status, text=text)["kind"])


_DETAIL_LIMIT = 120
_DETAIL_KEY_PATTERN = re.compile(r"(sk-|Bearer\s+)[A-Za-z0-9_\-\.]{6,}", re.IGNORECASE)


def sanitize_upstream_detail(raw: Any) -> str:
    """把上游错误体压成一句可展示的"服务端原话"。

    用户排查"模型名写错"时必须看到上游到底说了什么；但完整响应体可能含
    密钥、内部地址或整段堆栈，因此这里：优先取 JSON 的 ``error.message`` /
    ``message`` 字段 → 压空白 → 抹掉疑似密钥 → 截断 120 字符。
    """
    if not isinstance(raw, str):
        raw = str(raw or "")
    text = raw.strip()
    if not text:
        return ""
    parsed: Any = None
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        parsed = None
    if isinstance(parsed, dict):
        error = parsed.get("error")
        candidate = None
        if isinstance(error, dict):
            candidate = error.get("message") or error.get("detail")
        elif isinstance(error, str):
            candidate = error
        candidate = candidate or parsed.get("message") or parsed.get("detail")
        if isinstance(candidate, str) and candidate.strip():
            text = candidate
    text = " ".join(text.split())
    text = _DETAIL_KEY_PATTERN.sub(lambda m: f"{m.group(1)}***", text)
    if len(text) > _DETAIL_LIMIT:
        text = text[: _DETAIL_LIMIT - 1].rstrip() + "…"
    return text


def _local_hints(retryable=False, fallback=False):
    return {"retryable": retryable, "should_compress": False,
            "should_rotate_credential": False, "should_fallback": fallback}


def _hints_log(hints) -> str:
    """B4 观测：hints 四布尔紧凑串（r/c/rot/fb），原文永不进日志。"""
    h = _fv.hints(hints)
    return "r=%d,c=%d,rot=%d,fb=%d" % (
        h["retryable"], h["should_compress"],
        h["should_rotate_credential"], h["should_fallback"])


def _raise_upstream_http(label: str, response: Any, *, had_success: bool = True) -> None:
    """上游非 200 统一成中性异常，并保留脱敏前的机器分类。

    直接把 ``response.text`` 拼进异常会把上游英文原文（含内部地址/账号信息）
    带到用户侧；分类必须在丢弃原文之前完成。

    ``had_success`` 表示该模型此前是否成功过：从未成功时的 5xx 更可能是
    接口地址写错（别人的网关恰好返回 5xx），不能断言"联系提供方"。
    """
    status = getattr(response, "status_code", 0)
    raw_text = getattr(response, "text", "")
    _v = classify_upstream_error_detailed(status=status, text=raw_text)
    kind = _v["kind"]
    code, error_type = _error_code_type(raw_text)
    logger.info("%s upstream HTTP failure status=%s kind=%s reason=%s hints=%s",
                label, status, kind, _v["reason"], _hints_log(_v["hints"]))
    error = ProviderHTTPError(
        _neutral_http_message(label, status),
        status_code=status,
        upstream_kind=kind,
        upstream_detail=sanitize_upstream_detail(raw_text),
        upstream_code=code,
        upstream_type=error_type,
        retry_after=_retry_after_seconds(getattr(response, "headers", None)),
        upstream_reason=_v["reason"], upstream_hints=_v["hints"],
    )
    if kind == "server_error" and not had_success:
        error.never_succeeded = True
    raise error


def _neutralize_http_error(
    exc: BaseException,
    label: str = "模型服务",
    *,
    had_success: bool = True,
    local_target: bool = False,
) -> None:
    """把 SDK 的 HTTP 错误消息换成中性文案；非 HTTP 错误原样返回给调用方。

    分类在脱敏之前完成：上游原文可能含密钥/内网地址，所以只保留
    ``upstream_kind`` 与状态码，其余丢弃（不进异常消息、不进日志正文）。

    ``local_target=True`` 时，5xx 多半是系统代理把"本机端口没开"包装出来的：
    归为 ``local_unreachable``，文案改成"连不上本地服务"；非 HTTP 的连接
    失败则给原异常打标记，交给 ``user_facing_failure`` 判本地文案。
    """
    status = getattr(exc, "status_code", None)
    if not isinstance(status, int):
        status = getattr(exc, "status", None)
    if not isinstance(status, int):
        # google-genai 的 APIError 只暴露 ``code``（HTTP 状态码）。
        status = getattr(exc, "code", None)
    if not isinstance(status, int):
        # 200 但响应体不是 JSON（HTML 登录页/网关页）：SDK 抛解析错误，没有
        # HTTP 状态码。必须在这里判断，否则用户只会看到"无法解析"且技术详情为空。
        if _response_validation_error(exc):
            response = getattr(exc, "response", None)
            text = getattr(response, "text", None)
            if isinstance(text, str) and _looks_like_html(text):
                logger.info("%s returned HTML instead of JSON (status=200)", label)
                _raise_invalid_response(
                    label,
                    exc,
                    kind="redirect_blocked",
                    detail=HTML_RESPONSE_DETAIL,
                )
            _raise_invalid_response(label, exc)
        if local_target:
            # 没有状态码的失败（连接被拒绝/代理不可达）：标成本地目标，
            # 让 user_facing_failure 给出"连不上本地服务"，而不是通用网络话术。
            setattr(exc, "_jarvis_local_target", True)
        return
    _v = classify_upstream_error_detailed(exc, status=status)
    kind, reason, hints = _v["kind"], _v["reason"], _v["hints"]
    detail = ""
    body = getattr(exc, "body", None)
    if isinstance(body, (dict, list)):
        detail = sanitize_upstream_detail(json.dumps(body, ensure_ascii=False))
    elif isinstance(body, str):
        detail = sanitize_upstream_detail(body)
    if not detail:
        response = getattr(exc, "response", None)
        text = getattr(response, "text", None)
        if isinstance(text, str):
            detail = sanitize_upstream_detail(text)
    if not detail:
        detail = sanitize_upstream_detail(getattr(exc, "message", "") or str(exc))
    code, error_type = _error_code_type(body)
    response = getattr(exc, "response", None)
    if not code and not error_type:
        code, error_type = _error_code_type(getattr(response, "text", None))
    # 200 + HTML 即便 SDK 给了状态码也要标注真实原因（被网关/登录页拦截）。
    if _looks_like_html(detail):
        kind = "redirect_blocked"
        reason, hints = "upstream_blocked", _local_hints(fallback=True)
        detail = HTML_RESPONSE_DETAIL
    if local_target and status >= 500:
        # 回环/本机地址上的 5xx 不是"对方服务挂了"：更常见的是系统代理
        # 把"本机端口没开"翻译成了 502/503。文案必须是"连不上本地服务"。
        kind = "local_unreachable"
        reason, hints = "unknown", _local_hints()
    logger.info("%s upstream HTTP failure status=%s kind=%s reason=%s hints=%s",
                label, status, kind, reason, _hints_log(hints))
    error = ProviderHTTPError(
        _neutral_http_message(label, status),
        status_code=status,
        upstream_kind=kind,
        upstream_detail=detail,
        upstream_code=code,
        upstream_type=error_type,
        retry_after=_retry_after_seconds(getattr(response, "headers", None)),
        upstream_reason=reason, upstream_hints=hints,
    )
    if kind == "server_error" and not had_success:
        # 从未成功过就 5xx：地址错的概率不低于对方真的挂了，先让用户核对地址。
        error.never_succeeded = True
    raise error from exc


#: 带 kind 的失败里「换一家/再试一次可能成功」的集合（R3 FI F1/F3）：
#: 限流、超时、断连、畸形响应都应触发回落并计入熔断；其余 kind
#: （invalid_key/key_revoked/quota_exhausted/context_length_exceeded 等）
#: 需要人处理或换谁都一样，不在此列（401/403 的跨厂商回落例外在
#: FailoverProvider 内单独判定，见 _auth_fallover_allowed）。
_RETRYABLE_KINDS = frozenset(
    # server_error：B2 前靠 status>=500 分支可重试，unknown 回落
    # kind 集合时必须带上，否则已脱敏 5xx 标签失去重试/回落。
    {"rate_limited", "timeout", "unreachable", "invalid_response",
     "server_error",
     # local_unreachable：本机目标 5xx 的本地覆写 kind（reason=unknown、
     # hints 全清，Hermes B1 不编造判定）；它与 unreachable 同为「这台
     # 本地服务连不上」，换候选完全可能成功——不在集内时 500 raw
     # ProviderHTTPError 直接抛、永不进 chain 汇总（CI 51980080355）。
     "local_unreachable"}
)


def _requests_exception_error(label: str, exc: BaseException) -> "ProviderHTTPError":
    """httpx 传输异常 → 带 kind 的 ProviderHTTPError（R3 FI F1/F4）。

    旧实现把 ConnectionError 与 ReadTimeout 一律包成 unreachable：
    超时被判「不可重试」不回落、不计熔断，文案还误报「连不上」。
    这里按异常类型分开：Timeout 系（ConnectTimeout/ReadTimeout）→
    ``timeout``；其余传输异常 → ``unreachable``。函数名保留历史名
    （调用方/测试已绑），global29 B16 起入参为 httpx 异常。
    """
    import httpx

    if isinstance(exc, httpx.TimeoutException):
        return ProviderHTTPError(
            f"{label}请求超时，请稍后重试。",
            upstream_kind="timeout", upstream_reason="timeout",
            upstream_hints=_local_hints(retryable=True, fallback=True),
        )
    return ProviderHTTPError(
        f"{label}服务不可达，请检查端点与网络。",
        upstream_kind="unreachable", upstream_reason="unreachable",
        upstream_hints=_local_hints(retryable=True, fallback=True),
    )


def _is_retryable_failure(exc: BaseException) -> bool:
    """这个失败重试一次有没有意义？

    旧实现把 401/400/402 也重试 4 次：既放大计费，也把"密钥错了"拖成
    "等了几秒还是不行"。额度耗尽的 429 同样不该重试——再打几次不会让
    余额变多，只会让上游多记几次失败。
    """
    from error_types import ProviderEmptyResponseError

    # 多模型回落失败：每个候选都已经试过一次，整体再重试只会让用户多等。
    if isinstance(exc, ProviderChainError):
        return False
    if isinstance(exc, ProviderEmptyResponseError):
        return True
    if _is_address_rejected(exc) or _is_certificate_failure(exc):
        # 解析不了的主机名 / 不受信任的证书，重试只会让用户多等 7 秒。
        return False
    if isinstance(exc, ProviderTruncatedError):
        return False
    if isinstance(exc, (AttributeError, TypeError, IndexError, KeyError)):
        # 解析代码的编程错误：重试 4 次不会让字段长出来，只会掩盖根因。
        return False
    if isinstance(exc, ProviderStreamIncompleteError):
        return True
    # Hermes B2：reason 已知时 hints.retryable 是唯一重试判定，
    # status/kind 第二判定退役（billing/policy 不原地重试，
    # payload/context 只许压缩后重试，见 generate_with_retry）。
    if _fv.known_reason(getattr(exc, "upstream_reason", None)):
        return _fv.hints(getattr(exc, "upstream_hints", None))["retryable"]
    # reason=unknown（已脱敏标签/本地构造无判定）：回落 kind 集合，
    # 不编造判定。无 kind 的通用瞬态异常维持旧口径可重试。
    # status>=500 是服务端瞬态的硬事实：通用标签 upstream_error
    # 不在 kind 集合里也不能吞掉 5xx 的重试/回落（B2 前靠
    # status 分支，CI 51955255380 实测三例 failover 被吞）。
    kind = getattr(exc, "upstream_kind", None)
    if isinstance(kind, str) and kind and kind != "upstream_error":
        # 已知 kind 是判定：context_length 等即使 status 500 也不重试。
        return kind in _RETRYABLE_KINDS
    status = _fv.status_code(getattr(exc, "status_code", None))
    if status is not None and status >= 500:
        return True
    if isinstance(kind, str) and kind:
        return kind in _RETRYABLE_KINDS
    return True


def _compress_prompt_for_retry(prompt: str) -> Optional[str]:
    """should_compress 时把 prompt 压短一次；压不短返回 None。

    唯一压缩权威是 context_compression（只压 JSON/日志工具输出，
    散文不压、无 Space 日志不压）。含 jarvis-retrieve 取回标记的
    prompt 拒压，防 Space retrieve-token 被压掉。实测变短才返回，
    调用方据此只重发一次，绝不原样重发、绝不循环压缩。
    """
    if not isinstance(prompt, str) or not prompt:
        return None
    if "jarvis-retrieve:" in prompt:
        return None
    try:
        from src.ai.context_compression import compress_tool_output

        outcome = compress_tool_output(prompt, tool_name="retry_compress")
    except Exception:  # noqa: BLE001 - 压缩失败即不重发，抛原错
        logger.debug("retry compress failed", exc_info=True)
        return None
    if outcome.compressed and len(outcome.text) < len(prompt):
        return outcome.text
    return None


# ─── 响应解析共用工具 ───────────────────────────────────────
#
# OpenAI 的 ``message.content`` 在官方 SDK 类型里是 ``str | None``，但
# OpenAI 兼容服务（以及部分新版 API）会返回 **content parts 列表**：
# ``[{"type": "text", "text": "..."}]``。此前 ``return content or ""`` 直接
# 把 list 当字符串返回，``chat`` 后续处理抛 ``AttributeError``，而
# ``generate_with_retry`` 只判"非空"就当成功——同一份响应两条链路结论相反。
# 这里把"取文本"统一成一处，所有 provider/流式/非流式共用。

def _coerce_content_text(content: Any) -> str:
    """``str | None | part | list[part]`` -> reply text (text parts only).

    Judgement lives in ``src.common.multimodal_value``: image /
    thinking / tool parts never contribute their ``text`` field,
    container content never reprs into the reply.
    """
    return _mmv.content_text(content)


def _extract_openai_message_text(message: Any) -> str:
    """取 OpenAI ``message`` 的文本（``content`` 可能是 list）。"""
    return _mmv.message_text(message)


def _extract_openai_payload_text(payload: Any) -> str:
    """取 OpenAI 非流式 payload 的文本；空 ``choices``/缺 ``message`` → ``""``。"""
    return _mmv.payload_text(payload)


def _openai_finish_reason(payload: Any) -> str:
    """取 OpenAI 响应的 ``finish_reason``（dict / SDK 对象 / 原始 JSON 文本）。

    非流式路径旧实现完全不读它，``finish_reason=length`` 的截断回答会被
    当成正常完成；这里统一取值，供调用方判定 ``truncated``。
    """
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except (json.JSONDecodeError, ValueError):
            return ""
    if isinstance(payload, dict):
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            return ""
        first = choices[0]
        if not isinstance(first, dict):
            return ""
        value = first.get("finish_reason")
    else:
        choices = getattr(payload, "choices", None)
        if not isinstance(choices, list) or not choices:
            return ""
        value = getattr(choices[0], "finish_reason", None)
    return str(value or "").strip().lower()


def _embedded_error(payload: Any) -> Any:
    """取出 200 响应体里夹带的 ``error`` 对象（没有则返回 ``None``）。"""
    if isinstance(payload, dict):
        return payload.get("error")
    if payload is None:
        return None
    extra = getattr(payload, "model_extra", None)
    if isinstance(extra, dict):
        return extra.get("error")
    return None


def _raise_embedded_upstream_error(
    label: str, error_payload: Any, *, status: Optional[int] = None
) -> None:
    """200 + ``{"error": ...}``：按错误体分类，**不把原始 JSON 上屏**。

    Ollama / Moonshot / DeepSeek 都会用 200 包错误；不识别就会把
    ``{"error": "..."}`` 直接当回复展示，或者（OpenAI SDK）在
    ``choices[0]`` 上抛 ``AttributeError`` 后重试 4 次。
    """
    try:
        error_text = json.dumps(error_payload, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        error_text = str(error_payload)
    _v = classify_upstream_error_detailed(status=status, text=error_text)
    kind = _v["kind"]
    logger.info(
        "%s upstream body-level error http_status=%s kind=%s reason=%s hints=%s",
        label,
        status if status is not None else "-",
        kind, _v["reason"], _hints_log(_v["hints"]),
    )
    raise ProviderHTTPError(
        f"{label}返回错误，详情已记录到服务端日志。",
        status_code=status if isinstance(status, int) else None,
        upstream_kind=kind,
        upstream_reason=_v["reason"], upstream_hints=_v["hints"],
        upstream_detail=sanitize_upstream_detail(error_text),
    )


def _raise_invalid_response(
    label: str,
    exc: Optional[BaseException] = None,
    *,
    kind: str = "invalid_response",
    detail: str = "",
) -> None:
    """上游返回了无法解析的响应（HTML / 空 body / 非 JSON）。"""
    logger.info(
        "%s returned an unparseable response: %s",
        label,
        type(exc).__name__ if exc is not None else "-",
    )
    raise ProviderHTTPError(
        f"{label}返回了无法解析的响应，请稍后重试。",
        upstream_kind=kind,
        upstream_detail=detail or HTML_RESPONSE_DETAIL,
        upstream_reason=("upstream_blocked" if kind == "redirect_blocked"
                         else "invalid_response"),
        upstream_hints=_local_hints(
            retryable=kind != "redirect_blocked", fallback=True),
    ) from exc


def _retry_after_seconds(headers: Any) -> Optional[float]:
    """读取 ``Retry-After``（秒数或 HTTP-date），无效值一律忽略。"""
    if headers is None:
        return None
    try:
        raw = headers.get("retry-after")
    except Exception:  # noqa: BLE001 - 头部读取失败不影响主流程
        return None
    # Judged (backoff-check): "nan" rode through as a NaN delay and
    # containers were str()-repr'd into the parser.
    return _bv.retry_after_header(raw)


def _response_validation_error(exc: BaseException) -> bool:
    """SDK 在 200 但响应体非 JSON 时抛的解析错误（含 HTML 登录页）。"""
    name = type(exc).__name__.lower()
    return (
        isinstance(exc, (json.JSONDecodeError, ValueError))
        or "responsevalidation" in name
        or "jsondecode" in name
    )


def _require_nonempty_text(label: str, text: str, detail: str = "模型返回为空") -> str:
    """``generate_with_retry`` 之外的直连路径统一判空。

    ``chat`` / ``chat_stream`` 不经过 ``generate_with_retry``，此前空回复直接
    返回 ``""`` 并被上层记成 ``completed``。空内容不是成功，这里显式失败。
    """
    from error_types import ProviderEmptyResponseError

    judged = _mmv.nonempty_text(text)
    if judged is None:
        raise ProviderEmptyResponseError(
            _pv.name_or_default(label, "provider"), detail=detail)
    return judged


def _usage_field(usage: Any, *names: str) -> int:
    """从 dict / SDK 对象两种 usage 里按候选字段名取第一个非空整数。"""
    for name in names:
        value = (
            usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
        )
        if value is not None:
            from src.common.count_value import nonneg_int

            return nonneg_int(value)
    return 0


def _usage_detail(usage: Any, *names: str) -> Any:
    """取 usage 里的嵌套明细对象（如 ``prompt_tokens_details``），无则 None。"""
    for name in names:
        value = (
            usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
        )
        if value is not None:
            return value
    return None


def _usage_breakdown(usage: Any) -> tuple[int, int, int, int]:
    """把各厂商 usage 归一成四元 ``(总输入, 输出, 缓存读, 缓存写)``。

    口径（S3-5，依据 S3-4 缓存评估 §3/§4.4）——只读厂商**实际返回**的
    字段，没返回的记 0，绝不估算：

    * OpenAI / xAI / Moonshot 兼容形：``prompt_tokens`` 是含命中的总量；
      读 = ``prompt_tokens_details.cached_tokens``（xAI 为
      ``input_tokens_details.cached_tokens``），写 = 明细里的
      ``cache_write_tokens`` / ``cache_creation_tokens``（Moonshot）。
    * DeepSeek：读 = ``prompt_cache_hit_tokens``（与 miss 合计 = 总输入）。
    * Anthropic：``input_tokens`` **不含**缓存部分，总输入 =
      input + ``cache_read_input_tokens`` + ``cache_creation_input_tokens``。
    * Google：``prompt_token_count`` 为总量，读 =
      ``cached_content_token_count``。
    * Ollama：``prompt_eval_count`` / ``eval_count``，无缓存字段。
    """
    if usage is None:
        return 0, 0, 0, 0
    # Anthropic 形（字段名独有，先判；注意 OpenAI Responses API 也用
    # input_tokens，但它带 input_tokens_details 且无 cache_*_input_tokens）
    if (
        _usage_detail(usage, "cache_read_input_tokens") is not None
        or _usage_detail(usage, "cache_creation_input_tokens") is not None
        or (
            _usage_detail(usage, "input_tokens") is not None
            and _usage_detail(usage, "prompt_tokens") is None
            and _usage_detail(usage, "prompt_token_count") is None
            and _usage_detail(usage, "input_tokens_details") is None
        )
    ):
        cache_read = _usage_field(usage, "cache_read_input_tokens")
        cache_write = _usage_field(usage, "cache_creation_input_tokens")
        tokens_in = _usage_field(usage, "input_tokens") + cache_read + cache_write
        return tokens_in, _usage_field(usage, "output_tokens"), cache_read, cache_write
    # Google 形
    if _usage_detail(usage, "prompt_token_count") is not None:
        cache_read = _usage_field(
            usage, "cached_content_token_count", "total_cached_tokens"
        )
        total_in = _usage_field(usage, "prompt_token_count")
        return (
            total_in,
            _usage_field(usage, "candidates_token_count", "output_tokens"),
            min(cache_read, total_in),
            0,
        )
    # DeepSeek 形
    hit = _usage_field(usage, "prompt_cache_hit_tokens")
    total_in = _usage_field(usage, "prompt_tokens", "prompt_eval_count", "input_tokens")
    tokens_out = _usage_field(usage, "completion_tokens", "eval_count", "output_tokens")
    if hit:
        return total_in, tokens_out, min(hit, total_in), 0
    # OpenAI 兼容形（含 xAI / Moonshot 明细）
    cache_read = 0
    cache_write = 0
    for detail in (
        _usage_detail(usage, "prompt_tokens_details", "input_tokens_details"),
    ):
        if detail is not None:
            cache_read = _usage_field(detail, "cached_tokens")
            cache_write = _usage_field(
                detail, "cache_write_tokens", "cache_creation_tokens"
            )
    if not cache_read:
        cache_read = _usage_field(usage, "cached_tokens", "total_cached_tokens")
    if not cache_write:
        cache_write = _usage_field(usage, "cache_write_tokens")
    # 缓存读/写是总输入的子集，厂商畸形明细不得超过总量，
    # 否则未缓存输入为负、折扣价反噬总价。
    return (total_in, tokens_out, min(cache_read, total_in),
            min(cache_write, total_in))


def _prompt_cache_key(messages: Any, kwargs: Dict[str, Any], base_url: Any) -> Optional[str]:
    """生成 OpenAI / xAI 的 ``prompt_cache_key``（S3-5，评估 §3/§6）。

    透传纪律：只对官方端点（api.openai.com / api.x.ai）或调用方显式
    给 key 时发送——任意 OpenAI 兼容端点（本地推理、自建网关）可能对
    未知字段直接 400，不能无条件塞。key 口径：显式 ``prompt_cache_key``
    > ``session_id``（xAI 官方建议按会话钉扎）> 静态前缀哈希（同前缀
    请求天然同 key，与 OpenAI「同前缀共享 key 提升命中」口径一致）。
    """
    explicit = str(kwargs.get("prompt_cache_key") or "").strip()
    if explicit:
        return explicit
    host = str(base_url or "")
    if host and "api.openai.com" not in host and "api.x.ai" not in host:
        return None
    session_id = str(kwargs.get("session_id") or "").strip()
    if session_id:
        return f"jarvis-{session_id}"
    system_text = ""
    if isinstance(messages, (list, tuple)):
        system_text = "\n".join(
            str(m.get("content") or "")
            for m in messages
            if isinstance(m, dict) and m.get("role") == "system"
        )
    if not system_text:
        return None
    return "jarvis-" + hashlib.sha256(system_text.encode("utf-8")).hexdigest()[:32]


def _usage_counts(usage: Any) -> tuple[int, int]:
    """把 SDK/dict 两种 usage 统一成 ``(prompt_tokens, completion_tokens)``。

    兼容保留：总输入口径与 :func:`_usage_breakdown` 一致（含缓存部分）。
    """
    tokens_in, tokens_out, _read, _write = _usage_breakdown(usage)
    return tokens_in, tokens_out


def _iter_raw_lines(response):
    """按行读取流式响应；尽量 1 字节粒度，避免心跳被整块缓冲。

    旧 ``requests.iter_lines(chunk_size=512)`` 的 ``read(512)`` 会等满
    512 字节或连接关闭才返回——持续发心跳时空闲检测形同不存在；
    ``chunk_size=1`` 让每个字节立刻可见。httpx 单出口的
    ``iter_lines()`` 无 chunk_size 参数、按到达块逐行产出，走
    TypeError 回退分支。测试 fake 同理。
    """
    try:
        return response.iter_lines(chunk_size=1)
    except TypeError:
        return response.iter_lines()


def _iter_with_cancel(iterable, cancel_token: Optional[TurnCancelToken]):
    """在两个 chunk 之间检查取消令牌；阻塞中的读取由关闭回调打断。"""
    for item in iterable:
        if _iv.is_interrupted(cancel_token):
            raise TurnCancelled(
                _iv.interrupt_mode(getattr(cancel_token, "mode", "")))
        yield item


#: 流式产出合并窗口（秒）。上游按 token 级推送（200 token/s ≈ 每 5ms 一帧），
#: 逐 token 转一帧会让下游把大部分时间花在帧开销上。40ms 落在 30–50ms 目标
#: 区间；设为 0 可关闭合并（排障或基准对比用）。
STREAM_COALESCE_SECONDS = 0.04
#: 单帧字符上限：上游极快时不能为了等时间窗口把一帧撑得无限大。
STREAM_COALESCE_MAX_CHARS = 2048


def _coalesce_stream(tokens, *, interval: Optional[float] = None):
    """把相邻的 ``str`` token 按时间窗口合并后再产出。

    * **首帧立即发出**：合并不能牺牲首字延迟；
    * 非字符串事件（``{"type": "notice"}`` 等）先刷出缓冲区再原样透传，
      保证"正在重试"不会排到已产出的正文后面；
    * 流结束时残余必发，不丢最后一段。
    """
    import time

    window = interval_seconds_or_default(
        STREAM_COALESCE_SECONDS if interval is None else interval,
        STREAM_COALESCE_SECONDS, low=0.001, high=60.0, allow_zero=True)
    if window <= 0:
        yield from tokens
        return

    buffer: list[str] = []
    buffered_chars = 0
    last_flush = time.monotonic()
    sent_any = False
    for item in tokens:
        if not isinstance(item, str):
            if buffer:
                yield "".join(buffer)
                buffer.clear()
                buffered_chars = 0
            yield item
            sent_any = True
            last_flush = time.monotonic()
            continue
        buffer.append(item)
        buffered_chars += len(item)
        if not sent_any:
            # 首帧不等待：用户要尽快看到第一个字。
            yield "".join(buffer)
            buffer.clear()
            buffered_chars = 0
            sent_any = True
            last_flush = time.monotonic()
            continue
        now = time.monotonic()
        if now - last_flush >= window or buffered_chars >= STREAM_COALESCE_MAX_CHARS:
            yield "".join(buffer)
            buffer.clear()
            buffered_chars = 0
            last_flush = now
    if buffer:
        yield "".join(buffer)


def _tools_wire(tools):
    """host 工具清单 {name,description,parameters} -> OpenAI wire。

    形状判定唯一权威 argument_value（argument-check）：plain dict
    行、id 判定 name、有界 description、判定 parameters schema，
    容器/evil 子类/secret 顶层键不骑行，工具数封顶。"""
    from src.common.argument_value import (
        MAX_TOOLS, plain_rows_or_empty, tool_description_or_empty,
        tool_id_or_empty, tool_parameters_or_default)
    from src.common.stream_value import plain_mapping_or_none

    wire = []
    for t in plain_rows_or_empty(tools, MAX_TOOLS):
        if plain_mapping_or_none(t) is None:
            continue
        name = tool_id_or_empty(t.get("name"))
        if not name:
            continue
        wire.append({
            "type": "function",
            "function": {
                "name": name,
                "description": tool_description_or_empty(
                    t.get("description")),
                "parameters": tool_parameters_or_default(
                    t.get("parameters")),
            },
        })
    return wire


def _messages_wire(messages):
    """历史 tool_calls {id,name,arguments} -> OpenAI wire；其余逐字。

    tool_calls 面判定唯一权威 argument_value（argument-check）：
    plain dict 行、封顶、id/name 判定、arguments 判定后上行，
    容器不 stringify、不可序列化不崩、secret 键不回 provider。"""
    from src.common.argument_value import (
        MAX_TOOL_CALLS, arguments_wire_or_empty, plain_rows_or_empty,
        tool_id_or_empty)
    from src.common.stream_value import plain_mapping_or_none

    out = []
    for m in plain_rows_or_empty(messages, 100000):
        if type(m) is not dict:
            if isinstance(m, dict):
                # Evil subclass: plain copy via unbound access, hooks
                # never run; non-dict rows are garbage and drop.
                m = dict(dict.items(m))
            else:
                continue
        if not m.get("tool_calls"):
            out.append(m)
            continue
        calls = []
        for c in plain_rows_or_empty(m.get("tool_calls"), MAX_TOOL_CALLS):
            if plain_mapping_or_none(c) is None:
                continue
            calls.append({
                "id": tool_id_or_empty(c.get("id")),
                "type": "function",
                "function": {
                    "name": tool_id_or_empty(c.get("name")),
                    "arguments": arguments_wire_or_empty(
                        c.get("arguments", {})),
                },
            })
        msg = dict(m)
        msg["tool_calls"] = calls
        msg.setdefault("content", None)
        out.append(msg)
    return out


def _accumulate_tool_call_delta(store, delta_calls):
    """SSE delta.tool_calls 分片按 index 累积 id/name/arguments。

    形状判定唯一权威 argument_value（argument-check）：plain dict
    条目/function、index 归一封顶槽位、id/name/arguments 只认
    exact 有界文本分片且累积封顶，容器/evil 子类不 stringify
    不崩、secret 不进槽。"""
    from src.common.argument_value import (
        MAX_ARGUMENTS_CHARS, argument_fragment_or_empty,
        plain_rows_or_empty, tool_call_index_or_none,
        tool_id_or_empty)
    from src.common.stream_value import plain_mapping_or_none

    if type(store) is not dict:
        return
    for entry in plain_rows_or_empty(delta_calls, 10000):
        if plain_mapping_or_none(entry) is None:
            continue
        idx = tool_call_index_or_none(entry.get("index", 0))
        if idx is None:
            continue
        slot = store.setdefault(
            idx, {"id": "", "name": "", "arguments": ""})
        if type(slot) is not dict:
            continue
        for field in ("id", "name", "arguments"):
            if type(slot.get(field)) is not str:
                slot[field] = ""
        call_id = tool_id_or_empty(entry.get("id"))
        if call_id:
            slot["id"] = call_id
        fn = entry.get("function")
        if plain_mapping_or_none(fn) is None:
            continue
        name = argument_fragment_or_empty(fn.get("name"))
        if name and len(slot.get("name", "")) + len(name) <= 256:
            slot["name"] = slot.get("name", "") + name
        fragment = argument_fragment_or_empty(fn.get("arguments"))
        if fragment and len(slot.get("arguments", "")) \
                + len(fragment) <= MAX_ARGUMENTS_CHARS:
            slot["arguments"] = slot.get("arguments", "") + fragment


def _iter_sse_text(
    lines,
    *,
    label: str,
    idle_timeout: float,
    first_token_timeout: Optional[float] = None,
    on_usage=None,
    collect_tool_calls: bool = False,
):
    """把 OpenAI 兼容 SSE 原始行解析成文本 token。

    与旧实现的区别（每一条都对应一个真实故障）：

    * 原始行而不是 SDK 解析后的 chunk：只有这样才能看到 ``[DONE]``、
      ``: keepalive`` 和半截帧；
    * 缺 ``[DONE]``（且没有 ``finish_reason``）→
      :class:`ProviderStreamIncompleteError`，不再把半截内容当完整回复；
    * 中间坏帧 → 同上，不再 ``continue`` 静默跳过；
    * ``: keepalive`` / ``event: ping`` 不产生 data，既不算内容也不重置
      "最后一次有效内容"时间；
    * 持续 keepalive 超过 ``idle_timeout`` → :class:`ProviderTimeoutError`；
    * ``delta.content`` 为 list（content parts）→ 统一取 text part。
    """
    import time

    # timeout-check-b: garbage idle crashed float(); inf never
    # idle-timed-out. Judged via timeout_value, floor preserved.
    idle = max(0.5, timeout_seconds_or_default(
        idle_timeout, 120.0, high=3600.0))
    first_wait = max(idle, timeout_seconds_or_default(
        first_token_timeout, idle, high=3600.0))
    last_valid = time.monotonic()
    usage = None
    saw_done = False
    saw_finish = False
    content_chars = 0
    truncated_reason = ""
    non_sse: list[str] = []
    # SSE 允许一个事件跨多行 ``data:``，直到空行才算一帧。旧实现逐行
    # json.loads，合法多行帧会被切坏、内容丢失并误判"不完整"。
    data_lines: list[str] = []
    tool_call_store: dict = {}

    def _idle_check() -> None:
        # 首字之前用 first_wait（本地模型冷启动可达 1 分钟），首字之后用 idle：
        # 两个阈值分开，才不会把"加载慢"和"生成卡住"混成同一个超时。
        before_first = content_chars == 0 and not saw_finish
        limit = first_wait if before_first else idle
        if time.monotonic() - last_valid > limit:
            raise ProviderTimeoutError(
                label, limit, before_first_token=before_first
            )

    def _handle_chunk(chunk: dict):
        nonlocal usage, saw_finish, content_chars, last_valid, truncated_reason
        error_payload = chunk.get("error")
        if error_payload:
            _raise_embedded_upstream_error(label, error_payload, status=200)
        chunk_usage = chunk.get("usage")
        if chunk_usage:
            usage = chunk_usage
        for choice in chunk.get("choices") or []:
            if not isinstance(choice, dict):
                continue
            finish = str(choice.get("finish_reason") or "").strip().lower()
            if finish:
                saw_finish = True
                # length / max_tokens 不是成功收尾：内容真实但没说完。
                if finish in TRUNCATED_FINISH_REASONS:
                    truncated_reason = finish
            delta = choice.get("delta") or {}
            if not isinstance(delta, dict):
                continue
            if collect_tool_calls and delta.get("tool_calls"):
                _accumulate_tool_call_delta(
                    tool_call_store, delta["tool_calls"])
                last_valid = time.monotonic()
            token = _coerce_content_text(delta.get("content"))
            if token:
                content_chars += len(token)
                last_valid = time.monotonic()
                yield token

    def _flush_data_frame() -> Any:
        if not data_lines:
            return None
        joined = "\n".join(data_lines)
        data_lines.clear()
        try:
            chunk = json.loads(joined)
        except json.JSONDecodeError as exc:
            raise ProviderStreamIncompleteError(
                label, "流中出现无法解析的数据帧"
            ) from exc
        return chunk

    try:
        for raw in lines:
            _idle_check()
            text = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
            text = text.strip()
            if not text:
                # 空行是 SSE 的事件分隔符：此刻才把多行 data 聚合成一帧。
                chunk = _flush_data_frame()
                if isinstance(chunk, dict):
                    yield from _handle_chunk(chunk)
                continue
            # SSE 注释 / 事件名：都不是内容，不能重置空闲计时。
            if text.startswith(":") or text.startswith("event:"):
                continue
            if not text.startswith("data:"):
                non_sse.append(text)
                continue
            payload = text[5:].strip()
            if payload == "[DONE]":
                chunk = _flush_data_frame()
                if isinstance(chunk, dict):
                    yield from _handle_chunk(chunk)
                saw_done = True
                break
            if not payload:
                continue
            data_lines.append(payload)
            # 单行帧立即解析（不牺牲首字延迟）；跨行帧首次解析失败时继续
            # 累积，等空行/下一行拼成完整 JSON。
            try:
                chunk = json.loads("\n".join(data_lines))
            except json.JSONDecodeError:
                continue
            data_lines.clear()
            if isinstance(chunk, dict):
                yield from _handle_chunk(chunk)
    except (ProviderHTTPError, ProviderStreamIncompleteError, ProviderTimeoutError):
        raise
    except Exception as exc:
        name = type(exc).__name__.lower()
        if isinstance(exc, TimeoutError) or "timeout" in name:
            raise ProviderTimeoutError(
                label, idle, before_first_token=content_chars == 0
            ) from exc
        # 连接被上游截断 / 解码失败：已产出的内容保留，但这一轮不能算完成。
        raise ProviderStreamIncompleteError(
            label, f"{type(exc).__name__}"
        ) from exc
    finally:
        if usage is not None and on_usage is not None:
            on_usage(usage)

    # 流结束时仍有一个未闭合的多行帧：能解析就按帧处理，不能解析就判不完整。
    if data_lines:
        chunk = _flush_data_frame()
        if isinstance(chunk, dict):
            yield from _handle_chunk(chunk)

    # 非 SSE 响应体（HTML / 纯 JSON / 网关忽略 stream 参数）。
    if non_sse:
        blob = "\n".join(non_sse).strip()
        start = blob.find("{")
        parsed = None
        if start >= 0:
            try:
                parsed = json.loads(blob[start:])
            except json.JSONDecodeError:
                parsed = None
        if isinstance(parsed, dict):
            error_payload = parsed.get("error")
            if error_payload:
                _raise_embedded_upstream_error(label, error_payload, status=200)
            token = _extract_openai_payload_text(parsed)
            if token:
                content_chars += len(token)
                last_valid = time.monotonic()
                yield token
            # 上游忽略 stream:true、直接返回整段 JSON：内容完整，且带
            # finish_reason 时必须按正常结束处理，不能再抛"不完整"。
            finish = _openai_finish_reason(parsed)
            if finish:
                saw_finish = True
                if finish in TRUNCATED_FINISH_REASONS:
                    truncated_reason = finish
            if collect_tool_calls:
                for choice in parsed.get("choices") or []:
                    msg = (choice or {}).get("message") or {}
                    _accumulate_tool_call_delta(
                        tool_call_store, msg.get("tool_calls"))
        else:
            if _looks_like_html(blob):
                logger.info("%s returned HTML instead of SSE", label)
                _raise_invalid_response(
                    label,
                    kind="redirect_blocked",
                    detail=HTML_RESPONSE_DETAIL,
                )
            _raise_invalid_response(label)

    if collect_tool_calls and tool_call_store:
        for idx in sorted(tool_call_store):
            slot = tool_call_store[idx]
            if slot["id"] and slot["name"]:
                yield {"type": "tool_call", "id": slot["id"],
                       "name": slot["name"],
                       "arguments": slot["arguments"] or "{}"}
    if content_chars == 0 and not tool_call_store:
        from error_types import ProviderEmptyResponseError

        raise ProviderEmptyResponseError(label, detail="流式响应没有产生任何文本")
    if truncated_reason:
        # 已产出的文本由上层保留；这里明确告知"被截断"，不能静默当成功。
        raise ProviderTruncatedError(label, truncated_reason)
    if not saw_done and not saw_finish:
        raise ProviderStreamIncompleteError(label, "流在没有结束标记的情况下关闭")


def _iter_ndjson_text(
    lines,
    *,
    label: str,
    idle_timeout: float,
    first_token_timeout: Optional[float] = None,
    on_usage=None,
):
    """Ollama ``/api/chat`` 的 NDJSON 流解析。

    与 SSE 版本同一条原则：``done: true`` 才代表正常结束；解析失败的帧
    直接判"不完整"，不再 ``continue`` 后把半截内容当完整回复。
    """
    import time

    # timeout-check-b: garbage idle crashed float(); inf never
    # idle-timed-out. Judged via timeout_value, floor preserved.
    idle = max(0.5, timeout_seconds_or_default(
        idle_timeout, 120.0, high=3600.0))
    first_wait = max(idle, timeout_seconds_or_default(
        first_token_timeout, idle, high=3600.0))
    last_valid = time.monotonic()
    saw_done = False
    content_chars = 0
    truncated_reason = ""
    usage: Optional[dict] = None
    non_json: list[str] = []

    def _idle_check() -> None:
        before_first = content_chars == 0
        limit = first_wait if before_first else idle
        if time.monotonic() - last_valid > limit:
            raise ProviderTimeoutError(
                label, limit, before_first_token=before_first
            )

    try:
        for raw in lines:
            _idle_check()
            text = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
            text = text.strip()
            if not text:
                continue
            if text.startswith(":"):
                continue
            try:
                chunk = json.loads(text)
            except json.JSONDecodeError as exc:
                if not text.startswith("{"):
                    non_json.append(text)
                    continue
                raise ProviderStreamIncompleteError(
                    label, "流中出现无法解析的数据帧"
                ) from exc
            if not isinstance(chunk, dict):
                continue
            error_payload = chunk.get("error")
            if error_payload:
                _raise_embedded_upstream_error(label, error_payload, status=200)
            message = chunk.get("message")
            token = _coerce_content_text(
                message.get("content") if isinstance(message, dict) else None
            )
            if token:
                content_chars += len(token)
                last_valid = time.monotonic()
                yield token
            if chunk.get("done"):
                saw_done = True
                # Ollama 用 done_reason 表达停止原因；length 同样是截断。
                done_reason = str(chunk.get("done_reason") or "").strip().lower()
                if done_reason in TRUNCATED_FINISH_REASONS:
                    truncated_reason = done_reason
                usage = {
                    "prompt_tokens": chunk.get("prompt_eval_count") or 0,
                    "completion_tokens": chunk.get("eval_count") or 0,
                }
                break
    except (ProviderHTTPError, ProviderStreamIncompleteError, ProviderTimeoutError):
        raise
    except Exception as exc:
        name = type(exc).__name__.lower()
        if isinstance(exc, TimeoutError) or "timeout" in name:
            raise ProviderTimeoutError(
                label, idle, before_first_token=content_chars == 0
            ) from exc
        raise ProviderStreamIncompleteError(
            label, f"{type(exc).__name__}"
        ) from exc
    finally:
        if usage is not None and on_usage is not None:
            on_usage(usage)

    if non_json:
        blob = "\n".join(non_json).strip()
        if _looks_like_html(blob):
            logger.info("%s returned HTML instead of NDJSON", label)
            _raise_invalid_response(
                label, kind="redirect_blocked", detail=HTML_RESPONSE_DETAIL
            )
        _raise_invalid_response(label)
    if content_chars == 0:
        from error_types import ProviderEmptyResponseError

        raise ProviderEmptyResponseError(label, detail="流式响应没有产生任何文本")
    if truncated_reason:
        raise ProviderTruncatedError(label, truncated_reason)
    if not saw_done:
        raise ProviderStreamIncompleteError(label, "流在没有 done 标记的情况下关闭")


#: 演示模式开关（与成本/插件/组织等演示种子同一口径）：只有
#: ``JARVIS_DEMO_SEED=1`` 时才允许把"未配置模型"说成演示数据。默认
#: （未设置/非 1）下 MockProvider 绝不编造回复，只返回未配置提示。
DEMO_SEED_ENV = "JARVIS_DEMO_SEED"


def demo_mode_enabled() -> bool:
    """True 当且仅当显式开启演示模式（``JARVIS_DEMO_SEED=1``）。

    每次调用都重读环境变量：测试可用 monkeypatch 切换，进程也无需重启
    就能区分"演示"与"生产未配置"两种行为。
    """
    return (os.environ.get(DEMO_SEED_ENV) or "").strip() == "1"


# 未配置模型时的提示（默认/生产行为）：明确告诉用户发生了什么、下一步
# 怎么做，不再输出 provider 内部状态转储。**注意**：这条文案故意不带
# "[演示数据]"前缀 —— 默认不是演示，贴演示标签本身就是假话；演示模式
# 下的文案见 DEMO_MODEL_NOT_CONFIGURED_MESSAGE。
MODEL_NOT_CONFIGURED_MESSAGE = (
    "还没有配置模型，请先配置模型密钥。"
    "请到「系统设置 → 模型与 Key」填写密钥并选择模型服务，然后重新发送这条消息。"
)

#: 演示模式（``JARVIS_DEMO_SEED=1``）下的同一提示：与默认文案同一含义，
#: 但明确标注 "[演示数据]"，让人一眼看出这不是真实模型回答。
DEMO_MODEL_NOT_CONFIGURED_MESSAGE = (
    "[演示数据] 还没有配置模型，因此无法生成真实回答。"
    "请到「系统设置 → 模型与 Key」填写密钥并选择模型服务，然后重新发送这条消息。"
)

# Provider type enumeration


class ProviderType:
    MOCK = "mock"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OLLAMA = "ollama"
    MOONSHOT = "moonshot"
    DEEPSEEK = "deepseek"

# External framework integration flags


class Framework:
    AUTOgen = "autogen"
    AG2 = "ag2"

# Provider capability metadata


class ProviderCapabilities:
    """Standardized capability metadata for providers"""

    def __init__(self, **kwargs):
        # provider-check: "false" is not a capability, garbage counts
        # read as defaults (provider_value sole authority).
        self.supports_streaming = _pv.capability_flag(kwargs.get("supports_streaming"))
        self.supports_structured_output = _pv.capability_flag(kwargs.get("supports_structured_output"))
        self.supports_function_calling = _pv.capability_flag(kwargs.get("supports_function_calling"))
        self.supports_vision = _pv.capability_flag(kwargs.get("supports_vision"))
        self.supports_embeddings = _pv.capability_flag(kwargs.get("supports_embeddings"))
        self.max_context_tokens = _pv.capability_count(kwargs.get("max_context_tokens"), 4096, 1, 100_000_000)
        self.max_output_tokens = _pv.capability_count(kwargs.get("max_output_tokens"), 1024, 1, 10_000_000)
        self.rate_limit_rpm = _pv.capability_count(kwargs.get("rate_limit_rpm"), 60, 1, 1_000_000)
        self.rate_limit_tpm = _pv.capability_count(kwargs.get("rate_limit_tpm"), 10000, 1, 100_000_000)

# Base provider class


class BaseProvider:
    """Base class for all provider implementations."""

    #: S3-3 推理深度 plumbing 的厂商键（与 reasoning_params 的口径一致）；
    #: 空 = 该类不接深度参数（Mock/Failover 等）。
    PROVIDER_KEY = ""
    #: 最近一次请求实际带上的深度参数标签（未带时 ""），供记账/诊断读取。
    last_reasoning_label: str = ""

    def _reasoning_wire(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """按本轮 ``route_grade`` 算出应合并进请求体的深度参数。

        只读 ``kwargs`` 不弹出：重试路径会用同一份 kwargs 再调一次，
        弹出会让第二次尝试丢参数。各 provider 的请求体都是显式构造，
        ``route_grade`` 本身不会漏进上游请求体。

        非 hard 档 / 厂商或模型不支持 → 空 dict，请求体逐字不变。
        真带上参数时同步上报当前记账作用域（usage_meter），使账本能
        分辨哪次调用带了深度参数；计量失败绝不影响生成。
        """
        # provider-check-f: exact grade/key/model judgement -- a
        # container route_grade/PROVIDER_KEY/model never str()-rides
        # into reasoning params or the usage meter.
        grade = (kwargs or {}).get("route_grade") if isinstance(kwargs, dict) else ""
        provider_key = _pv.provider_type_or_none(self.PROVIDER_KEY) or ""
        if not provider_key or grade != "hard":
            self.last_reasoning_label = ""
            return {}
        from .reasoning_params import reasoning_label, reasoning_params

        model = _pv.request_model_or_default(self.model)
        params = reasoning_params(provider_key, model, grade)
        self.last_reasoning_label = (
            reasoning_label(provider_key, model, grade) if params else ""
        )
        if params and self.last_reasoning_label:
            try:
                from .usage_meter import report_reasoning

                report_reasoning(self.last_reasoning_label)
            except Exception:  # noqa: BLE001 - 计量不能影响生成
                logger.debug("reasoning report skipped", exc_info=True)
        return params

    def __init__(
        self,
        name: str,
        model: str,
        api_key: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: int = 3,
        retry_base_delay: float = 1.0,
        base_url: Optional[str] = None,
        first_token_timeout: Optional[float] = None,
        proxy: Optional[str] = None,
    ):
        # provider-check: identity/key/endpoint shapes judged via
        # provider_value; a list api_key must never repr into the
        # Authorization header, garbage never reads as a name/model.
        self.name = _pv.name_or_default(name)
        self.model = _pv.model_or_default(model)
        # 拼进 ``Authorization`` 之前必须去首尾空白：带空格的 Key 会让
        # HTTP 客户端抛非法 header 值错误，请求根本
        # 没发出去，用户却以为 Key 本身无效。
        if api_key is None or (isinstance(api_key, str) and not api_key.strip()):
            api_key = os.environ.get("AI_PROVIDER_KEY", "[REDACTED]")
        self.api_key = _pv.api_key_or_empty(api_key)
        # 模型配置中心保存的 base_url 需要随实例走：各 provider 的 ``generate``
        # 历史上只读 ``os.environ``/kwargs，导致"界面上填的 base_url"不生效。
        self.base_url = _pv.base_url_or_none(base_url)
        # 所有 provider 都接受 proxy：旧实现只有 OpenAIProvider 在 **kwargs 里读，
        # 构造时传 proxy 会一路冒到 BaseProvider 并抛 TypeError。
        self.proxy = _pv.proxy_or_none(proxy)
        # ``None`` = 调用方没配，用类默认值；显式值（哪怕比默认值短）是硬约束，
        # 任何默认下限都不许盖过它。验收脚本用 2 秒超时验证"超时轮不入账"，
        # 静默抬高会让该轮变成"慢成功"。
        _timeout = _pv.timeout_or_none(timeout)
        self.timeout_explicit = _timeout is not None
        self.timeout = (
            _timeout if _timeout is not None else DEFAULT_GENERATION_TIMEOUT
        )
        # 首字等待与整体读超时是两个阈值：首字之前允许更长的冷启动时间，
        # 首字之后按正常节奏判定"卡住"。用户显式配置的超时是硬约束，
        # 首字等待一律跟随它；180 秒只在完全没配超时时生效。
        # 旧库里的 30 秒已由一次性迁移改成 120 秒，现在还能出现的 30 秒
        # 只可能来自用户自己写下的配置——那就是明确意图，不做任何特判。
        _first = _pv.timeout_or_none(first_token_timeout)
        if _first is not None:
            self.first_token_timeout = _first
        elif not self.timeout_explicit:
            self.first_token_timeout = DEFAULT_FIRST_TOKEN_TIMEOUT
        else:
            self.first_token_timeout = self.timeout
        # 这个超时值是谁定的：``registry``（模型配置中心）/ ``env``
        # （AI_PROVIDER_TIMEOUT）/ ``default``（类默认值）。排障时"120 秒是哪来的"
        # 和"120 秒"本身一样重要。
        self.timeout_source = "default"
        # Bounded/finite (retry sweep 2026-12-26): unbounded retries
        # or inf/NaN/negative base delay made the retry loop a storm
        # or a sleep that raises/hangs and masks the provider error.
        self.max_retries = _pv.retries_or_default(max_retries)
        try:
            _base = float(retry_base_delay)
        except (TypeError, ValueError):
            _base = 1.0
        self.retry_base_delay = (
            min(max(_base, 0.0), 60.0) if math.isfinite(_base) else 1.0)
        # 短超时（< 阈值）不再重试：用户已经把"别让我等"写进配置了。
        self.retry_min_timeout = _retry_min_timeout_from_env()
        self._capabilities = ProviderCapabilities()
        #: 该实例是否成功完成过至少一次生成。首次就 5xx 时优先提示核对
        #: 接口地址（地址错常表现为对方的 5xx），而不是断言对方服务故障。
        self._ever_succeeded = False

    @property
    def capabilities(self) -> ProviderCapabilities:
        return self._capabilities

    def _note_success(self) -> None:
        """生成成功后置位；只用于区分"首次 5xx"与"运行中 5xx"。"""
        self._ever_succeeded = True

    def _note_usage(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        *,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> None:
        """把 provider 返回的**真实** usage 上报给当前记账作用域。

        拿不到 usage 的 provider 不调用这里：账本会回退到估算并保持
        ``estimated=1``，绝不把估算伪装成真实 usage。缓存读/写只在厂商
        usage 实际返回对应字段时非零（见 :func:`_usage_breakdown`）。
        """
        try:
            from .usage_meter import report_usage

            report_usage(
                _pv.request_model_or_default(model, self.model),
                tokens_in,
                tokens_out,
                cache_read=cache_read,
                cache_write=cache_write,
            )
        except Exception:  # noqa: BLE001 - 计量不能影响生成
            logger.debug("usage report skipped", exc_info=True)

    def _note_usage_obj(self, model: str, usage: Any) -> None:
        """从厂商原始 usage 对象四元归一后上报（S3-5 缓存记账入口）。"""
        tokens_in, tokens_out, cache_read, cache_write = _usage_breakdown(usage)
        self._note_usage(
            model,
            tokens_in,
            tokens_out,
            cache_read=cache_read,
            cache_write=cache_write,
        )

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response to prompt. To be implemented by subclasses."""
        raise NotImplementedError

    def generate_with_retry(self, prompt: str, **kwargs) -> str:
        """Generate with automatic retry and error classification.

        An EMPTY response is treated as a FAILURE, not as a successful
        generation.

        Why
        ---
        Several providers normalise a missing completion to ``""`` --
        e.g. ``response.choices[0].message.content or ""`` -- because the SDK
        type allows ``None``. That ``""`` used to flow straight back to the
        caller as a legitimate result. Downstream (``employee.execute``) then
        reported ``status="completed"``, incremented ``completed_tasks`` and
        emitted a ``completed`` metric, while carrying no model output at all.
        That is a silent fake success: every observable signal says the task was
        done, and nothing records that the model actually said nothing. A caller
        that trusts the status string stores an empty answer as if it were the
        model's reply.

        So emptiness is checked HERE, at the provider boundary, rather than at
        each call site. This is the single choke point every consumer already
        routes through, so the fix covers present call sites
        (``employee.execute``, ``goal_task_graph``) and any future one. An
        empty completion is also retried: a transient upstream hiccup that
        returns no content should not be reported as a completed task on the
        first try.

        Raises:
            ProviderError: if every attempt produced an empty response. The
                message names the provider so the failure is actionable instead
                of surfacing as a bare ``""``.
        """
        import time
        from error_types import ProviderEmptyResponseError

        # 非流式路径没有 SSE 通道，界面拿不到"正在重试"：调用方可以传一个
        # 同步回调，由上层转成进度提示（不能传给 generate，它不认识这个参数）。
        on_retry = kwargs.pop("on_retry", None)

        def _notify_retry() -> None:
            if not callable(on_retry):
                return
            try:
                on_retry(RETRY_NOTICE_MESSAGE.format(model=self.model))
            except Exception:  # noqa: BLE001 - 提示失败不能影响生成
                logger.debug("retry notification failed", exc_info=True)

        last_empty_detail = ""
        compressed_once = False
        # +2：压缩重发占一格，不挤掉原有重试额度（max_retries=0 也能压一次）。
        for attempt in range(self.max_retries + 2):
            try:
                response = self.generate(prompt, **kwargs)
            except Exception as e:
                # Hermes B2 should_compress：只许压缩变短后重发一次；
                # 压不短/已压过直接抛原错，绝不原样重试、绝不循环。
                if _fv.hints(getattr(e, "upstream_hints", None))[
                        "should_compress"]:
                    if compressed_once:
                        raise
                    compressed_once = True
                    shorter = _compress_prompt_for_retry(prompt)
                    if shorter is None or len(shorter) >= len(prompt):
                        raise
                    prompt = shorter
                    _notify_retry()
                    continue
                if not _is_retryable_failure(e):
                    raise
                # 超时/连接类只重试一次：第一次多半是模型还在加载，第二次
                # 还超时就应尽快把"较慢"的结论交给用户，而不是再等 4 轮。
                # 短超时（默认 < 5 秒）连这一次都不做，直接报错。
                if _is_timeout_or_connection(e):
                    if not self._retry_allowed(e):
                        raise
                    allowed = min(self.max_retries, 1)
                else:
                    allowed = self.max_retries
                if attempt < allowed:
                    _notify_retry()
                    delay = self._retry_delay(e, attempt)
                    time.sleep(delay)
                    continue
                raise

            # The transport succeeded. Emptiness is a SEPARATE failure mode and is
            # checked OUTSIDE the try above, so it is never re-wrapped by
            # classify_error() into a generic ProviderError (which would triple
            # the message and bury the actionable cause).
            if response is None or not str(response).strip():
                last_empty_detail = (
                    f"type={type(response).__name__}, "
                    f"length={len(response) if isinstance(response, str) else 'n/a'}"
                )
                if attempt < self.max_retries:
                    _notify_retry()
                    delay = min(
                        60.0, self.retry_base_delay * (2 ** attempt))
                    time.sleep(delay)
                    continue
                raise ProviderEmptyResponseError(
                    self.name,
                    detail=f"{last_empty_detail} after {attempt + 1} attempt(s)",
                    attempts=attempt + 1,
                )
            return response

        # Only reachable if max_retries < 0, which no real provider config uses.
        raise ProviderEmptyResponseError(
            self.name,
            detail=last_empty_detail or "no response produced",
        )

    def _retry_allowed(self, exc: BaseException) -> bool:
        """这一次失败是否值得再试一次（只针对超时/连接类）。

        两个条件同时成立才重试：
        1. 失败是"再来一次可能就好"（超时 / 连接被回收）；证书、DNS、
           地址拒绝重试不会变好，直接排除。
        2. 配置的超时不低于阈值（默认 5 秒）。用户把超时压到 2 秒，是在
           明确要求"宁可失败也别让我等"，重试会把 2 秒拖成近 5 秒。
        """
        if not _is_timeout_or_connection(exc):
            return False
        if not self.retry_min_timeout:
            return True
        return self.timeout >= self.retry_min_timeout

    def _retry_delay(self, exc: BaseException, attempt: int) -> float:
        """指数退避 + 抖动；上游给了 ``Retry-After`` 时取两者较大值。

        抖动（0.8~1.2）避免多个会话在同一时刻一起重试；``Retry-After``
        是上游明确要求的等待时间，旧实现从不读取它（``retry_after`` 恒为
        None，分支实际是死代码），导致 ``Retry-After: 2`` 被无视。
        """
        # Judged (backoff-check): garbage attempt crashed min() and a
        # tampered retry_base_delay rode into the sleep.
        base = _bv.bounded_seconds(self.retry_base_delay, 1.0, hi=60.0)
        judged_attempt = _bv.attempt_or_default(attempt, 0, lo=0, hi=16)
        delay = base * (2 ** judged_attempt) * random.uniform(0.8, 1.2)
        retry_after = getattr(exc, "retry_after", None)
        if isinstance(retry_after, (int, float)) \
                and not isinstance(retry_after, bool) \
                and math.isfinite(retry_after) and retry_after > 0:
            delay = max(delay, min(float(retry_after), 60.0))
        return min(max(delay, 0.0), 60.0)

    def chat(self, messages, **kwargs) -> str:
        """Chat-style generation over a message list.

        Default implementation collapses ``messages`` (list of
        ``{"role": ..., "content": ...}`` dicts) into a single text prompt and
        delegates to ``generate``. Chat-native providers (e.g. Ollama) override
        this to use their ``/api/chat`` endpoint for higher multi-turn quality.

        空回复在这里显式失败：``chat`` 不经过 ``generate_with_retry``，旧实现
        会把 ``""`` 当成功返回，上层就记成 ``completed``。
        """
        # provider-check-f: bare-string/container rows never
        # char-split or repr-ride into the collapsed prompt.
        prompt = "\n".join(
            f'{m["role"]}: {m["content"]}'
            for m in _pv.judged_chat_messages(
                messages, ("system", "user", "assistant", "tool"))
        )
        return _require_nonempty_text(self.name, self.generate(prompt, **kwargs))

    def close(self) -> None:
        """Release provider-owned resources (HTTP clients, sessions, ...).

        Default is a no-op: stateless providers own nothing. Providers that
        cache a client override this so a retired instance does not leak
        file descriptors in a long-running gateway.
        """

    def _close_cached_client(self, *, reset=None) -> None:
        """缓存 SDK client 关闭唯一判定（backend-five24）。

        OpenAI/Anthropic/Google 三家此前逐字复制：锁内摘下 client
        置 None（Google 另重置 base_url，reset 回调在锁内执行）、
        锁外 close、异常只 warning 不抛、幂等。
        """
        with self._client_lock:
            client, self._client = self._client, None
            if reset is not None:
                reset()
        if client is not None:
            try:
                client.close()
            except Exception as exc:  # noqa: BLE001 - closing must not raise
                logging.getLogger(__name__).warning(
                    "%s close failed: %s", type(self).__name__, exc
                )

    def chat_stream(self, messages, **kwargs):
        """Stream chat tokens one at a time.

        Default implementation degrades to non-streaming: it yields the full
        reply as a single token. Providers with native streaming (e.g. Ollama)
        override this to yield incremental tokens.

        空回复不会产出一个空 token：``chat`` 会抛
        :class:`ProviderEmptyResponseError`，调用方据此把这一轮判成失败。
        """
        # 取消令牌只对流式实现有意义；非流式降级直接丢掉，避免透传给下层。
        kwargs.pop("cancel_token", None)
        text = self.chat(messages, **kwargs)
        _require_nonempty_text(self.name, text)
        yield text

    def chat_with_retry(self, messages, **kwargs) -> str:
        """非流式对话：超时/连接类失败自动重试一次。

        只重试"再来一次可能就好"的两类：首次冷启动超时、连接被回收。
        401/400 不重试——重试只让用户多等几秒再看到同一句错话。
        """
        import time

        on_retry = kwargs.pop("on_retry", None)
        for attempt in range(2):
            try:
                return self.chat(messages, **kwargs)
            except Exception as exc:
                if attempt >= 1 or not self._retry_allowed(exc):
                    # 带上实际尝试次数：超时文案要说清"已重试几次"，
                    # 否则用户无法判断是冷启动慢还是网络一直不通。
                    setattr(exc, "_jarvis_retry_attempts", attempt + 1)
                    # SDK 的 APITimeoutError 不带 ``timeout`` 属性；不补上的话
                    # 文案拿不到秒数，会退回"首次加载较慢"那句旧话。
                    if getattr(exc, "timeout", None) is None:
                        setattr(exc, "timeout", self.first_token_timeout)
                    raise
                if callable(on_retry):
                    try:
                        on_retry(RETRY_NOTICE_MESSAGE.format(model=self.model))
                    except Exception:  # noqa: BLE001 - 提示失败不能影响生成
                        logger.debug("retry notification failed", exc_info=True)
                time.sleep(self._retry_delay(exc, attempt))
        raise RuntimeError("chat_with_retry: unreachable")

    def stream_with_retry(self, messages, **kwargs):
        """流式对话：首个 token 之前超时/断连时自动重试一次。

        重试前先 yield 一个 ``{"type": "notice"}`` 事件：界面据此显示
        "正在重试"，而不是让用户对着一块空白等第二次冷启动。已经产出过
        token 的轮次绝不重试——重放会让用户看到两段重复回答。

        ``cancel_token`` 置位后不再重试：客户端已经走了，第二次生成既没有
        收件人，又会继续占着会话锁。
        """
        import time

        cancel_token = kwargs.pop("cancel_token", None)
        for attempt in range(2):
            produced = False
            try:
                for token in _coalesce_stream(
                    self.chat_stream(messages, cancel_token=cancel_token, **kwargs)
                ):
                    if _fv.is_cancelled(cancel_token):
                        raise TurnCancelled(_fv.cancel_mode(
                            getattr(cancel_token, "mode", "")))
                    produced = True
                    yield token
                return
            except Exception as exc:
                if _iv.is_interrupted(cancel_token):
                    raise TurnCancelled(cancel_token.mode or "client_disconnected")
                if produced or attempt >= 1 or not self._retry_allowed(exc):
                    setattr(exc, "_jarvis_retry_attempts", attempt + 1)
                    if getattr(exc, "timeout", None) is None:
                        setattr(exc, "timeout", self.first_token_timeout)
                    raise
                yield {
                    "type": "notice",
                    "code": "retrying",
                    "message": RETRY_NOTICE_MESSAGE.format(model=self.model),
                }
                time.sleep(self._retry_delay(exc, attempt))

    def get_capabilities(self) -> Dict[str, Any]:
        """Return provider capabilities metadata."""
        return {
            "name": self.name,
            "model": self.model,
            "type": self.__class__.__name__,
            "supports_streaming": self._capabilities.supports_streaming,
            "supports_structured_output": self._capabilities.supports_structured_output,
            "supports_function_calling": self._capabilities.supports_function_calling,
            "supports_vision": self._capabilities.supports_vision,
            "supports_embeddings": self._capabilities.supports_embeddings,
            "max_context_tokens": self._capabilities.max_context_tokens,
            "max_output_tokens": self._capabilities.max_output_tokens,
        }


# MockProvider for development and testing
class MockProvider(BaseProvider):
    """Mock provider for development, testing, and local operations."""

    def __init__(self, name: str, model: str, api_key: Optional[str] = None,
                 notice: Optional[str] = None, **kwargs):
        super().__init__(name, model, api_key, **kwargs)
        # 调用方专属未配置引导（如工作台指向「连接模型」）；缺省用
        # 通用文案。只回引导、绝不调用真实模型。
        from src.common.mock_value import notice_or_none
        self._notice = notice_or_none(notice)
        self._capabilities = ProviderCapabilities(
            supports_streaming=False,
            supports_structured_output=False,
            supports_function_calling=False,
            supports_vision=False,
            supports_embeddings=False,
            max_context_tokens=4096,
            max_output_tokens=1024,
        )

    def generate(self, prompt: str, **kwargs) -> str:
        """Return the not-configured notice, never a fabricated reply.

        A ``MockProvider`` means no real model is configured. Echoing prompt
        content or dumping capabilities looks like a broken answer and leaks
        internal state, so the user-visible text states the situation and the
        next action.

        Demo vs. production split (``JARVIS_DEMO_SEED``):

        * demo (``=1``): the notice is explicitly labelled "[演示数据]";
        * otherwise: the same notice **without** the demo label -- the
          default install is not a demo, and calling it one would be a lie.
          The text still says "请先配置模型密钥" and points at model
          management; it never invents an answer to the prompt.
        """
        if self._notice:
            return self._notice
        if demo_mode_enabled():
            return DEMO_MODEL_NOT_CONFIGURED_MESSAGE
        return MODEL_NOT_CONFIGURED_MESSAGE


#: 逐模型失败原因的**用户可读**说法。上游原文（英文报错/内网地址）只进日志，
#: 这里只按脱敏前算好的 ``upstream_kind`` 翻成一句能指导下一步的中文。
_CHAIN_REASON_TEXT = {
    "context_length_exceeded": "对话太长，请新开会话或分段发送",
    "quota_exhausted": "额度不足或余额不足，请充值后重试",
    "key_revoked": "API Key 已被停用或吊销，请更换密钥",
    "invalid_key": "API Key 无效或已失效，请更新密钥",
    "rate_limited": "被上游限流，请稍后重试",
    "model_not_found": "模型名不存在或未开通，请核对模型名称",
    # 不能笼统说"以 /v1 结尾"：Anthropic 官方地址照做会变成 /v1/v1/messages
    # （与 ENDPOINT_NOT_FOUND_MESSAGE 同一口径，b6cf7c73 漏改了这张表）。
    "endpoint_not_found": "接口路径不存在，请核对接口地址：OpenAI 兼容端点通常以 /v1 结尾；Anthropic 官方地址不带 /v1",
    "server_error": "模型服务端出错（HTTP 5xx）",
    "bad_request": "请求被上游判为不合法（HTTP 400）",
    "proxy_auth": "代理要求认证（HTTP 407），请检查代理设置",
    "certificate_untrusted": (
        "证书不受信任（自签/私有 CA/公司代理）；不同链路信任来源不同，"
        "在系统里信任证书不一定生效，请改用可直连地址或联系网络管理员"
    ),
    "certificate_hostname": "证书域名与接口地址不匹配，请核对接口地址",
    "certificate_expired": "证书已过期或本机时间不正确，请核对系统时间",
    "certificate_not_yet_valid": "证书尚未生效或本机时间不正确，请核对系统时间",
    "certificate": "服务证书校验失败（自签证书或证书链不受信任）",
    "redirect_blocked": "请求被网关/登录页拦截，返回的不是模型接口",
    "invalid_response": "模型服务返回了不可解析的数据（可能是网关或登录页）",
    "truncated": "回复达到长度上限被截断",
    "address_rejected": "接口地址指向内网或无法解析，已被安全策略拒绝",
    "unreachable": "接口地址不可达，请检查地址、端口与网络",
    "local_unreachable": "连不上本地服务，请确认本地模型服务已启动、端口正确",
    "timeout": "请求超时（模型加载较慢或网络中断），请稍后重试",
    "upstream_error": "上游返回错误",
}

#: B4 文案缺口登记：Hermes A 新 kind 尚无用户文案，现行回落通用句；
#: 单列清单待文案批，不在本批顺手编文案（user_facing 维持 kind 口径）。
_KIND_TEXT_GAPS = frozenset({
    "content_policy_blocked", "data_policy_denied", "guardrail_blocked",
    "provider_policy_blocked", "model_entitlement", "region_blocked",
    "payload_too_large", "image_corrupt", "image_too_large",
    "format_error", "ssl_cert_verification", "upstream_blocked",
})


class ProviderChainError(RuntimeError):
    """所有候选模型都失败：消息本身可直接展示给用户。

    单一 provider 的失败文案只说"这次没拿到回复"，用户不知道系统试过哪些模型、
    每个模型到底败在哪一步。多模型回落必须把**实际尝试顺序**与**每次的真实
    原因**一起交出来，否则"为什么不回落到可用的那个"永远无法自查。
    """

    def __init__(self, attempts: Sequence[Dict[str, str]]):
        self.attempts = [dict(item) for item in attempts]
        kinds = [item.get("kind", "") for item in self.attempts if item.get("kind")]
        # done 帧 / 审计只带一个机器标签：取第一次尝试的分类（"为什么第一个
        # 模型没成"通常最接近用户配置的问题）。
        self.upstream_kind = kinds[0] if kinds else "upstream_error"
        lines = [
            f"{index}. {item.get('model', '未知模型')}：{item.get('reason', '失败')}"
            for index, item in enumerate(self.attempts, 1)
        ]
        super().__init__(
            "所有已配置的模型都没有成功返回，按以下顺序尝试过：\n"
            + "\n".join(lines)
            + "\n请到「系统设置 → 模型与 Key」逐个点「测试连接」排查，或换一个可用模型。"
        )


def _attempt_failure_reason(exc: BaseException) -> Dict[str, str]:
    """把一次失败的尝试翻成 ``{reason, kind}``；不含任何上游原文。"""
    from error_types import ProviderEmptyResponseError

    if isinstance(exc, ProviderEmptyResponseError):
        return {"reason": "模型没有返回内容，请重试或换一个模型", "kind": "empty_response"}
    if isinstance(exc, ProviderTruncatedError):
        return {"reason": "回复达到长度上限被截断", "kind": "truncated"}
    if isinstance(exc, ProviderStreamIncompleteError):
        return {"reason": "回复不完整（连接提前结束）", "kind": "incomplete_stream"}
    if isinstance(exc, ProviderTimeoutError) or isinstance(exc, TimeoutError):
        return {"reason": "请求超时（首次加载较慢或网络中断）", "kind": "timeout"}
    if isinstance(exc, ProviderHTTPError):
        kind = _fv.kind_text(getattr(exc, "upstream_kind", None))
        base = _CHAIN_REASON_TEXT.get(kind, "上游返回错误")
        # ``exc`` 的消息已中性化（只有状态码与"详情见服务端日志"），可安全展示。
        # 上游原文只经 ``technical_detail`` 进可展开的技术详情，绝不拼进主文案。
        return {
            "reason": f"{base}；{exc}",
            "kind": kind or "upstream_error",
            "upstream_reason": _fv.reason(
                getattr(exc, "upstream_reason", None)),
            "upstream_hints": _fv.hints(
                getattr(exc, "upstream_hints", None)),
            "detail": _server_detail_text(exc),
        }
    if _is_address_rejected(exc):
        return {"reason": _CHAIN_REASON_TEXT["address_rejected"], "kind": "address_rejected"}
    if _is_certificate_failure(exc):
        kind = certificate_failure_kind(exc) or "certificate"
        return {
            "reason": _CHAIN_REASON_TEXT.get(kind, _CHAIN_REASON_TEXT["certificate"]),
            "kind": kind,
        }
    name = type(exc).__name__.lower()
    if "timeout" in name:
        # ReadTimeout 等：类名先于连接判定（同 user_facing 口径）。
        return {"reason": _CHAIN_REASON_TEXT["timeout"], "kind": "timeout"}
    if isinstance(exc, (ConnectionError, OSError)) or any(
        token in name for token in _CONNECT_ERROR_NAMES
    ):
        return {"reason": "接口地址不可达，请检查地址与网络", "kind": "unreachable"}
    kind = getattr(exc, "upstream_kind", None)
    if isinstance(kind, str) and kind in _CHAIN_REASON_TEXT:
        return {"reason": _CHAIN_REASON_TEXT[kind], "kind": kind}
    return {"reason": "请求失败（详情已记录到服务端日志）", "kind": "upstream_error"}


def provider_health_key(provider: Any) -> str:
    """熔断记账的稳定身份：优先模型配置 id，其次 名称:模型@地址。

    FailoverProvider 每次请求都会重建，健康状态必须挂在进程级注册表上、
    用跨实例稳定的 key 记账，否则"主模型已死、每次请求都先撞一次墙"。
    """
    config_id = _pv.credential_ref_or_none(
        getattr(provider, "model_config_id", "")) or ""
    if config_id:
        return f"cfg:{config_id}"
    name = _pv.name_or_default(getattr(provider, "name", ""), "?")
    model = _pv.model_or_default(getattr(provider, "model", ""), "?")
    base_url = _pv.base_url_or_none(getattr(provider, "base_url", "")) or ""
    return f"prov:{name}:{model}@{base_url}"


_env_int = partial(env_int, minimum=1, empty_clamps_default=True)


class ProviderHealthRegistry:
    """进程级熔断注册表（防抖动）：连续可重试失败达阈值 → 冷却跳过。

    语义（与 ``FailoverProvider`` 的失败分类严格对齐）：
    * 只统计**可重试**失败（超时/限流/5xx/断流等，见 ``_is_retryable_failure``）；
      401/400 这类"换模型也不会变好"的错误由 FailoverProvider 直接抛出、
      不进熔断——它们需要人来看，不是让系统装作没事。
    * 冷却时长指数退避：base × 2^(熔断次数-1)，上限封顶；冷却到期后放行
      一次试探（half-open），成功即清零复位，失败则以更长冷却重新熔断。
    * 全部候选都在冷却时 FailoverProvider 仍按原顺序全试——熔断只负责
      "别每次都先撞死人"，绝不负责"把用户彻底堵死"。
    """

    def __init__(
        self,
        *,
        failure_threshold: Optional[int] = None,
        base_cooldown_seconds: Optional[float] = None,
        max_cooldown_seconds: float = 600.0,
        clock: Optional[Any] = None,
    ) -> None:
        self._threshold = _pv.threshold_or_none(failure_threshold) or _env_int(
            "JARVIS_FAILOVER_FAILURE_THRESHOLD", 3
        )
        self._base_cooldown = clamped_duration(
            base_cooldown_seconds or float(
                _env_int("JARVIS_FAILOVER_COOLDOWN_SECONDS", 60, minimum=1)),
            default=60.0, low=1.0, high=86400.0)
        self._max_cooldown = clamped_duration(
            max_cooldown_seconds, default=600.0,
            low=self._base_cooldown, high=86400.0)
        self._clock = clock if clock is not None else time.monotonic
        self._lock = threading.Lock()
        # key -> {failures, opens, opened_at, cooldown}
        self._state: Dict[str, Dict[str, float]] = {}
        # half-open 试探单飞（I/J v23 实测）：此前 allow() 是纯检查，
        # 冷却到期瞬间 50 路并发全部放行「一次试探」，且并发试探
        # 失败逐个把退避翻倍（10 路 → 冷却直接封顶 600s）。现试探
        # 须先 claim：同一 key 同时只放一路，其余读冷却走备用；
        # record_success/record_failure/release_probe 结算 claim。
        self._probes: Dict[str, float] = {}

    def allow(self, key: str) -> bool:
        """该 provider 现在可否尝试（冷却中且未到期 → False）。"""
        key = _pv.health_key_or_empty(key)
        if not key:
            return True
        with self._lock:
            state = self._state.get(key)
            if not state or state["failures"] < self._threshold:
                return True
            if key in self._probes:
                return False  # 已有一路在试探，其余继续走备用
            return (monotonic_reading(self._clock) - state["opened_at"]) >= state["cooldown"]

    def in_cooldown(self, key: str) -> bool:
        return not self.allow(key)

    def try_claim_probe(self, key: str) -> str:
        """half-open 试探 claim：claimed/free/busy/cooling。

        free=未熔断无需 claim；claimed=本路独占试探，须以
        record_success/record_failure/release_probe 结算；
        busy=他路试探中；cooling=冷却未到期。
        """
        key = _pv.health_key_or_empty(key)
        if not key:
            return "free"
        with self._lock:
            state = self._state.get(key)
            if not state or state["failures"] < self._threshold:
                return "free"
            if key in self._probes:
                return "busy"
            if (monotonic_reading(self._clock)
                    - state["opened_at"]) < state["cooldown"]:
                return "cooling"
            self._probes[key] = monotonic_reading(self._clock)
            return "claimed"

    def release_probe(self, key: str) -> None:
        """试探未产生可记账结果（不可重试错误/取消/放弃）时释放。"""
        key = _pv.health_key_or_empty(key)
        if not key:
            return
        with self._lock:
            self._probes.pop(key, None)

    def record_failure(self, key: str, reason: str = "unknown",
                       hints=None) -> None:
        key = _pv.health_key_or_empty(key)
        if not key:
            return
        trip_event: Optional[Dict[str, Any]] = None
        with self._lock:
            self._probes.pop(key, None)  # 试探结算
            if key not in self._state and len(self._state) >= _pv.MAX_HEALTH_STATES:
                oldest = min(self._state,
                             key=lambda k: self._state[k]["opened_at"])
                self._state.pop(oldest, None)
            state = self._state.setdefault(
                key, {"failures": 0.0, "opens": 0.0, "opened_at": 0.0, "cooldown": 0.0}
            )
            was_open = state["failures"] >= self._threshold
            state["failures"] += 1
            state["last_reason"] = _pv.reason_or_unknown(reason)
            state["last_hints"] = _pv.hints_or_empty(hints)
            if state["failures"] >= self._threshold:
                state["opens"] += 1
                backoff = self._base_cooldown * (2 ** (state["opens"] - 1))
                state["cooldown"] = min(self._max_cooldown, backoff)
                state["opened_at"] = monotonic_reading(self._clock)
                logger.warning(
                    "model health: %s circuit OPEN (failures=%d, cooldown=%.0fs"
                    " reason=%s hints=%s)",
                    key, int(state["failures"]), state["cooldown"],
                    state["last_reason"], _hints_log(state["last_hints"]),
                )
                if not was_open:
                    # 只在「新跳闸」时发事件：已打开期间的后续失败只续
                    # 冷却、不重复发事件（信源去重口径见 alert_push）。
                    trip_event = {
                        "key": key,
                        "failures": int(state["failures"]),
                        "opens": int(state["opens"]),
                        "cooldown": float(state["cooldown"]),
                        "reason": state["last_reason"],
                        "hints": dict(state["last_hints"]),
                        "recovered": False,
                    }
        if trip_event is not None:
            _notify_circuit_listeners(trip_event)

    def record_success(self, key: str) -> None:
        key = _pv.health_key_or_empty(key)
        if not key:
            return
        recovered_event: Optional[Dict[str, Any]] = None
        with self._lock:
            self._probes.pop(key, None)  # 试探结算
            state = self._state.pop(key, None)
            if state and state["failures"] >= self._threshold:
                logger.info("model health: %s circuit CLOSED (recovered)", key)
                recovered_event = {
                    "key": key,
                    "opens": int(state["opens"]),
                    "at_opens": int(state["opens"]),
                    "recovered": True,
                }
        if recovered_event is not None:
            _notify_circuit_listeners(recovered_event)

    def snapshot(self) -> List[Dict[str, Any]]:
        """当前熔断状态（供诊断/状态面展示，不含任何凭据）。"""
        now = monotonic_reading(self._clock)
        with self._lock:
            out: List[Dict[str, Any]] = []
            for key, state in sorted(self._state.items()):
                cooling = (
                    state["failures"] >= self._threshold
                    and (now - state["opened_at"]) < state["cooldown"]
                )
                out.append({
                    "key": key,
                    "consecutive_failures": int(state["failures"]),
                    "circuit_opens": int(state["opens"]),
                    "cooling_down": cooling,
                    "last_reason": state.get("last_reason", "unknown"),
                    "last_hints": dict(state.get("last_hints") or {}),
                    "cooldown_remaining_seconds": (
                        max(0.0, state["cooldown"] - (now - state["opened_at"]))
                        if cooling else 0.0
                    ),
                    "probe_in_flight": key in self._probes,
                })
            return out


# ─── 熔断事件监听（S3-4 信源挂钩） ─────────────────────────────────
# 监听器只收事件、不参与熔断决策；监听器抛错被吞，绝不反噬熔断记账。
_circuit_listeners: List[Any] = []
_circuit_listeners_lock = threading.Lock()


def register_circuit_listener(fn: Any) -> None:
    """登记熔断事件监听器（跳闸/恢复时以事件 dict 回调，best-effort）。"""
    if not callable(fn):
        raise TypeError("circuit listener must be callable")
    with _circuit_listeners_lock:
        if fn not in _circuit_listeners and len(_circuit_listeners) < _pv.MAX_LISTENERS:
            _circuit_listeners.append(fn)


def _notify_circuit_listeners(event: Dict[str, Any]) -> None:
    with _circuit_listeners_lock:
        listeners = list(_circuit_listeners)
    for fn in listeners:
        try:
            fn(event)
        except Exception:  # noqa: BLE001 - 监听器失败不影响熔断本身
            logger.warning("circuit listener failed", exc_info=True)


_health_registry: Optional[ProviderHealthRegistry] = None
_health_registry_lock = threading.Lock()


def get_provider_health_registry() -> ProviderHealthRegistry:
    global _health_registry
    if _health_registry is None:
        with _health_registry_lock:
            if _health_registry is None:
                _health_registry = ProviderHealthRegistry()
    return _health_registry


def _is_auth_failure(exc: BaseException) -> bool:
    """鉴权类失败（401/403 / key_revoked / invalid_key）。"""
    kind = _fv.kind_text(getattr(exc, "upstream_kind", None))
    status = _fv.status_code(getattr(exc, "status_code", None))
    return kind in ("key_revoked", "invalid_key") or status in (401, 403)


#: 熔断记账的 reason 集（Hermes B3）：只有瞬态类计熔断；
#: billing/auth/policy/model 需人处理或换候选即解，不计。
_HEALTH_RECORD_REASONS = frozenset({
    "rate_limit", "upstream_rate_limit", "overloaded", "server_error",
    "timeout", "unreachable", "invalid_response",
})


def _failover_decision(exc: BaseException) -> tuple[bool, bool, bool]:
    """(可回落下一候选, 应轮换跳同指纹, 计熔断)（Hermes B3）。

    reason 已知时以 hints 为准：should_fallback 或 retryable 任一
    为真可继续（retryable 保旧回落面，如 rate_limit）；rotate 只认
    hints，False 绝不因 hints 弃 Key。reason=unknown 回落旧口径：
    retryable kind 可回落、auth 例外由调用方指纹判定。硬守卫
    （链失败/地址/证书/截断/编程错误）一律不回落。
    """
    from error_types import ProviderEmptyResponseError

    if isinstance(exc, ProviderChainError):
        return (False, False, False)
    if isinstance(exc, (ProviderEmptyResponseError,
                        ProviderStreamIncompleteError)):
        return (True, False, True)
    if _is_address_rejected(exc) or _is_certificate_failure(exc):
        return (False, False, False)
    if isinstance(exc, ProviderTruncatedError):
        return (False, False, False)
    if isinstance(exc, (AttributeError, TypeError, IndexError, KeyError)):
        return (False, False, False)
    reason = _fv.known_reason(getattr(exc, "upstream_reason", None))
    if reason:
        hints = _fv.hints(getattr(exc, "upstream_hints", None))
        can = hints["should_fallback"] or hints["retryable"]
        rotate = hints["should_rotate_credential"]
        record = hints["retryable"] and (
            reason in _HEALTH_RECORD_REASONS)
        return (can, rotate, record)
    if _is_retryable_failure(exc):
        return (True, False, True)
    return (False, False, False)


def _provider_config_fingerprint(provider: Any) -> tuple:
    """「同一厂商/同一配置」的判定指纹（仅作相等比较，绝不进日志/文案）。

    厂商（类/PROVIDER_KEY）、配置 id、端点、Key 任一不同即视为不同
    配置：Key 被吊销只杀死持有那把 Key 的候选，换一家独立配置的
    备用模型完全可能成功（R3 FI F2）。
    """
    return (
        _fv.fingerprint_part(getattr(provider, "PROVIDER_KEY", ""))
        or type(provider).__name__,
        _fv.fingerprint_part(getattr(provider, "model_config_id", "")),
        _fv.fingerprint_part(getattr(provider, "base_url", "")),
        _fv.fingerprint_part(getattr(provider, "api_key", "")),
    )


class FailoverProvider(BaseProvider):
    """按给定顺序依次尝试多个已配置模型，全部失败时给出完整清单。

    * 顺序由调用方决定（聊天链里「设为默认」的模型排第一），本类不做重排；
    * 流式在**已经吐过字**之后失败时不再换模型：重放会让用户看到两段回答；
    * 单个模型的重试仍由该 provider 自身负责，本类只负责"换下一个"；
    * 熔断防抖：连续可重试失败达阈值的模型会被 ``ProviderHealthRegistry``
      冷却跳过（冷却到期自动试探恢复）；全部在冷却时仍按原顺序全试。
    """

    def __init__(
        self,
        providers: Sequence[BaseProvider],
        *,
        labels: Optional[Sequence[str]] = None,
        name: str = "model-chain",
        health_registry: Optional[ProviderHealthRegistry] = None,
    ):
        if (not isinstance(providers, (list, tuple)) or not providers
                or len(providers) > _pv.MAX_CHAIN
                or not all(isinstance(p, BaseProvider) for p in providers)):
            raise ValueError("模型链至少需要一个模型服务")
        primary = providers[0]
        super().__init__(
            name,
            getattr(primary, "model", "") or "default",
            None,
            timeout=getattr(primary, "timeout", None),
            first_token_timeout=getattr(primary, "first_token_timeout", None),
        )
        self._providers = list(providers)
        self._labels = _pv.labels_or_derived(labels, [
            _pv.model_or_default(getattr(p, "model", ""), "模型")
            for p in self._providers
        ])
        self._capabilities = primary.capabilities
        # 运行期归属标记与主模型一致：审计里"这一轮用了谁的 Key"仍按主模型算。
        # 形状判定归 failover_value：垃圾归属读空，绝不 repr 进账本。
        self.model_config_id = _fv.served_config_id(
            getattr(primary, "model_config_id", ""))
        self.owner_principal = _fv.served_owner(
            getattr(primary, "owner_principal", ""))
        self.timeout_source = _fv.kind_text(
            getattr(primary, "timeout_source", "default")) or "default"
        #: 最近一次成功应答的**实际**模型/归属（跨厂商切换后按它记账）。
        self.last_served_model = self.model
        self.last_served_owner = self.owner_principal
        #: 最近一次实际应答所用 Key 的配置 id（账本按 Key 归集，S3-3 A1）。
        self.last_served_config_id = self.model_config_id
        #: 最近一次切换的前序模型标签（供 done 帧 ``fell_back_from``）。
        self.last_fell_back_from: list[str] = []
        self.last_failover_notice = ""
        # 健康注册表鸭子判定：三方法齐备才认（测试桩/注入实现），
        # 垃圾回落进程注册表；记账本身 best-effort 见 _health_*。
        self._health = (
            health_registry
            if all(callable(getattr(health_registry, name, None))
                   for name in ("in_cooldown", "record_success",
                                "record_failure"))
            else get_provider_health_registry())
        #: 最近一次因熔断冷却被跳过的模型标签（供诊断/状态面展示）。
        self.last_skipped_cooling: list[str] = []

    @property
    def models(self) -> list[str]:
        """实际会被尝试的模型顺序（供日志/诊断/测试断言）。"""
        return list(self._labels)

    def _record(self, index: int, exc: BaseException) -> Dict[str, str]:
        item = _attempt_failure_reason(exc)
        logger.warning(
            "model chain: attempt %s/%s model=%s failed (%s: %s"
            " reason=%s hints=%s)",
            index + 1,
            len(self._providers),
            self._labels[index],
            type(exc).__name__,
            _fv.kind_text(getattr(exc, "upstream_kind", None)) or "-",
            _fv.reason(getattr(exc, "upstream_reason", None)),
            _hints_log(_fv.hints(getattr(exc, "upstream_hints", None))),
        )
        return {"model": self._labels[index], **item}

    def _reset_failover_state(self) -> None:
        self.last_fell_back_from = []
        self.last_failover_notice = ""
        self.last_served_model = _fv.served_model(
            getattr(self._providers[0], "model", ""), self.model)
        self.last_served_owner = _fv.served_owner(
            getattr(self._providers[0], "owner_principal", ""))
        self.last_served_config_id = _fv.served_config_id(
            getattr(self._providers[0], "model_config_id", ""))

    def _mark_served(self, index: int) -> None:
        provider = self._providers[index]
        self.last_served_model = _fv.served_model(
            getattr(provider, "model", ""), self.model)
        self.last_served_owner = _fv.served_owner(
            getattr(provider, "owner_principal", ""))
        self.last_served_config_id = _fv.served_config_id(
            getattr(provider, "model_config_id", ""))
        if index > 0:
            self.last_fell_back_from = list(self._labels[:index])
            self.last_failover_notice = FAILOVER_NOTICE_MESSAGE.format(
                model=self.last_served_model
            )

    def _in_cooldown(self, provider) -> bool:
        """冷却判定只认真 True；健康面垃圾/抛错读未冷却（照常试）。"""
        try:
            return self._health.in_cooldown(
                provider_health_key(provider)) is True
        except Exception:  # noqa: BLE001 - 健康面不能堵死模型链
            logger.debug("model chain: cooldown check failed",
                         exc_info=True)
            return False

    def _health_success(self, provider) -> None:
        """记账 best-effort：已应答后记账失败绝不重跑整链。"""
        try:
            self._health.record_success(provider_health_key(provider))
        except Exception:  # noqa: BLE001
            logger.debug("model chain: record_success failed",
                         exc_info=True)

    def _health_failure(self, provider, exc: BaseException) -> None:
        try:
            self._health.record_failure(
                provider_health_key(provider),
                reason=_fv.reason(getattr(exc, "upstream_reason", None)),
                hints=_fv.hints(getattr(exc, "upstream_hints", None)))
        except TypeError:  # 注入的旧签名健康桩
            try:
                self._health.record_failure(provider_health_key(provider))
            except Exception:  # noqa: BLE001
                logger.debug("model chain: record_failure failed",
                             exc_info=True)
        except Exception:  # noqa: BLE001
            logger.debug("model chain: record_failure failed",
                         exc_info=True)

    def _claim_probe(self, provider) -> str:
        """half-open 试探单飞 claim（I/J v23）；健康面异常读 free。"""
        claim = getattr(self._health, "try_claim_probe", None)
        if not callable(claim):
            return "free"  # 旧签名注入桩：无单飞能力，照常试
        try:
            verdict = claim(provider_health_key(provider))
        except Exception:  # noqa: BLE001 - 健康面不能堵死模型链
            logger.debug("model chain: probe claim failed",
                         exc_info=True)
            return "free"
        return verdict if verdict in (
            "claimed", "free", "busy", "cooling") else "free"

    def _release_probe(self, provider) -> None:
        release = getattr(self._health, "release_probe", None)
        if not callable(release):
            return
        try:
            release(provider_health_key(provider))
        except Exception:  # noqa: BLE001
            logger.debug("model chain: probe release failed",
                         exc_info=True)

    def _attempt_plan(self) -> list[int]:
        return self._plan()[0]

    def _plan(self) -> tuple[list[int], bool]:
        """本轮尝试顺序（原始下标）：冷却中的先跳过；全在冷却则全试。

        跳过名单记到 ``last_skipped_cooling`` 并打日志——熔断是"替用户省
        等待时间"，不是"背着用户改顺序"，状态面随时可查。第二返回值
        标记全冷却全试：该模式下 claim=cooling 不跳过（绝不堵死）；
        非全冷却时 claim=cooling 说明试探刚失败重开，迟到者跳备用。
        """
        self.last_skipped_cooling = []
        cooling = [
            index
            for index, provider in enumerate(self._providers)
            if self._in_cooldown(provider)
        ]
        if not cooling:
            return list(range(len(self._providers))), False
        if len(cooling) == len(self._providers):
            logger.warning(
                "model chain: all %d models in cooldown; trying full order anyway",
                len(self._providers),
            )
            return list(range(len(self._providers))), True
        self.last_skipped_cooling = [self._labels[i] for i in cooling]
        logger.warning(
            "model chain: skipping cooling-down model(s): %s",
            ", ".join(self.last_skipped_cooling),
        )
        skipped = set(cooling)
        return [i for i in range(len(self._providers))
                if i not in skipped], False

    def _auth_fallover_allowed(
        self, plan: Sequence[int], index: int, exc: BaseException
    ) -> bool:
        """鉴权失败是否可继续回落（R3 FI F2）。

        401/403 的旧口径是「换模型也不会变好」直接抛——但跨厂商链上
        备用模型持独立 Key，主 Key 被吊销时备用完全可用。仅当后续
        候选里存在**不同厂商/不同配置**者才放行回落；同厂商同配置
        （同一把 Key）则维持直接抛。鉴权失败不计熔断（需人处理）。
        """
        if not _is_auth_failure(exc):
            return False
        try:
            position = list(plan).index(index)
        except ValueError:
            return False
        current = _provider_config_fingerprint(self._providers[index])
        return any(
            _provider_config_fingerprint(self._providers[j]) != current
            for j in plan[position + 1:]
        )

    def _remaining_after(self, plan, index, exc, rotate, skipped):
        """失败后仍可试的后续下标；rotate 时同指纹候选入 skipped。"""
        position = list(plan).index(index)
        remaining = [j for j in plan[position + 1:] if j not in skipped]
        if rotate:
            current = _provider_config_fingerprint(self._providers[index])
            same = [j for j in remaining
                    if _provider_config_fingerprint(
                        self._providers[j]) == current]
            skipped.update(same)
            remaining = [j for j in remaining if j not in skipped]
        return remaining

    def _run(self, call) -> str:
        attempts: list[dict[str, str]] = []
        self._reset_failover_state()
        plan, all_cooling = self._plan()
        skipped: set[int] = set()
        for position, index in enumerate(plan):
            if index in skipped:
                continue
            provider = self._providers[index]
            claim = self._claim_probe(provider)
            if claim in ("busy", "cooling") and not all_cooling and any(
                    j not in skipped for j in plan[position + 1:]):
                # 他路试探中/试探刚失败重开：本路走备用，不 herd。
                self.last_skipped_cooling.append(self._labels[index])
                continue
            claimed = claim == "claimed"
            try:
                result = call(provider)
                self._health_success(provider)
                self._mark_served(index)
                return result
            except Exception as exc:  # noqa: BLE001 - 逐条记录
                attempts.append(self._record(index, exc))
                can, rotate, record = _failover_decision(exc)
                if record:
                    self._health_failure(provider, exc)
                elif claimed:
                    self._release_probe(provider)
                if not can:
                    # reason=unknown 的 auth 旧例外（FI F2）：后续有
                    # 不同配置候选才回落；其余直接抛。
                    if self._auth_fallover_allowed(plan, index, exc):
                        continue
                    if len(attempts) > 1 and index == plan[-1]:
                        break
                    raise
                remaining = self._remaining_after(
                    plan, index, exc, rotate, skipped)
                if not remaining:
                    # 无可试候选（rotate 跳光同指纹/链走完）：抛逐序
                    # 清单链错误，单模型亦然——原始上游详情只进技术
                    # 详情，主文案脱敏（CI 51955255380 leaky 例）。
                    break
            except BaseException:
                if claimed:
                    self._release_probe(provider)
                raise
        raise ProviderChainError(attempts)

    def generate(self, prompt: str, **kwargs) -> str:
        return self._run(lambda provider: provider.generate(prompt, **kwargs))

    def chat(self, messages, **kwargs) -> str:
        return self._run(lambda provider: provider.chat(messages, **kwargs))

    def chat_stream(self, messages, **kwargs):
        attempts: list[dict[str, str]] = []
        produced = False
        cancel_token = kwargs.get("cancel_token")
        self._reset_failover_state()
        plan, all_cooling = self._plan()
        if plan and plan[0] != 0:
            # 主模型在冷却中被跳过：开口前先明示，不许用户以为还是主模型。
            yield {
                "type": "notice",
                "code": "failover",
                "message": FAILOVER_NOTICE_MESSAGE.format(
                    model=self._labels[plan[0]]
                ),
            }
        skipped: set[int] = set()
        for position, index in enumerate(plan):
            if index in skipped:
                continue
            provider = self._providers[index]
            claim = self._claim_probe(provider)
            remaining_busy = [j for j in plan[position + 1:]
                              if j not in skipped]
            if claim in ("busy", "cooling") and not all_cooling \
                    and remaining_busy:
                self.last_skipped_cooling.append(self._labels[index])
                yield {
                    "type": "notice",
                    "code": "failover",
                    "message": FAILOVER_NOTICE_MESSAGE.format(
                        model=self._labels[remaining_busy[0]]),
                }
                continue
            claimed = claim == "claimed"
            settled = False
            try:
                for token in provider.chat_stream(messages, **kwargs):
                    if _fv.is_cancelled(cancel_token):
                        raise TurnCancelled(_fv.cancel_mode(
                            getattr(cancel_token, "mode", "")))
                    produced = True
                    yield token
                self._health_success(provider)
                settled = True
                self._mark_served(index)
                return
            except Exception as exc:  # noqa: BLE001
                if _fv.is_cancelled(cancel_token):
                    raise TurnCancelled(
                        _fv.cancel_mode(getattr(cancel_token, "mode", "")))
                if produced:
                    # 已经吐过字：这一段是真实内容，抛给上层按"断流/不完整"处理。
                    raise
                attempts.append(self._record(index, exc))
                can, rotate, record = _failover_decision(exc)
                if record:
                    self._health_failure(provider, exc)
                    settled = True
                remaining: list[int] = []
                if can:
                    remaining = self._remaining_after(
                        plan, index, exc, rotate, skipped)
                    # 单模型无路亦走链错误脱敏，不抛原始上游详情。
                elif self._auth_fallover_allowed(plan, index, exc):
                    remaining = [j for j in plan[position + 1:]
                                 if j not in skipped]
                elif not (len(attempts) > 1
                          and position + 1 >= len(plan)):
                    raise
                # 切换前显式告知：不允许"悄悄换成另一家厂商"。
                if remaining:
                    yield {
                        "type": "notice",
                        "code": "failover",
                        "message": FAILOVER_NOTICE_MESSAGE.format(
                            model=self._labels[remaining[0]]
                        ),
                    }
            finally:
                if claimed and not settled:
                    self._release_probe(provider)
        raise ProviderChainError(attempts)

    def close(self) -> None:
        # close-check: garbage provider list crashed / iterated
        # text; provider repr (secret fields) rode into logs.
        from src.common.close_value import close_all_quietly
        close_all_quietly(getattr(self, "_providers", None))


def _guard_base_url(url) -> str:
    """从 httpx/httpx2 的 URL 提取交给守卫校验的 base URL（scheme://host[:port]）。

    端口要带上：回环白名单（11434/1234/8000/8080）按端口判定，不带端口会让
    本地推理放行判定失效。
    """
    host = url.host
    if not host:
        return ""
    netloc = f"[{host}]" if ":" in host else host
    scheme = url.scheme
    port = url.port
    default = 443 if scheme == "https" else 80
    if port is not None and port != default:
        netloc = f"{netloc}:{port}"
    return f"{scheme}://{netloc}"


def _guarded_transport_cls(module):
    """构造"守卫建连"同步传输类：实际建连强制使用守卫校验过的解析结果。

    httpx 与 anthropic 1.x 内部的 httpx2 在 ``HTTPTransport.handle_request``
    上形状一致（构造 core Request 交给连接池），这里按传入模块生成对应实现
    （httpx→httpcore、httpx2→httpcore2），OpenAI / Anthropic 两个 provider
    共用一套。行为要点（对应 known-gaps G-10 建连层缺口）：

    * ``handle_request`` 先经 :func:`net_guard.resolve_connection_target`
      取回**已校验**的地址列表——当前线程已钉住直接采用，未钉住按同一策略
      重新校验；校验不通过一律中止连接（fail-closed），绝不退回自行解析；
    * 未配置显式代理时，把连接 origin 改写为已校验 IP 并逐个尝试（与
      ``socket.create_connection`` 相同的多地址回退语义）；TLS 的 SNI 与
      证书校验仍按**原域名**进行（``extensions["sni_hostname"]``，httpcore
      原生支持）——TLS 不削弱；``Host`` 头在请求构造时已按原主机名生成，
      改写连接目标不影响它；
    * 配置了显式代理时保留原主机名交由代理转发：httpcore 隧道的 TLS
      server_hostname 取自 origin 主机名，改写成 IP 会破坏 SNI/证书校验；
      此路径下守卫校验仍然生效，代理自身按它看到的域名解析属于代理的信任
      边界（known-gaps 残余面如实披露）。

    背景（2026-11-10 实测）：线程钉住对"进程内直连"有效，但 httpx 客户端
    在 ``trust_env=True`` 时会把请求交给系统/环境代理，代理在**自己的进程
    里**解析域名——线程钉住够不着，同名漂移与校验后翻转下连接会真实落到
    漂移地址（上一切片 P4/P5 的缺口机制）。因此 OpenAI provider 不再把
    ``trust_env`` 交给 ``httpx.Client`` 去建代理挂载，与 Ollama/Moonshot/DeepSeek
    单出口 ``trust_env=False`` 的既有行为对齐；SSL 上下文的 trust_env 语义
    保持不变。
    """
    import importlib

    core_name = "httpcore2" if module.__name__ == "httpx2" else "httpcore"
    # 仅为副作用导入（预热 httpcore 模块缓存），不使用返回值。
    importlib.import_module(core_name)

    class GuardedHTTPTransport(module.HTTPTransport):
        def __init__(
            self,
            *,
            context: str = "模型服务",
            has_credential: bool = False,
            allow_loopback: bool = False,
            allow_private_service: bool = False,
            **kwargs,
        ):
            self._guard_kwargs = {
                "context": context,
                "has_credential": has_credential,
                "allow_loopback": allow_loopback,
                "allow_private_service": allow_private_service,
            }
            # proxy-check: only a judged proxy URL counts as proxied;
            # garbage/empty must not skip the guard DNS layer while
            # the transport direct-connects or crashes.
            self._explicit_proxy = _pv.proxy_or_none(kwargs.get("proxy"))
            self._proxied = self._explicit_proxy is not None
            if "proxy" in kwargs:
                kwargs["proxy"] = self._explicit_proxy
            super().__init__(**kwargs)

        def handle_request(self, request):
            scheme = request.url.scheme
            if scheme not in HTTP_SCHEMES:
                return super().handle_request(request)
            targets = self._validated_targets(request)
            if self._proxied or not targets:
                # 显式代理：保留主机名（隧道 SNI 语义），守卫校验已经生效。
                return super().handle_request(request)
            original_url = request.url
            original_extensions = request.extensions
            last_connect_error = None
            try:
                for _family, address in targets:
                    # 以已校验 IP 直连：连接的是 IP，TLS 验证的是原域名。
                    # 注意不能用 copy.copy(request)：httpx.Request.__getstate__
                    # 会把 stream 换成 UnattachedStream，复制后请求体变成
                    # StreamClosed；这里就地改写、finally 复原。
                    request.url = original_url.copy_with(
                        host=f"[{address}]" if ":" in address else address
                    )
                    request.extensions = dict(original_extensions)
                    if scheme == "https":
                        request.extensions["sni_hostname"] = original_url.host
                    try:
                        return super().handle_request(request)
                    except module.ConnectError as exc:
                        # 连接阶段失败才轮到下一个已校验地址；写入阶段的失败
                        # （WriteError 等）原样上抛，绝不重放请求体。
                        last_connect_error = exc
                        continue
            finally:
                request.url = original_url
                request.extensions = original_extensions
            if last_connect_error is not None:
                raise last_connect_error
            return super().handle_request(request)

        def _validated_targets(self, request):
            try:
                # 建连层只认显式代理：httpx.Client 传了显式 transport 后不再从
                # 环境变量建代理挂载（见 _guard_target），所以 trust_env=False；
                # 显式代理时守卫跳过域名主机的 DNS 层，IP 字面量照常校验。
                proxied = request_uses_proxy(
                    _guard_base_url(request.url),
                    explicit_proxy=self._explicit_proxy,
                    trust_env=False,
                )
                return resolve_connection_target(
                    _guard_base_url(request.url), proxied=proxied, **self._guard_kwargs
                )
            except RuntimeTargetRejected as exc:
                # fail-closed：零连接，报错沿用守卫的中性文案（不带内网地址）。
                raise module.ConnectError(str(exc)) from None

    GuardedHTTPTransport.__name__ = "GuardedHTTPTransport"
    GuardedHTTPTransport.__qualname__ = "GuardedHTTPTransport"
    return GuardedHTTPTransport


# OpenAI provider (1.x SDK compatible, using official openai library)
class OpenAIProvider(BaseProvider):
    """OpenAI API provider integration using official openai Python SDK (1.x)."""

    PROVIDER_KEY = "openai"

    def __init__(self, name: str, model: str, api_key: Optional[str] = None, **kwargs):
        # verify 只属本类传输层，BaseProvider 不认，先弹出再上交。
        _verify = kwargs.pop("verify", True)
        super().__init__(name, model, api_key, **kwargs)
        # Store proxy config. Resolve through ``_provider_env`` so a value written
        # in ``.env`` actually takes effect: ConfigManager loads .env into its own
        # store WITHOUT exporting to ``os.environ``, so reading only os.environ
        # here silently ignored OPENAI_BASE_URL / OPENAI_PROXY from ``.env``.
        # proxy-check: judged, never raw kwargs/env override of the
        # BaseProvider-judged value (list/javascript: rode through).
        self.proxy = (_pv.proxy_or_none(kwargs.get("proxy"))
                      or _pv.proxy_or_none(_provider_env("OPENAI_PROXY")))
        # provider-check-e: base_url 同 proxy 口径判定，绝不 raw 覆盖
        # BaseProvider 已判定值（凭据/javascript: URL 此前骑行）。
        self.base_url = (_pv.base_url_or_none(kwargs.get("base_url"))
                         or _pv.base_url_or_none(
                             _provider_env("OPENAI_BASE_URL")))
        # W3: 显式 CA 上下文（企业/沙箱代理 MITM 自定义 CA 经
        # SSL_CERT_FILE 注入时由调用方传入）；缺省 True 保持系统信任。
        # 垃圾 verify 读 True（绝不静默关校验、绝不骑行容器）。
        self._verify = _verify if isinstance(_verify, (bool, str)) \
            and _verify != "" else True
        # 复用同一个 SDK client：此前每次 ``_get_client()`` 都新建
        # openai.OpenAI + httpx.Client 且从不关闭，长跑会话会不断累积句柄。
        self._client = None
        self._client_lock = threading.Lock()
        # Track if using newer SDK version
        self.sdk_version = "1.x"
        self._capabilities = ProviderCapabilities(
            supports_streaming=True,
            supports_structured_output=True,
            supports_function_calling=True,
            supports_vision=True,
            supports_embeddings=True,
            max_context_tokens=128000 if "gpt-4" in self.model.lower() else 16384,
            max_output_tokens=4096,
            rate_limit_rpm=500,
            rate_limit_tpm=30000,
        )

    def _get_client(self):
        """Get (and reuse) the OpenAI client with proper configuration for 1.x SDK."""
        client = self._client
        if client is not None:
            return client
        with self._client_lock:
            if self._client is None:
                import openai
                import httpx

                # 关闭自动重定向：openai SDK 默认 follow_redirects=True，会把
                # "保存时是公网、运行时 302 到 169.254.169.254" 变成真实出站请求。
                # 这里让 3xx 以状态码形式返回，再由 _guard_upstream_error 转为
                # 中性拒绝文案。
                #
                # 建连层（G-10）：传输层强制使用守卫校验过的解析结果——已钉住
                # 直接采用，未钉住重新校验，拒绝即零连接；同时不再继承环境/
                # 系统代理（代理在它自己的进程里解析域名，线程钉住够不着，
                # DNS 漂移会穿透到代理的建连目标），与 Ollama 等单出口
                # trust_env=False 的既有行为对齐。SSL 上下文的 trust_env
                # 语义不变；显式配置的 OPENAI_PROXY 仍然生效。
                guarded_transport = _guarded_transport_cls(httpx)(
                    verify=self._verify,
                    trust_env=self._env_proxy_applies(),
                    # proxy-check-b: tampered self.proxy judged at
                    # use, never raw-mounted (Anthropic same口径).
                    proxy=_pv.proxy_or_none(self.proxy),
                    context="模型服务",
                    has_credential=bool(self.api_key),
                )
                http_client = httpx.Client(
                    follow_redirects=False,
                    timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                    transport=guarded_transport,
                )

                self._client = openai.OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url,
                    # Every other provider hands ``self.timeout`` to its
                    # transport; this one used to leave the SDK default (10 min)
                    # in place, so the declared 30s timeout was silently ignored.
                    timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                    http_client=http_client,
                    # 重试策略由 ``generate_with_retry`` 统一负责：SDK 自己再
                    # 重试 2 次会让"到底打了几次上游"对不上账，也会放大计费。
                    max_retries=0,
                )
            return self._client

    def _is_local_target(self) -> bool:
        """目标是否为本机/本局域网服务（决定代理绕过与错误文案）。"""
        return is_local_service_target(self.base_url)

    def _env_proxy_applies(self) -> bool:
        """httpx 是否应读取系统/环境代理。

        显式 proxy 配置永远优先；回环与本机地址一律绕过系统代理。
        """
        if _pv.proxy_or_none(self.proxy):
            return False
        return not self._is_local_target()

    @property
    def _client_trust_env(self) -> bool:
        return self._env_proxy_applies()

    def _guard_target(self) -> None:
        """每次真实请求前重新校验目标（防 DNS rebinding/私网端点）。

        ``proxied`` 取自本客户端真实的传输配置：显式 ``proxy``（``OPENAI_PROXY``）
        才走代理；环境代理不走（httpx.Client 传了显式 transport 后不再从环境
        变量建代理挂载，见 test_openai_provider_wires_guarded_transport_and_no_env_proxy），
        所以 ``trust_env=False``。
        """
        assert_safe_runtime_target(
            self.base_url,
            context="模型服务",
            has_credential=bool(self.api_key),
            proxied=request_uses_proxy(
                self.base_url, explicit_proxy=self.proxy, trust_env=False
            ),
        )

    def _guard_upstream_error(self, exc: BaseException) -> None:
        """把 SDK 的 HTTP 错误转成中性消息；非 HTTP 错误交给调用方原样抛出。"""
        _neutralize_http_error(
            exc,
            "模型服务",
            had_success=self._ever_succeeded,
            local_target=self._is_local_target(),
        )

    def close(self) -> None:
        """Close the cached OpenAI/httpx client (idempotent)."""
        self._close_cached_client()

    def _response_text(self, response: Any, label: str = "模型服务") -> str:
        """统一解析非流式响应，返回纯文本；空回复返回 ``""`` 由调用方判失败。

        覆盖：
        * ``content`` 为 ``str`` / ``None`` / **content parts list**；
        * 200 但响应体是 ``{"error": ...}``；
        * SDK 在某些 content-type 下直接返回原始 ``str``（HTML/纯文本/JSON）；
        * 空 ``choices`` / 缺 ``message``。
        """
        if isinstance(response, str):
            try:
                payload = json.loads(response)
            except (json.JSONDecodeError, ValueError) as exc:
                lowered = response.lower()
                if "<html" in lowered or "bad gateway" in lowered:
                    logger.info("%s returned HTML instead of JSON", label)
                _raise_invalid_response(label, exc)
            return self._response_text(payload, label)
        error_payload = _embedded_error(response)
        if error_payload:
            _raise_embedded_upstream_error(label, error_payload, status=200)
        return _extract_openai_payload_text(response)

    def _max_tokens_param(self, kwargs: dict) -> Optional[int]:
        """``max_tokens`` 的真实上限：显式配置 > 环境变量 > 不传（交给模型）。

        旧实现默认写死 1000，长回答会静默截断；这里不再用 1000 卡死：
        * 调用方显式传 ``max_tokens`` → 原样使用；
        * ``AI_PROVIDER_MAX_TOKENS`` → 全局可配置上限；
        * 都没有 → **省略该参数**，由模型/服务端按自身最大输出处理。
        """
        from src.common.limit_value import bounded_limit

        explicit = kwargs.get("max_tokens")
        if explicit is not None:
            # int(inf) raises OverflowError; bool/huge caps are
            # malformed, not a real ceiling. Bad explicit value
            # falls through to env/omit, as junk always did.
            value = bounded_limit(explicit, low=1, high=1_000_000)
            if value is not None:
                return value
        env = _provider_env("AI_PROVIDER_MAX_TOKENS")
        if env.strip():
            value = bounded_limit(env.strip(), low=1, high=1_000_000)
            if value is not None:
                return value
        return None

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response via OpenAI API (1.x SDK compatible)."""
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = self._max_tokens_param(kwargs)
        # Support new OpenAI SDK response_format for structured output
        response_format = kwargs.get("response_format")

        self._guard_target()
        try:
            client = self._get_client()
            create_params = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
            }
            cache_key = _prompt_cache_key(create_params["messages"], kwargs, self.base_url)
            if cache_key:
                create_params["prompt_cache_key"] = cache_key
            # S3-3：hard 档 + 推理模型时带 reasoning_effort，其余逐字不变。
            create_params.update(self._reasoning_wire(kwargs))
            if max_tokens is not None:
                create_params["max_tokens"] = max_tokens
            # Add response_format if specified (structured output support)
            if response_format:
                create_params["response_format"] = response_format

            response = client.chat.completions.create(**create_params)
            text = self._response_text(response)
            # 空回复不记用量：没有内容就没有可计费的产出，也不能让账本把
            # 一次失败记成一次成功调用。
            if text:
                usage = getattr(response, "usage", None)
                if usage is not None:
                    self._note_usage_obj(model, usage)
                finish = _openai_finish_reason(response)
                if finish in TRUNCATED_FINISH_REASONS:
                    raise ProviderTruncatedError("模型服务", finish, partial_text=text)
            # 空回复口径统一（R3 FI F5）：200 空内容与 Moonshot/DeepSeek
            # 一样抛 ProviderEmptyResponseError，不把空串记成成功。
            _require_nonempty_text(self.name, text)
            self._note_success()
            return text
        except ProviderHTTPError:
            raise
        except Exception as exc:
            if isinstance(exc, (json.JSONDecodeError, ValueError)):
                _raise_invalid_response("模型服务", exc)
            self._guard_upstream_error(exc)
            # Re-raise to let generate_with_retry handle it
            raise

    def chat(self, messages, **kwargs) -> str:
        """原生 chat completions：保留多轮角色，不再折叠成单段 prompt。

        ``provider=openai`` 同时承担"任意 OpenAI 兼容服务"（DeepSeek/Moonshot/
        vLLM/LM Studio/Ollama ``/v1``/自建网关）。走原生 messages 后，多轮上下文、
        系统提示与工具消息才不会被降级成一段纯文本。
        """
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = self._max_tokens_param(kwargs)
        self._guard_target()
        try:
            params = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }
            cache_key = _prompt_cache_key(messages, kwargs, self.base_url)
            if cache_key:
                params["prompt_cache_key"] = cache_key
            params.update(self._reasoning_wire(kwargs))
            if max_tokens is not None:
                params["max_tokens"] = max_tokens
            response = self._get_client().chat.completions.create(**params)
            text = self._response_text(response)
            _require_nonempty_text(self.name, text)
            usage = getattr(response, "usage", None)
            if usage is not None:
                self._note_usage_obj(model, usage)
            finish = _openai_finish_reason(response)
            if finish in TRUNCATED_FINISH_REASONS:
                # 内容真实但没说完：保留部分文本，同时明确标记 truncated。
                raise ProviderTruncatedError("模型服务", finish, partial_text=text)
            self._note_success()
            return text
        except ProviderHTTPError:
            raise
        except Exception as exc:
            if isinstance(exc, (json.JSONDecodeError, ValueError)):
                _raise_invalid_response("模型服务", exc)
            self._guard_upstream_error(exc)
            raise

    def _open_stream(self, *, params: dict):
        """建立并进入原始 SSE 流；``stream_options`` 不被支持时（400）退回。

        注意：``with_streaming_response.create`` 是惰性的，请求在
        ``__enter__`` 时才发出，所以 400 只能在这一步捕获。
        """
        client = self._get_client()
        create = client.chat.completions.with_streaming_response.create

        def _enter(include_usage: bool):
            stream_params = dict(params)
            stream_params["stream"] = True
            if include_usage:
                stream_params["stream_options"] = {"include_usage": True}
            cm = create(**stream_params)
            return cm, cm.__enter__()

        try:
            return _enter(True)
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status == 400:
                # 只有"不支持 stream_options"的 400 才值得退回；429/401 也
                # 吞掉重试会把额度耗尽/Key 吊销的真实原因再掩盖一次。
                logger.info("模型服务不支持 stream_options，退回普通流式")
                try:
                    return _enter(False)
                except Exception as retry_exc:
                    self._guard_upstream_error(retry_exc)
                    raise
            self._guard_upstream_error(exc)
            raise

    def chat_stream(self, messages, **kwargs):
        """按原始 SSE 行流式返回 OpenAI 兼容响应。

        为什么不用 ``for chunk in stream``：SDK 已经吞掉 ``[DONE]`` 与
        ``: keepalive``，导致"流被干净截断"看起来像正常结束，且持续心跳会
        让读超时永不触发。这里拿原始行自行解析：

        * 缺 ``[DONE]``（且无 ``finish_reason``）→ 判不完整；
        * ``: keepalive`` / ``event: ping`` 不重置空闲计时；
        * ``delta.content`` 为 content parts list → 统一取文本。
        """
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = self._max_tokens_param(kwargs)
        cancel_token = kwargs.get("cancel_token")
        self._guard_target()
        params = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        cache_key = _prompt_cache_key(messages, kwargs, self.base_url)
        if cache_key:
            params["prompt_cache_key"] = cache_key
        params.update(self._reasoning_wire(kwargs))
        if max_tokens is not None:
            params["max_tokens"] = max_tokens
        response_cm = None
        try:
            try:
                response_cm, response = self._open_stream(params=params)
            except Exception as exc:
                if isinstance(exc, ProviderHTTPError):
                    raise
                if isinstance(exc, (json.JSONDecodeError, ValueError)):
                    _raise_invalid_response("模型服务", exc)
                self._guard_upstream_error(exc)
                raise
            if cancel_token is not None and hasattr(response, "close"):
                cancel_token.bind_closer(response.close)
            yield from _iter_with_cancel(
                _iter_sse_text(
                    response.iter_lines(),
                    label="模型服务",
                    idle_timeout=self.timeout,
                    first_token_timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                    on_usage=lambda u: self._note_usage_obj(model, u),
                ),
                cancel_token,
            )
        finally:
            if response_cm is not None:
                try:
                    response_cm.__exit__(None, None, None)
                except Exception:  # noqa: BLE001 - 关闭不能掩盖真实结论
                    logger.debug("closing openai stream failed", exc_info=True)


def _anthropic_base_url(raw: Optional[str]) -> str:
    """把用户/预设填的 Anthropic 端点归一化成 SDK 期望的形式。

    anthropic SDK 的资源路径本身是 ``/v1/messages``，且 base_url 是**字符串拼接**
    （``base_url.raw_path + "v1/messages"``），不是 URL 解析。所以 ``.../v1``
    会被拼成 ``.../v1/v1/messages``，直接 404。

    这里统一剥掉尾部 ``/v1``：既救回已保存的旧配置（用户不必重新编辑），也不
    影响不带 ``/v1`` 的正确写法。拉取模型的 ``_request_target`` 走的是自己的
    兼容分支，不经过本函数，因此那边不会被改坏。
    """
    # provider-check-f: judged sole authority -- container crashed
    # .strip(), credential/query/javascript: rode into the SDK.
    return _pv.anthropic_base_url_or_empty(raw)


def _anthropic_system_blocks(
    system_text: str, static_prefix: str = ""
) -> Optional[list]:
    """把 system 文本切成 Anthropic content blocks 并在**静态前缀末尾**
    放唯一的 ``cache_control`` 断点（S3-5，评估 §2.1/§6 钉死位置）。

    只有调用方明确给出 ``static_prefix`` 且 system 文本确实以它开头时
    才打断点：静态段（基础系统提示 + 工具描述，实测约 3,729 est.
    tokens）单独成块带 ``ephemeral`` 断点，其后的画像/规矩/摘要等逐轮
    变化段另成一块、**不带**断点——动态段误标不仅命不中，还会按
    Anthropic 失效规则连带废掉 messages 段缓存。边界未知时返回
    ``None``，调用方回退普通字符串 system（不打断点、不误标）。
    """
    # provider-check-f: exact text only, container repr never
    # becomes a cache block.
    static = _pv.request_text_or_empty(static_prefix)
    system = _pv.request_text_or_empty(system_text)
    if not static or not system.startswith(static):
        return None
    blocks: list = [
        {
            "type": "text",
            "text": static,
            "cache_control": {"type": "ephemeral"},
        }
    ]
    remainder = system[len(static):]
    if remainder:
        blocks.append({"type": "text", "text": remainder})
    return blocks


# Anthropic provider (using official anthropic SDK)
class AnthropicProvider(BaseProvider):
    """Anthropic API provider integration using official anthropic SDK."""

    PROVIDER_KEY = "anthropic"

    def __init__(self, name: str, model: str, api_key: Optional[str] = None, **kwargs):
        super().__init__(name, model, api_key, **kwargs)
        self._capabilities = ProviderCapabilities(
            # 本类没有实现 chat_stream（只有 generate）：声明 True 会让上层
            # 以为有原生流式，实际是一次性整段返回。这里如实置 False，让上层
            # 走"非流式 + 进度提示"，而不是假装流式。
            supports_streaming=False,
            supports_structured_output=True,
            supports_function_calling=True,
            supports_vision=True,
            supports_embeddings=False,
            max_context_tokens=200000,
            max_output_tokens=8192,
            rate_limit_rpm=50,
            rate_limit_tpm=40000,
        )
        # Reuse one SDK client per provider instance; constructing a fresh
        # anthropic.Anthropic per request leaked its urllib3 pools' sockets in a
        # long-running gateway (same class of defect as OpenAIProvider).
        self._client = None
        self._client_lock = threading.Lock()

    def _get_client(self):
        # provider-check-f: a client we built is reused only while
        # the judged key/endpoint identity is unchanged; tampered
        # fields rebuild instead of riding the stale client.
        identity = (_pv.api_key_or_empty(self.api_key),
                    _anthropic_base_url(self.base_url),
                    _pv.proxy_or_none(self.proxy))
        client = self._client
        if client is not None and getattr(
                self, "_client_identity", identity) == identity:
            return client
        if client is not None:
            self.close()
        import anthropic

        # anthropic 1.x/2.x（本仓库 requirements 钉的 2.8.0）内部依赖 ``httpx2``，
        # ``__init__`` 会对 ``http_client`` 做类型校验；继续传 ``httpx.Client``
        # 会在建连前就 TypeError，表现为"0 个上游请求 + 3.5 秒后通用失败"。
        # 不能硬编码任一模块：0.x 生态仍用 httpx，1.x 用 httpx2。跟随 SDK 自己
        # 导入的那个模块最稳。
        try:
            from anthropic._base_client import httpx2 as _anthropic_http
        except ImportError:  # pragma: no cover - 兼容 anthropic 0.x
            import httpx as _anthropic_http

        with self._client_lock:
            if self._client is None:
                # provider-check-f: tampered key/timeout/proxy are
                # re-judged, never repr-ridden into the SDK client.
                api_key = _pv.api_key_or_empty(self.api_key)
                options = {
                    "api_key": api_key,
                    # 与 OpenAI 兼容路径同一条策略：不跟随重定向；建连经守卫
                    # 传输层强制使用已校验地址，且不继承环境/系统代理（代理
                    # 进程自行解析域名会让线程钉住失效）。SSL 上下文沿用
                    # trust_env=True 的既有语义；显式 proxy 真挂载。
                    "http_client": _anthropic_http.Client(
                        follow_redirects=False,
                        timeout=_pv.timeout_or_none(
                            self.first_token_timeout)
                        or DEFAULT_FIRST_TOKEN_TIMEOUT,
                        transport=_guarded_transport_cls(_anthropic_http)(
                            verify=True,
                            trust_env=True,
                            # proxy-check: explicit proxy was stored
                            # but silently ignored (direct connect).
                            proxy=_pv.proxy_or_none(self.proxy),
                            context="模型服务",
                            has_credential=bool(api_key),
                        ),
                    ),
                    # 重试由 generate_with_retry 统一管理，避免 SDK 偷偷放大。
                    "max_retries": 0,
                }
                base_url = _anthropic_base_url(self.base_url)
                if base_url:
                    options["base_url"] = base_url
                self._client = anthropic.Anthropic(**options)
                self._client_identity = identity
            return self._client

    def close(self) -> None:
        """Close the cached Anthropic SDK client (idempotent)."""
        self._close_cached_client()

    def _response_text(self, response: Any) -> str:
        """从 Anthropic ``content`` 中提取文本，只取 text 块。

        thinking / tool_use / image / server_tool_use 等非文本块
        即使带 ``text`` 字段也不进回复；判定归
        ``src.common.multimodal_value``。
        """
        error_payload = _embedded_error(response)
        if error_payload:
            _raise_embedded_upstream_error("Anthropic 服务", error_payload, status=200)
        content = response.get("content") if isinstance(response, dict) else getattr(
            response, "content", None
        )
        return _mmv.content_text(content)

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response via Anthropic API."""
        # provider-check-f: kwargs/tampered shapes judged, never
        # verbatim into the SDK body.
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        assert_safe_runtime_target(
            _pv.base_url_or_none(self.base_url),
            context="Anthropic 服务",
            has_credential=bool(_pv.api_key_or_empty(self.api_key)),
        )
        try:
            client = self._get_client()
            create_params: Dict[str, Any] = {
                "model": model,
                "max_tokens": _pv.max_tokens_or_default(
                    kwargs.get("max_tokens")),
                # temperature removed for compatibility - use system prompt instead
                "messages": [{"role": "user",
                              "content": _pv.request_text_or_empty(prompt)}],
            }
            # S3-3：hard 档带手动扩展思考。官方约束 budget_tokens 必须
            # 小于 max_tokens——默认 max_tokens=1000 会直接被上游拒绝，
            # 故带 thinking 时同步抬到 ANTHROPIC_THINKING_MIN_MAX_TOKENS
            # 下限（调用方显式给了更大值时尊重显式值）。
            reasoning = self._reasoning_wire(kwargs)
            if reasoning:
                from .reasoning_params import ANTHROPIC_THINKING_MIN_MAX_TOKENS

                create_params.update(reasoning)
                if int(create_params["max_tokens"]) < ANTHROPIC_THINKING_MIN_MAX_TOKENS:
                    create_params["max_tokens"] = ANTHROPIC_THINKING_MIN_MAX_TOKENS
            response = client.messages.create(**create_params)
            text = self._response_text(response)
            if text:
                usage = getattr(response, "usage", None)
                if usage is not None:
                    self._note_usage_obj(model, usage)
            # 空回复口径统一（R3 FI F5）：同 Moonshot/DeepSeek 抛
            # ProviderEmptyResponseError，不把空串记成成功。
            _require_nonempty_text(self.name, text)
            return text
        except ProviderHTTPError:
            raise
        except Exception as exc:
            _neutralize_http_error(exc, "Anthropic 服务")
            # Re-raise to let generate_with_retry handle it
            raise

    def chat(self, messages, **kwargs) -> str:
        """原生 Messages API 对话：system 独立成参数并打缓存断点。

        基类默认 ``chat`` 把 messages 折叠成一段 ``role: content`` 文本
        走 ``generate``——system 与历史混在一條 user 消息里，Anthropic
        的前缀缓存无从打断点。这里拆开：system 段经
        :func:`_anthropic_system_blocks` 在静态前缀末尾加断点（调用方
        传 ``static_system_prefix`` 指明边界，未传则不打断点）；其余
        user/assistant 消息原样透传。流式仍走基类降级（本类声明
        ``supports_streaming=False``）。
        """
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        assert_safe_runtime_target(
            _pv.base_url_or_none(self.base_url),
            context="Anthropic 服务",
            has_credential=bool(_pv.api_key_or_empty(self.api_key)),
        )
        system_parts: list = []
        api_messages: list = []
        for message in _pv.judged_chat_messages(
                messages, ("system", "user", "assistant"),
                allow_block_content=True):
            if message["role"] == "system":
                if type(message["content"]) is str:
                    system_parts.append(message["content"])
            else:
                api_messages.append(message)
        if not api_messages:
            api_messages = [{"role": "user", "content": ""}]
        try:
            client = self._get_client()
            create_params: Dict[str, Any] = {
                "model": model,
                "max_tokens": _pv.max_tokens_or_default(
                    kwargs.get("max_tokens")),
                "messages": api_messages,
            }
            system_text = "\n".join(part for part in system_parts if part)
            if system_text:
                blocks = _anthropic_system_blocks(
                    system_text,
                    _pv.request_text_or_empty(
                        kwargs.get("static_system_prefix")),
                )
                create_params["system"] = blocks if blocks is not None else system_text
            reasoning = self._reasoning_wire(kwargs)
            if reasoning:
                from .reasoning_params import ANTHROPIC_THINKING_MIN_MAX_TOKENS

                create_params.update(reasoning)
                if int(create_params["max_tokens"]) < ANTHROPIC_THINKING_MIN_MAX_TOKENS:
                    create_params["max_tokens"] = ANTHROPIC_THINKING_MIN_MAX_TOKENS
            response = client.messages.create(**create_params)
            text = self._response_text(response)
            _require_nonempty_text(self.name, text)
            usage = getattr(response, "usage", None)
            if usage is not None:
                self._note_usage_obj(model, usage)
            self._note_success()
            return text
        except ProviderHTTPError:
            raise
        except Exception as exc:
            _neutralize_http_error(exc, "Anthropic 服务")
            raise


# Google provider (Gemini)
class GoogleProvider(BaseProvider):
    """Google Gemini API provider integration."""

    PROVIDER_KEY = "google"

    def __init__(self, name: str, model: str, api_key: Optional[str] = None, **kwargs):
        super().__init__(name, model, api_key, **kwargs)
        self._capabilities = ProviderCapabilities(
            # 本类没有实现 chat_stream（只有 generate）。声明 True 会让上层以为
            # 有原生流式，实际由基类一次性整段返回；这里如实置 False，与
            # AnthropicProvider 保持同一口径。
            supports_streaming=False,
            supports_structured_output=True,
            supports_function_calling=True,
            supports_vision=True,
            supports_embeddings=True,
            max_context_tokens=1000000,
            max_output_tokens=8192,
            rate_limit_rpm=60,
            rate_limit_tpm=32000,
        )
        # 每次 generate 都新建 genai.Client 会持续泄漏连接/句柄且从不关闭；
        # 按 base_url 复用一个 client，close() 时统一释放。
        self._client = None
        self._client_base_url = ""
        self._client_lock = threading.Lock()

    def _get_client(self, base_url: str):
        from google import genai
        from google.genai import types

        # provider-check-f: judged endpoint/key at client build.
        base_url = _pv.base_url_or_none(base_url) or ""
        api_key = _pv.api_key_or_empty(self.api_key)

        with self._client_lock:
            if self._client is not None and self._client_base_url == base_url \
                    and getattr(self, "_client_api_key", api_key) == api_key:
                return self._client
            if self._client is not None:
                try:
                    self._client.close()
                except Exception:  # noqa: BLE001 - 关闭旧 client 不能影响新建
                    logger.debug("closing google client failed", exc_info=True)
            if base_url:
                self._client = genai.Client(
                    api_key=api_key,
                    http_options=types.HttpOptions(base_url=base_url),
                )
            else:
                self._client = genai.Client(api_key=api_key)
            self._client_base_url = base_url
            self._client_api_key = api_key
            return self._client

    def close(self) -> None:
        """Close the cached Gemini SDK client (idempotent)."""
        self._close_cached_client(
            reset=lambda: setattr(self, "_client_base_url", ""))

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response via Google Gemini API (``google-genai`` SDK)."""
        try:
            from google.genai import types as _types
            _types_probe = _types
        except ImportError as exc:  # pragma: no cover - environment guard
            raise RuntimeError(
                "GoogleProvider requires the 'google-genai' package "
                "(pip install 'google-genai'); the legacy "
                "'google-generativeai' SDK is not supported because it pins "
                "protobuf<6, which conflicts with the shipped protobuf 6.x."
            ) from exc

        # provider-check-f: container base_url crashed .strip()
        # before the guard; credential URL/model/prompt rode raw.
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        prompt = _pv.request_text_or_empty(prompt)
        base_url = (_pv.base_url_or_none(kwargs.get("base_url"))
                    or _pv.base_url_or_none(self.base_url) or "")
        if base_url:
            # 自定义 base_url（含本地兼容桩/代理）必须过同一条运行时目标校验。
            assert_safe_runtime_target(
                base_url, context="Gemini 服务",
                has_credential=bool(_pv.api_key_or_empty(self.api_key)),
            )
        try:
            client = self._get_client(base_url)
            # S3-3：hard 档把 thinking_config 翻译成 SDK 的 ThinkingConfig
            # （2.5 用 budget、3 用 level，映射在 reasoning_params 里分开）；
            # 非 hard / 不支持的模型不传 config，请求逐字不变。
            reasoning = self._reasoning_wire(kwargs)
            if reasoning:
                from google.genai import types as _genai_types

                spec = reasoning.get("thinking_config") or {}
                thinking_kwargs: Dict[str, Any] = {}
                if "thinking_budget" in spec:
                    thinking_kwargs["thinking_budget"] = spec["thinking_budget"]
                if "thinking_level" in spec:
                    level = spec["thinking_level"]
                    enum = getattr(_genai_types, "ThinkingLevel", None)
                    thinking_kwargs["thinking_level"] = (
                        getattr(enum, str(level), level) if enum is not None else level
                    )
                config = _genai_types.GenerateContentConfig(
                    thinking_config=_genai_types.ThinkingConfig(**thinking_kwargs)
                )
                response = client.models.generate_content(
                    model=model, contents=prompt, config=config
                )
            else:
                response = client.models.generate_content(model=model, contents=prompt)
            usage = getattr(response, "usage_metadata", None)
            if usage is not None:
                self._note_usage_obj(model, usage)
            # 空回复口径统一（R3 FI F5）：同 Moonshot/DeepSeek 抛
            # ProviderEmptyResponseError，不把空串记成成功。
            text = getattr(response, "text", None)
            return _require_nonempty_text(self.name, text)
        except ProviderHTTPError:
            raise
        except Exception as exc:
            # Gemini SDK 的错误（ClientError/ServerError）此前完全不分类：
            # 界面上只会得到"这次没有拿到回复"，用户不知道是 Key、额度还是
            # 模型名的问题。这里统一转成带状态码与中性文案的 ProviderHTTPError。
            _neutralize_http_error(exc, "Gemini 服务")
            raise


# Ollama provider (self-hosted)
class OllamaProvider(BaseProvider):
    """Ollama self-hosted model provider integration."""

    PROVIDER_KEY = "ollama"

    def __init__(self, name: str, model: str, api_key: Optional[str] = None, **kwargs):
        super().__init__(name, model, api_key, **kwargs)
        self._capabilities = ProviderCapabilities(
            supports_streaming=True,
            supports_structured_output=False,
            supports_function_calling=False,
            supports_vision=False,
            supports_embeddings=True,
            max_context_tokens=32768,
            max_output_tokens=4096,
            rate_limit_rpm=1000,
            rate_limit_tpm=100000,
        )

    def _judged_target(self, kwargs):
        """provider-check-f: judged (model, base_url) for all paths.

        Container/credential kwargs/env base_url and container
        model used to ride verbatim into the HTTP URL/body (the
        runtime guard rejected some, but only as a crash-shaped
        refusal); garbage now falls back judged instance -> env ->
        localhost default.
        """
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        base_url = (_pv.base_url_or_none(kwargs.get("base_url"))
                    or _pv.base_url_or_none(self.base_url)
                    or _pv.base_url_or_none(os.environ.get("OLLAMA_BASE_URL"))
                    or "http://localhost:11434")
        api_key = _pv.api_key_or_empty(self.api_key)
        assert_safe_runtime_target(
            base_url,
            context="Ollama 服务",
            allow_private_service=True,
            allow_loopback=True,
            proxied=False,
            has_credential=bool(api_key) and api_key != "[REDACTED]",
        )
        return model, base_url

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response via Ollama local API."""
        from src.common.http_client import http_request

        model, base_url = self._judged_target(kwargs)

        try:
            # Bypass any HTTP(S) proxy for the (usually localhost) Ollama
            # endpoint: trust_env=False forces a direct connection instead
            # of routing localhost through an unintended env proxy.
            response = http_request(
                "POST",
                f"{base_url}/api/generate",
                # S3-3：hard 档 + 思考模型时合并 think 字段，其余逐字不变。
                json={"model": model, "prompt": _pv.request_text_or_empty(prompt), "stream": False, **self._reasoning_wire(kwargs)},
                timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                trust_env=False,
                follow_redirects=False,
            )
            if response.status_code != 200:
                _raise_upstream_http(
                    "Ollama 服务", response, had_success=self._ever_succeeded
                )
            try:
                result = response.json()
            except ValueError as exc:
                _raise_invalid_response("Ollama 服务", exc)
            if not isinstance(result, dict):
                _raise_invalid_response("Ollama 服务")
            # Ollama 也会用 200 包 ``{"error": ...}``；旧实现把整个 dict
            # ``str(result)`` 当回复上屏。
            if result.get("error"):
                _raise_embedded_upstream_error(
                    "Ollama 服务", result.get("error"), status=200
                )
            text = _coerce_content_text(result.get("response"))
            if text:
                self._note_usage_obj(model, result)
            # 空回复口径统一（R3 FI F5）：同 Moonshot/DeepSeek 抛
            # ProviderEmptyResponseError，不把空串记成成功。
            _require_nonempty_text(self.name, text)
            self._note_success()
            return text
        except ProviderHTTPError:
            raise
        except Exception:
            # Re-raise to let generate_with_retry handle it
            raise

    def chat(self, messages, **kwargs) -> str:
        """Generate a reply via Ollama's native ``/api/chat`` endpoint.

        Uses the official chat interface (``messages`` array) which yields much
        higher multi-turn quality for chat models like qwen2.5 than the raw
        ``/api/generate`` completion path. Bypasses any HTTP(S) proxy for the
        (usually localhost) endpoint, same as ``generate``.
        """
        from src.common.http_client import http_request

        model, base_url = self._judged_target(kwargs)

        try:
            response = http_request(
                "POST",
                f"{base_url}/api/chat",
                json={"model": model, "messages": _pv.judged_chat_messages(messages, ("system", "user", "assistant", "tool")), "stream": False, **self._reasoning_wire(kwargs)},
                timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                trust_env=False,
                follow_redirects=False,
            )
            if response.status_code != 200:
                _raise_upstream_http(
                    "Ollama 服务", response, had_success=self._ever_succeeded
                )
            try:
                result = response.json()
            except ValueError as exc:
                _raise_invalid_response("Ollama 服务", exc)
            if not isinstance(result, dict):
                _raise_invalid_response("Ollama 服务")
            if result.get("error"):
                _raise_embedded_upstream_error(
                    "Ollama 服务", result.get("error"), status=200
                )
            message = result.get("message")
            text = _coerce_content_text(
                message.get("content") if isinstance(message, dict) else None
            )
            # 空回复必须显式失败：以前会返回 ""，上层记成 completed，
            # 界面只剩一个「…」。
            _require_nonempty_text(self.name, text)
            self._note_usage_obj(model, result)
            self._note_success()
            return text
        except ProviderHTTPError:
            raise
        except Exception:
            # Re-raise to let generate_with_retry handle it
            raise

    def chat_stream(self, messages, **kwargs):
        """Stream tokens via Ollama's native ``/api/chat`` (NDJSON, stream=True).

        Each response line is a JSON object whose ``message.content`` is the
        incremental token; the final frame has ``done: true``. ``done`` is the
        only proof of a normal end: a stream that stops early raises
        :class:`ProviderStreamIncompleteError` instead of looking complete.
        """
        from src.common.http_client import http_stream

        model, base_url = self._judged_target(kwargs)

        cancel_token = kwargs.get("cancel_token")
        response = http_stream(
            "POST",
            f"{base_url}/api/chat",
            json={"model": model, "messages": _pv.judged_chat_messages(messages, ("system", "user", "assistant", "tool")), "stream": True, **self._reasoning_wire(kwargs)},
            timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
            trust_env=False,
            follow_redirects=False,
        )
        try:
            if response.status_code != 200:
                _raise_upstream_http(
                    "Ollama 服务", response, had_success=self._ever_succeeded
                )
            if isinstance(cancel_token, TurnCancelToken):
                cancel_token.bind_closer(response.close)
            yield from _iter_with_cancel(
                _iter_ndjson_text(
                    _iter_raw_lines(response),
                    label="Ollama 服务",
                    idle_timeout=self.timeout,
                    first_token_timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                    on_usage=lambda u: self._note_usage_obj(model, u),
                ),
                cancel_token,
            )
        finally:
            # 流式连接在 response 关闭前一直占用；提前 break/消费者放弃
            # 生成器若不关，socket 会留到 GC（+200 handles/hour 旧缺陷）。
            # 单出口包装的 close() 同关响应与客户端，每条路径确定性归还。
            try:
                response.close()
            except Exception:  # noqa: BLE001 - closing must never mask a stream error
                pass


# OpenAI 兼容 chat/completions provider 唯一权威（backend-five22）：
# Moonshot/DeepSeek 此前逐字复制 _post/_payload_text/generate/chat/
# chat_stream，差异仅 label/env 名/默认 base/capabilities 数值，
# 由子类类属性绑定；公开类名与 PROVIDER_KEY 全保留。
class _OpenAIChatCompletionsMixin:
    # OpenAI 兼容 function calling 真面（host_model_stream C 面消费）；
    # 开关 JARVIS_OPENCLAW_MODEL_TOOLS 仍关，本声明不自行启用。
    supports_tool_calls = True
    _LABEL = ""
    _BASE_URL_ENV = ""
    _DEFAULT_BASE_URL = ""
    _CAPABILITIES: Dict[str, Any] = {}

    def __init__(self, name: str, model: str,
                 api_key: Optional[str] = None, **kwargs):
        super().__init__(name, model, api_key, **kwargs)
        self._capabilities = ProviderCapabilities(
            **_pv.capabilities_or_empty(self._CAPABILITIES))

    def _post(self, messages, *, stream: bool, **kwargs):
        """一次真实请求：``(model, response)``；非 200 已转成中性异常。"""
        import httpx

        from src.common.http_client import http_request, http_stream

        # provider-check-f: judged model/endpoint/key/label; the
        # env key name derives from this provider's own env prefix
        # (DeepSeek previously read MOONSHOT_API_KEY -- a credential
        # must never cross providers -- and the "[REDACTED]"
        # sentinel made the env fallback dead code).
        model = _pv.request_model_or_default(kwargs.get("model"), self.model)
        label = _pv.name_or_default(self._LABEL, "provider")
        env_name = self._BASE_URL_ENV if type(self._BASE_URL_ENV) is str else ""
        base_url = (_pv.base_url_or_none(kwargs.get("base_url"))
                    or _pv.base_url_or_none(self.base_url)
                    or _pv.base_url_or_none(os.environ.get(env_name))
                    or _pv.base_url_or_none(self._DEFAULT_BASE_URL) or "")
        api_key = _pv.api_key_or_empty(self.api_key)
        if api_key in ("", "[REDACTED]"):
            key_env = (env_name[: -len("_BASE_URL")] + "_API_KEY"
                       if env_name.endswith("_BASE_URL") else "")
            api_key = _pv.api_key_or_empty(
                os.environ.get(key_env)) if key_env else ""
        headers = ({"Authorization": f"Bearer {api_key}"}
                   if api_key and api_key != "[REDACTED]" else {})
        assert_safe_runtime_target(
            base_url,
            context=f"{label} 服务",
            has_credential=bool(headers),
            # 下方 httpx 单出口 trust_env=False：直连。
            proxied=False,
        )
        tools_wire = (_tools_wire(kwargs.get("tools"))
                      if type(kwargs.get("tools")) in (list, tuple) else [])
        try:
            _send = http_stream if stream else http_request
            response = _send(
                "POST",
                f"{base_url}/chat/completions",
                # S3-3：hard 档合并深度参数，其余逐字不变。
                json={"model": model, "messages": _messages_wire(messages),
                      "stream": stream, **self._reasoning_wire(kwargs),
                      **({"tools": tools_wire, "tool_choice": "auto"}
                         if tools_wire else {})},
                headers=headers,
                timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                trust_env=False,
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            logger.warning("%s request failed: %s", label, type(exc).__name__)
            raise _requests_exception_error(f"{label} ", exc) from exc
        if response.status_code != 200:
            try:
                _raise_upstream_http(label, response, had_success=self._ever_succeeded)
            finally:
                response.close()
        return model, response

    def _payload_text(self, result: Any) -> str:
        if not isinstance(result, dict):
            _raise_invalid_response(_pv.name_or_default(self._LABEL, "provider"))
        if result.get("error"):
            _raise_embedded_upstream_error(
                _pv.name_or_default(self._LABEL, "provider"),
                result.get("error"), status=200
            )
        return _extract_openai_payload_text(result)

    def generate(self, prompt: str, **kwargs) -> str:
        """Generate response via the chat/completions API."""
        return self.chat([{"role": "user",
                           "content": _pv.request_text_or_empty(prompt)}],
                         **kwargs)

    def chat(self, messages, **kwargs) -> str:
        """messages 接口（非流式）。"""
        model, response = self._post(messages, stream=False, **kwargs)
        try:
            result = response.json()
        except ValueError as exc:
            _raise_invalid_response(_pv.name_or_default(self._LABEL, "provider"), exc)
        finally:
            response.close()
        text = self._payload_text(result)
        _require_nonempty_text(self.name, text)
        usage = result.get("usage") or {}
        self._note_usage_obj(model, usage)
        self._note_success()
        return text

    def chat_stream(self, messages, **kwargs):
        """真实 SSE 流式；缺 ``[DONE]``/坏帧/连接中断按"不完整"处理。"""
        cancel_token = kwargs.get("cancel_token")
        model, response = self._post(messages, stream=True, **kwargs)
        try:
            if isinstance(cancel_token, TurnCancelToken):
                cancel_token.bind_closer(response.close)
            yield from _iter_with_cancel(
                _iter_sse_text(
                    _iter_raw_lines(response),
                    label=f"{_pv.name_or_default(self._LABEL, 'provider')} 服务",
                    idle_timeout=_pv.timeout_or_none(self.timeout)
                    or DEFAULT_GENERATION_TIMEOUT,
                    first_token_timeout=_pv.timeout_or_none(self.first_token_timeout) or DEFAULT_FIRST_TOKEN_TIMEOUT,
                    on_usage=lambda u: self._note_usage_obj(model, u),
                    collect_tool_calls=type(kwargs.get("tools")) in (list, tuple) and bool(kwargs.get("tools")),
                ),
                cancel_token,
            )
        finally:
            response.close()


# Moonshot provider
class MoonshotProvider(_OpenAIChatCompletionsMixin, BaseProvider):
    """Moonshot AI provider integration."""

    PROVIDER_KEY = "moonshot"
    _LABEL = "Moonshot"
    _BASE_URL_ENV = "MOONSHOT_BASE_URL"
    _DEFAULT_BASE_URL = "https://api.moonshot.ai/v1"
    _CAPABILITIES = {
        "supports_streaming": True,
        "supports_structured_output": False,
        "supports_function_calling": True,
        "supports_vision": False,
        "supports_embeddings": False,
        "max_context_tokens": 32768,
        "max_output_tokens": 4096,
        "rate_limit_rpm": 60,
        "rate_limit_tpm": 40000,
    }


# DeepSeek provider
class DeepSeekProvider(_OpenAIChatCompletionsMixin, BaseProvider):
    """DeepSeek API provider integration."""

    PROVIDER_KEY = "deepseek"
    _LABEL = "DeepSeek"
    _BASE_URL_ENV = "DEEPSEEK_BASE_URL"
    _DEFAULT_BASE_URL = "https://api.deepseek.com/v1"
    _CAPABILITIES = {
        "supports_streaming": True,
        "supports_structured_output": False,
        "supports_function_calling": True,
        "supports_vision": False,
        "supports_embeddings": False,
        "max_context_tokens": 65536,
        "max_output_tokens": 8192,
        "rate_limit_rpm": 60,
        "rate_limit_tpm": 40000,
    }


# AutoGen integrator
class AutoGenIntegrator:
    """Integration layer for AutoGen framework."""

    def __init__(self, provider: BaseProvider):
        # provider-check-e: 垃圾 provider 不接入（此前 dict 照收、
        # generate 时 AttributeError 崩或骑行）。
        if not isinstance(provider, BaseProvider):
            raise TypeError("integrator expects a BaseProvider instance")
        self.provider = provider

    def create_agent(self, name: str, system_prompt: str) -> Dict[str, Any]:
        """Create an AutoGen-compatible agent configuration.

        The provider api_key never rides the returned config.
        """
        from src.common.dispatch_value import judged_dispatch_text

        return {
            "name": judged_dispatch_text(name, 200),
            "system_prompt": judged_dispatch_text(system_prompt, 32000),
            "model": judged_dispatch_text(
                getattr(self.provider, "model", ""), 200),
            "provider": judged_dispatch_text(
                getattr(self.provider, "name", ""), 200),
        }

    def generate_response(self, messages: list, **kwargs) -> str:
        """Generate response using provider through AutoGen pipeline."""
        from src.common.dispatch_value import (
            clean_dispatch_kwargs, dispatch_last_message)

        return self.provider.generate(
            dispatch_last_message(messages),
            **clean_dispatch_kwargs(kwargs))


# AG2 integrator
class AG2Integrator:
    """Integration layer for AG2 (Autogen 2.0) framework."""

    def __init__(self, provider: BaseProvider):
        if not isinstance(provider, BaseProvider):
            raise TypeError("integrator expects a BaseProvider instance")
        self.provider = provider

    def create_agent_profile(self, name: str, instructions: str) -> Dict[str, Any]:
        """Create an AG2 agent profile (judged text, cleaned caps)."""
        from src.common.dispatch_value import (
            clean_dispatch_kwargs, judged_dispatch_text)

        caps = self.provider.get_capabilities()
        return {
            "name": judged_dispatch_text(name, 200),
            "instructions": judged_dispatch_text(instructions, 32000),
            "model": judged_dispatch_text(
                getattr(self.provider, "model", ""), 200),
            "provider": judged_dispatch_text(
                getattr(self.provider, "name", ""), 200),
            "capabilities": clean_dispatch_kwargs(caps),
        }

    def dispatch_task(self, agent_name: str, task: str, **kwargs) -> str:
        """Dispatch a task to an AG2 agent (judged prompt/kwargs)."""
        from src.common.dispatch_value import (
            clean_dispatch_kwargs, judged_dispatch_text)

        agent = judged_dispatch_text(agent_name, 200) or "default"
        return self.provider.generate(
            f"Agent {agent} executing task: "
            f"{judged_dispatch_text(task, 32000)}",
            **clean_dispatch_kwargs(kwargs)
        )


#: 会被视为"非真实"的 provider 类型取值。
#:
#: 这不是一张"低质量 provider"名单，而是"接上去也不会产生真实模型调用"的名单。
#: 抽成模块级常量，是因为这个判断此前在两处各写了一遍（这里，以及
#: ``roster_payload`` 的逐项标记），而两处独立实现的同一 judgement 必然各自演化
#: —— 那时名册说mock、``/v1/health`` 说 real，界面该信谁就没有答案了。
NON_REAL_PROVIDER_TYPES: frozenset = frozenset({"mock", "", "none"})


def _judged_factory_table(table: Any, base: type) -> Dict[str, type]:
    """Read-judged factory registry snapshot (provider-check-e).

    The public dicts can be tampered (``_providers["x"] = dict`` read
    as a *real* provider and created garbage; a non-string key crashed
    ``sorted()`` in status).  Only exact judged tokens mapping to a
    real subclass of ``base`` count; bad rows are skipped, never
    rewritten or deleted.
    """
    out: Dict[str, type] = {}
    if type(table) is not dict:
        return out
    for key in list(dict.keys(table))[:_pv.MAX_REGISTRY]:
        token = _pv.provider_type_or_none(key)
        if token is None or token != key:
            continue
        cls = dict.get(table, key)
        if isinstance(cls, type) and issubclass(cls, base):
            out[token] = cls
    return out


def provider_mode_for(provider_type: Optional[str]) -> str:
    """某个 provider 类型的诚实性模式：``"mock"``（编造结果）或 ``"real"``。

    这是全仓**唯一**裁决"这个 provider 类型是不是假的"的地方。它是纯函数 ——
    只看传入的类型串，不读环境、不构造实例 —— 所以任何调用方（名册逐项标记、
    ``ai_provider_status``、将来的校验脚本）都能得到同一个答案，且不需要临时改动
    任何全局状态。

    Args:
        provider_type: provider 类型串；``None`` / 空串按"未配置"处理，而未配置的
            默认就是 ``mock``（安全默认：宁可说这是假的，也不要让人以为接了真模型）。
    """
    # 未知类型绝不读 real（vocabulary-check）：拼错/存量垃圾类型
    # 此前因"不在 mock 名单"被判真模型，污染已验证标记与诚实面。
    # 只有已注册且非 mock 的类型才是 real，其余一律 mock 安全默认。
    # provider-check-e: exact token + judged registry (evil subclass
    # hooks never run; tampered non-provider class never reads real).
    token = _pv.provider_type_or_none(provider_type)
    if token is None or token in NON_REAL_PROVIDER_TYPES:
        return "mock"
    factory = globals().get("ProviderFactory")
    registered = _judged_factory_table(
        getattr(factory, "_providers", None), BaseProvider)
    return "real" if token in registered else "mock"


def ai_provider_status() -> Dict[str, Any]:
    """Honest, real-time view of the configured AI provider mode.

    The default is ``mock`` (a safe development default -- no network, no fake
    key). Anything other than ``mock`` is a REAL provider. We also surface
    whether the execution kernel's *simulated* capability path is opted in
    (``JARVIS_ALLOW_SIMULATED_EXECUTION=1``), so a reader can tell at a glance
    whether outcomes are real executions or explicitly-requested simulations.
    Never silently pretends a simulation is real.
    """
    # B23 env 兜底真清：env 只作一次性迁移源，运行期只认注册表。
    ptype = "mock"
    source = "none"
    cfg = _registry_config()
    if cfg is not None:
        _raw_type = cfg.get("provider") if type(cfg) is dict else None
        # provider-check-e: garbage/secret config type never echoes
        # into status/error; judged token only, else empty.
        ptype = _pv.provider_type_or_none(_raw_type) or ""
        source = "model_config"
    # flag-check: switch judgement sole authority env_flag.
    from src.common.env_parse import env_flag
    simulated = env_flag(
        "JARVIS_ALLOW_SIMULATED_EXECUTION", default=False)
    # 非法类型如实标记为 invalid：旧实现会在此处因 provider_mode_for() 只判断
    # "是否 mock" 而把写错的类型显示成 real，而真正调用时又悄悄降级 —— 两端
    # 都不诚实。现在调用处直接抛错，状态面同步反映 invalid。
    registered = _judged_factory_table(
        ProviderFactory._providers, BaseProvider)
    if ptype not in registered:
        return {
            "type": ptype,
            "mode": "invalid",
            "simulated": simulated,
            "source": source,
            "error": (
                "Invalid provider type; supported: "
                f"{', '.join(sorted(registered))}"
            ),
        }
    mode = provider_mode_for(ptype)
    return {"type": ptype, "mode": mode, "simulated": simulated, "source": source}


# Provider factory and registry
class ProviderFactory:
    """Factory class for creating provider instances."""

    _providers: Dict[str, type] = {
        ProviderType.MOCK: MockProvider,
        ProviderType.OPENAI: OpenAIProvider,
        ProviderType.ANTHROPIC: AnthropicProvider,
        ProviderType.GOOGLE: GoogleProvider,
        ProviderType.OLLAMA: OllamaProvider,
        ProviderType.MOONSHOT: MoonshotProvider,
        ProviderType.DEEPSEEK: DeepSeekProvider,
    }

    _integrators: Dict[str, type] = {
        Framework.AUTOgen: AutoGenIntegrator,
        Framework.AG2: AG2Integrator,
    }

    @classmethod
    def register_provider(cls, name: str, provider_class: type) -> None:
        """Register (or replace) a provider implementation.

        The mapping below is the **built-in defaults**, not a closed set: a new
        vendor or an internal OpenAI-compatible subclass can be wired in without
        editing this module, and the existing 7 keep working unchanged.

        Replacement is deliberate -- a deployment may shadow a built-in -- but
        the replacement must still be a ``BaseProvider`` subclass, otherwise the
        mistake only surfaces at the first ``generate()`` call on a live request.
        """
        # provider-check-e: exact judged token only (huge/control/
        # evil-subclass names never register or echo); registry capped.
        token = _pv.provider_type_or_none(name)
        if token is None:
            raise ValueError("provider name must be a judged type token")
        if not isinstance(provider_class, type) or not issubclass(provider_class, BaseProvider):
            raise TypeError(
                "provider class must subclass BaseProvider")
        if token not in cls._providers \
                and len(cls._providers) >= _pv.MAX_REGISTRY:
            raise ValueError("provider registry is full")
        cls._providers[token] = provider_class

    # Options every built-in provider constructor accepts (directly or
    # via **kwargs forwarding); a custom subclass may add its own
    # explicit parameters.  Anything else is refused neutrally --
    # the kwarg name itself never echoes (it can be a secret).
    _KNOWN_OPTIONS = frozenset({
        "name", "model", "api_key", "timeout", "max_retries",
        "retry_base_delay", "base_url", "first_token_timeout",
        "proxy", "notice", "verify",
    })

    @classmethod
    def create_provider(cls, provider_type: str = None, **kwargs) -> BaseProvider:
        """Create a provider instance by type."""
        if provider_type is None:
            provider_type = ProviderType.MOCK
        token = _pv.provider_type_or_none(provider_type)
        registered = _judged_factory_table(cls._providers, BaseProvider)
        provider_class = registered.get(token) if token else None
        if not provider_class:
            shown = f"{token!r} " if token else ""
            raise ValueError(
                f"Unknown provider type: {shown}; supported: "
                f"{', '.join(sorted(registered))}"
            )
        import inspect

        allowed = set(cls._KNOWN_OPTIONS)
        try:
            params = inspect.signature(provider_class.__init__).parameters
        except (TypeError, ValueError):
            params = {}
        allowed.update(
            key for key in params
            if _pv.provider_type_or_none(key) is not None)
        if any(key not in allowed for key in kwargs):
            raise ValueError("unknown provider option")
        return provider_class(**kwargs)

    @classmethod
    def create_integrator(cls, framework: str, provider: BaseProvider) -> Any:
        """Create an integrator for the specified framework."""
        token = _pv.provider_type_or_none(framework)
        registered = _judged_factory_table(
            cls._integrators, (AutoGenIntegrator, AG2Integrator))
        integrator_class = registered.get(token) if token else None
        if not integrator_class:
            raise ValueError("Unknown framework")
        if not isinstance(provider, BaseProvider):
            raise TypeError("integrator expects a BaseProvider instance")
        return integrator_class(provider)

    @classmethod
    def get_supported_providers(cls) -> list:
        """Return list of supported provider types."""
        return list(_judged_factory_table(
            cls._providers, BaseProvider).keys())

    @classmethod
    def get_supported_frameworks(cls) -> list:
        """Return list of supported external frameworks."""
        return list(_judged_factory_table(
            cls._integrators, (AutoGenIntegrator, AG2Integrator)).keys())


# Global provider instance
_provider_instance: BaseProvider = None
#: env 兜底实例的缓存键（模型配置指纹 + env 组成）。配置一变键就变，实例自动重建。
#: ``set_provider()`` 显式注入的实例：优先返回，且不被配置变更清掉。
_provider_explicit: bool = False
_provider_cache_lock = threading.RLock()

#: 每个 provider 认可的密钥环境变量别名（与名册 ``PROVIDER_KEY_ENVS`` 同源）。
#: ``AI_PROVIDER_KEY`` 是通用兜底，优先级最高；别名只在通用键缺失时才读，
#: 因此既有部署（只写 AI_PROVIDER_KEY）行为不变。
PROVIDER_KEY_ALIASES: Dict[str, tuple] = {
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "google": ("GOOGLE_API_KEY",),
    "moonshot": ("MOONSHOT_API_KEY",),
    "deepseek": ("DEEPSEEK_API_KEY",),
    "ollama": (),
    "mock": (),
}


class AIProviderConfigError(RuntimeError):
    """provider 配置错误（如 ``AI_PROVIDER_TYPE`` 写错）。

    为什么不在运行期静默降级 mock：静默降级会让界面/健康检查显示"已接入真实
    模型"，而实际每次对话都由 mock 编造结果 —— 这正是本项目反复要消除的
    "假的绿"。配置错误必须显式暴露（启动 warning + 调用处异常 + 健康检查
    标记 invalid），让人立即修正环境变量。
    """


def _provider_env(key: str, default: str = "") -> str:
    """Resolve a provider env var: ``os.environ`` first, then ``.env`` file.

    ``ConfigManager`` loads ``.env`` into its own config store (without exporting
    to ``os.environ``), so reading only ``os.environ`` here silently ignored any
    ``AI_PROVIDER_*`` values written in ``.env``. Priority:
    ``os.environ`` > ``.env``（经 ConfigManager，键保留原样大小写）> default。
    """
    # provider-check-e: garbage key/default/config value never
    # crashes or repr-rides; exact text only.
    fallback = default if type(default) is str else ""
    if type(key) is not str or not key or len(key) > 256:
        return fallback
    val = os.environ.get(key)
    if val:
        return val
    try:
        from ..config_manager import get as _cfg_get

        val = _cfg_get(key)
        if type(val) is str and val:
            return val
    except Exception:
        # ConfigManager 不可用时静默回退默认值（保持 provider 可用性优先）。
        pass
    return fallback


def invalidate_provider_cache() -> None:
    """模型配置写入成功后调用：清掉非显式注入的缓存实例。

    显式注入的实例（``set_provider``）保持不变；注册表路径每次
    即时构造，这里主要清掉未配置时缓存的 mock 实例。
    """
    global _provider_instance
    with _provider_cache_lock:
        if not _provider_explicit:
            _provider_instance = None


def _migrate_env_once() -> None:
    """env 一次性迁移触发（B23）：旧 AI_PROVIDER_* 只经此路进注册表。

    迁移标记保证只迁一次；用户删掉迁移记录后 env Key 不复活。
    迁移被开关跳过/失败时如实无模型，绝不运行时直读 env 凭证。
    """
    try:
        from .model_config import env_model_configured, migrate_env_config_to_store
        if env_model_configured():
            migrate_env_config_to_store()
    except Exception as exc:  # noqa: BLE001 - 迁移失败不阻断调用
        logger.warning("env model migration trigger failed (%s)",
                       type(exc).__name__)


@observe("provider.get_provider")
def get_provider() -> BaseProvider:
    """全局 provider：显式注入 > 模型注册表 > 诚实 mock。

    B23 env 兜底真清（2026-12-21）：``AI_PROVIDER_*`` 不再是运行期
    凭证/选型来源，只作一次性迁移源——注册表为空且 env 已配置时
    先迁入注册表再按注册表构造；迁移被跳过、记录已被用户删除或
    env 未配置时返回 MockProvider（未配置提示，不编造、不拿 env
    Key 顶上）。
    """
    global _provider_instance
    # provider-check-e: tampered explicit global (dict/garbage) is
    # never returned as the provider.
    if _provider_explicit is True and isinstance(
            _provider_instance, BaseProvider):
        return _provider_instance
    cfg = _registry_config()
    if cfg is None:
        _migrate_env_once()
        cfg = _registry_config()
    if cfg is not None:
        return provider_from_config(cfg)
    with _provider_cache_lock:
        if not isinstance(_provider_instance, BaseProvider) \
                or _provider_explicit is True:
            _provider_instance = ProviderFactory.create_provider(
                ProviderType.MOCK, name="jarvis-assistant",
                model="mock-model", api_key="[REDACTED]")
            if not demo_mode_enabled():
                logger.warning(
                    "no real model configured (model registry empty); "
                    "chat will return the model-not-configured notice "
                    "instead of a generated reply -- configure a model "
                    "key in model management")
        return _provider_instance


def provider_from_config(cfg: Dict[str, Any]) -> BaseProvider:
    """按模型配置中心的一条记录即时构造 provider（不缓存、不依赖单例）。

    ``cfg`` 来自 ``ModelConfigStore.resolve()``，其中 ``api_key`` 已由存储层解密。
    该函数**不打印**密钥；异常信息也不包含密钥。
    """
    # provider-check-e: exact dict only (evil subclass get hooks
    # never run); unknown type never echoes raw.
    if type(cfg) is not dict:
        raise ValueError("provider config must be a mapping")
    provider_type = _pv.provider_type_or_none(cfg.get("provider")) or ""
    if provider_type not in _judged_factory_table(
            ProviderFactory._providers, BaseProvider):
        raise ValueError("Unknown provider type")
    kwargs: Dict[str, Any] = {
        "name": _pv.name_or_default(cfg.get("name"), "jarvis-assistant"),
        "model": _pv.model_or_default(cfg.get("model")),
        "api_key": _pv.api_key_or_empty(cfg.get("api_key")) or "[REDACTED]",
    }
    base_url = _pv.base_url_or_none(cfg.get("base_url"))
    if base_url:
        kwargs["base_url"] = base_url
    # 显式配置必须原样生效：验收脚本用 2 秒超时验证"超时轮不入账"，
    # 静默抬高会让该轮变成"慢成功"。旧 30 秒默认值由存储层一次性迁移。
    # 垃圾超时读未配置（默认），不崩、不 NaN 骑行。
    configured = _pv.timeout_or_none(cfg.get("timeout"))
    if configured is not None:
        kwargs["timeout"] = configured
    provider = ProviderFactory.create_provider(provider_type, **kwargs)
    provider.timeout_source = "registry" if "timeout" in kwargs else "default"
    # 只作为**运行期归属标记**：供网关写"谁用了谁的 Key"的审计，不参与请求。
    provider.model_config_id = _pv.credential_ref_or_none(cfg.get("id")) or ""
    provider.owner_principal = _pv.name_or_default(
        cfg.get("owner_principal"), "")
    return provider


def resolve_provider(
    model_id: Optional[str] = None,
    *,
    visible_to: Optional[Sequence[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[Sequence[str]] = None,
) -> BaseProvider:
    """按模型注册表解析 provider（B23：无 env 兜底）。

    每次调用重新读取配置即时构造（保存后立即生效）。注册表为空
    且 env 已配置时先一次性迁移再解析。``visible_to`` 给定后：
    指向他人 Key 抛 403；成员（``allow_unowned=False``）无可见
    模型抛 409，绝不拿机器级 env Key 顶上；根视角空注册表返回
    诚实 mock（未配置提示）。
    """
    # provider-check-e: boundary judged -- container model_id never
    # reaches the store, "false" never allows unowned, a bare-string
    # principal set is ONE principal (principal_names authority).
    if model_id is not None:
        model_id = _pv.model_id_or_none(model_id)
        if model_id is None:
            raise ValueError("model_id must be judged text")
    from src.common.principal_names import principals_or_empty

    if visible_to is not None:
        visible_to = sorted(principals_or_empty(visible_to))
    if allow_owners is not None:
        allow_owners = sorted(principals_or_empty(allow_owners))
    allow_unowned = allow_unowned is True
    cfg = _registry_config(
        model_id, visible_to=visible_to, allow_unowned=allow_unowned,
        allow_owners=allow_owners)
    if cfg is None and model_id is None:
        _migrate_env_once()
        cfg = _registry_config(
            None, visible_to=visible_to, allow_unowned=allow_unowned,
            allow_owners=allow_owners)
    if cfg is not None:
        return provider_from_config(cfg)
    if visible_to is not None and (not allow_unowned
                                   or _has_enabled_models()):
        raise _no_visible_model_error()
    return get_provider()


def _has_enabled_models() -> bool:
    """配置中心里是否存在任何启用的模型（区分"空库"与"全不可见"）。"""
    try:
        from .model_config import get_model_config_store

        return bool(get_model_config_store().list_models())
    except Exception:  # noqa: BLE001
        return False


def _no_visible_model_error():
    from .model_config import ModelConfigError

    return ModelConfigError(
        409,
        "当前工作区暂未配置可用模型，请先添加自己的模型",
        code="ACCOUNT_KEY_NOT_CONFIGURED",
    )


def _registry_config(
    model_id: Optional[str] = None,
    *,
    visible_to: Optional[Sequence[str]] = None,
    allow_unowned: bool = False,
    allow_owners: Optional[Sequence[str]] = None,
) -> Optional[Dict[str, Any]]:
    """读取模型配置中心；任何存储异常都回退到 ``.env``（并记 warning）。

    回退而不是抛出的理由：模型配置中心是**新增**能力，它的故障不应让原本可用的
    ``.env`` 部署整体瘫痪。异常本身仍然可见（日志），不会被静默吞掉。

    唯一例外是权限类 ``ModelConfigError``：它必须原样上抛，不能被"回退"吞掉。
    """
    # provider-check-e: import failure must fall back, not mask as
    # UnboundLocalError (except clause referenced the failed import).
    try:
        from .model_config import ModelConfigError, get_model_config_store
    except Exception as exc:
        logger.warning(
            "model config store unavailable (%s); falling back to .env",
            type(exc).__name__,
        )
        return None
    try:
        return get_model_config_store().resolve(
            model_id,
            visible_to=visible_to,
            allow_unowned=allow_unowned,
            allow_owners=allow_owners,
        )
    except ModelConfigError:
        raise
    except Exception as exc:  # pragma: no cover - 存储故障
        logger.warning(
            "model config store unavailable (%s); falling back to .env",
            type(exc).__name__,
        )
        return None


def set_provider(provider: BaseProvider) -> None:
    """Set the global provider instance explicitly."""
    if not isinstance(provider, BaseProvider):
        raise TypeError("set_provider expects a BaseProvider instance")
    global _provider_instance, _provider_explicit
    with _provider_cache_lock:
        _provider_instance = provider
        _provider_explicit = True


def reset_provider() -> None:
    """Reset the global provider instance."""
    global _provider_instance, _provider_explicit
    with _provider_cache_lock:
        _provider_instance = None
        _provider_explicit = False

# Structured output utility functions


def apply_structured_output(provider_name: str, schema: dict, response_text: str) -> dict:
    """Apply structured output validation to LLM response text.

    Shape judgement is the sole authority in
    ``src.common.validator_value`` (validator-check 20261226):
    strict JSON (NaN/Infinity refused), parsed payload must be an
    object, schema properties must be judged dicts with known
    types, and bool is never integer/number.  A payload that does
    not validate returns the documented ``raw_response``/``error``
    dict -- never a fake validated result, never a crash on
    garbage provider/schema/text shapes.
    """
    raw = _vv.raw_response_or_empty(response_text)
    provider = _vv.required_text_or_none(provider_name)
    judged_schema = _vv.schema_judged_or_none(schema)
    properties = None if judged_schema is None else judged_schema[0]
    if provider is None or properties is None:
        return {"raw_response": raw,
                "error": "invalid provider or schema shape"}
    parsed = _vv.parse_json_object(response_text)
    if parsed is None:
        return {"raw_response": raw,
                "error": "response is not a strict JSON object"}
    if not judged_schema[1] and any(
            key not in properties for key in parsed):
        return {"raw_response": raw,
                "error": "additional properties not allowed"}
    for prop_name, prop_schema in properties.items():
        if prop_name not in parsed:
            return {"raw_response": raw,
                    "error": f"Missing required field: {prop_name}"}
        if not _vv.value_matches_json_type(
                parsed[prop_name], prop_schema.get("type")):
            return {"raw_response": raw,
                    "error": f"Field {prop_name} should be "
                             f"{prop_schema.get('type')}"}
    return parsed

# Convenience functions for external framework usage


def with_autogen(func):
    """Decorator to wrap functions for AutoGen integration."""
    def wrapper(*args, **kwargs):
        provider = get_provider()
        integrator = ProviderFactory.create_integrator(Framework.AUTOgen, provider)
        messages = kwargs.pop("messages", [])
        return integrator.generate_response(messages, **kwargs)
    return wrapper


def with_ag2(func):
    """Decorator to wrap functions for AG2 integration."""
    def wrapper(*args, **kwargs):
        provider = get_provider()
        integrator = ProviderFactory.create_integrator(Framework.AG2, provider)
        agent = kwargs.pop("agent", "default")
        task = kwargs.pop("task", "")
        return integrator.dispatch_task(agent, task, **kwargs)
    return wrapper
