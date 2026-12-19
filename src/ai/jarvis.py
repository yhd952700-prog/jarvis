"""贾维斯 主控 — 可对话的 AI OS 入口。

把「用户输入 → 权限检查 → 记忆召回 → 上下文构建 → 真实 LLM 生成 → 记忆持久化 →
审计留痕」串成一条可对话的闭环。这是"用贾维斯"的最小、真实的入口。

复用（不重写，全部建立在既有内核/能力层之上）：
- ``Agent``（employee）/ ``AgentMemory`` / ``AgentPolicy``（agent_bindings 绑定面）
- ``providers`` — 真实 LLM（ollama qwen2.5）或 mock
- memory kernel  — ``AgentMemory`` 多轮记忆（tier/scope/tags 归属）
- policy kernel  — ``AgentPolicy`` 每轮授权（default-deny）
- audit kernel   — 每轮对话审计留痕（hash-chain，SQLite 落盘）

诚实原则：真实 LLM 生成失败时返回错误、审计记为失败，绝不伪造回复。
"""

from __future__ import annotations

import ast
import contextvars
import json
import logging
import os
import re
import threading
import time
import urllib.parse
import uuid
from collections import OrderedDict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence

from .employee import Agent
from .agent_bindings import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    MAX_OUTPUT_TOKENS_CEILING,
    AgentMemory,
    AgentPolicy,
    economy_inputs,
)
from .providers import (
    BaseProvider,
    MockProvider,
    ProviderStreamIncompleteError,
    ProviderTruncatedError,
    TRUNCATED_RESPONSE_MESSAGE,
    TurnCancelToken,
    TurnCancelled,
    certificate_failure_kind,
    is_address_rejected_error,
    is_certificate_error,
    resolve_provider,
    technical_detail_for,
    user_facing_failure,
)
from .conversation_store import get_conversation_store
from .context_budget import (
    DEFAULT_KEEP_RECENT_TURNS,
    estimate_tokens,
    resolve_context_window,
    trim_history,
)
from .tool_registry import ToolRegistry
from .tools import make_tools, build_tool_prompt, parse_tool_call
from ..kernels.identity import get_identity_manager
from ..kernels.audit import log_event, AuditEventType, AuditScope
from ..kernels.policy import (
    get_policy_engine,
    PolicyRule,
    PolicyCondition,
    PolicyAction,
    PolicyScope,
    PolicyOperator,
)
from .observability import TraceContext, observe, get_logger

#: 唯一的助手定义（单助手结合版，没有可切换的人格/风格分支）。
#:
#: 2026-11-12 用户纠正（最高优先级，覆盖之前"可切换 Muse / 小龙虾"的
#: 要求）：不要两个可切换的助手，只要 Muse 与小龙虾的结合版。因此这里
#: 只有**一份** system prompt，不留 persona 切换分支，不按 persona 分流
#: 回复风格：
#:
#: * 能力像 Muse：准确、能干、会用工具、诚实可审计；不确定时明说，
#:   不伪造能力与数据；做不到的事直接说做不到；
#: * 说话风格融合小龙虾的活泼亲切：热情、口语化、有温度，但不失分寸，
#:   绝不为了活泼而编造内容。
#:
#: 名字仍叫出厂默认「贾维斯」（控制台/底栏/管家页都以此称呼，由
#: ``tests/test_brand_consistency.py`` 钉住底栏口径）：改的是助手的人格
#: 定义，不是产品内的称呼；若要把产品内的助手也改名，需另做产品级改名。
#: 未配置模型时本 prompt 根本不会生效 —— ``MockProvider`` 只返回一条
#: "未配置模型，请先配置模型密钥"提示，不编两种风格的回复（见
#: ``src/ai/providers.py`` 的演示/非演示拆分）。
#:
#: 工作台名字可改（2026-11-12）：``{name}`` 是当前工作台名字，默认
#: 「贾维斯」，用户在设置里改了工作台名字，助手的名字也跟着改 ——
#: 工作台与助手同名。``DEFAULT_SYSTEM_PROMPT`` 是用出厂默认名渲染好
#: 的版本（保持旧导入可用）；运行时构造助手请走 ``build_system_prompt()``，
#: 它读 ``src/brand.py`` 的 ``resolve_brand()``。
_SYSTEM_PROMPT_TEMPLATE = (
    "你是「{name}」，Muse 与小龙虾的结合版助手，也是这个单机工作台唯一"
    "的 AI 助手，没有可切换的人格或风格分支。\n"
    "能力上像 Muse：准确、能干、会用工具、诚实可审计；不确定时明说，"
    "不伪造能力与数据；做不到的事直接说做不到。\n"
    "说话风格融合小龙虾的活泼亲切：热情、口语化、有温度，但不失分寸，"
    "绝不为了活泼而编造内容。\n"
    "你运行在 {name} 工作台之上，具备 14 个内核能力与 21-Phase 能力层。\n"
    "称呼用户时一律用「Boss」，不要用「主人」「您」等替代说法，回复里不要出现「您」字。\n"
    "工作台的名字与你相同，都叫「{name}」：用户在设置里改了工作台名字，你的名字也跟着改。\n"
    "你诚实、可审计：不确定时明说，不伪造能力与数据；做不到的事直接说做不到。\n"
    "请用简洁、准确、有帮助的中文回答。"
)

DEFAULT_SYSTEM_PROMPT = _SYSTEM_PROMPT_TEMPLATE.format(name="贾维斯")


def build_system_prompt() -> str:
    """当前工作台名字渲染的 system prompt（名字改了，助手自称也跟着改）。"""
    from src.brand import resolve_brand

    return _SYSTEM_PROMPT_TEMPLATE.format(name=resolve_brand()["name_zh"])


# 会话构造时读取的历史条数上限（user+assistant 各算一条）。
# 240 条只是"裁剪源"：真正发给模型多少由 ``context_budget.trim_history``
# 按模型窗口决定，留出足够早期历史供摘要使用。
CONTEXT_SOURCE_MESSAGES = 240

# 单轮对话中最多允许的工具调用轮数（防 LLM 死循环请求工具）。
MAX_TOOL_ROUNDS = 3

#: 没配模型时本地能接的提醒触发词（走查 F13）。只接“明确要提醒”的话；
#: 普通陈述（“明天下午三点开会”）不猜、不抢，仍走原来的“没配模型”提示。
_LOCAL_REMINDER_TRIGGERS = ("记下来", "提醒我", "到点提醒", "记得提醒")

#: 开头的“记下来”不进提醒标题：解析器的 filler 词表不含它，先剥掉。
#: （“提醒我”在 filler 词表里，解析时本来就会去掉。）
_LOCAL_REMINDER_PREFIX_RE = re.compile(r"^\s*(?:请|帮我|麻烦)?记下来\s*[:：，,]?\s*")

_log = logging.getLogger(__name__)

#: 工具集按**画像主体**缓存：``make_tools`` 与每个工具的 §40 生命周期
#: （register/validate/approve/activate）每步都写一条审计，10 个工具 ≈ 40 条
#: 同步 SQLite 写入，实测占一次冷会话构造的绝大部分时间。工具表一旦构造完成
#: 只读执行（``ToolRegistry.execute`` 不改状态），因此同一主体共享一份是安全的。
_TOOL_CACHE_LOCK = threading.Lock()
_TOOL_BUILD_LOCKS: Dict[str, threading.Lock] = {}
#: 容量上限：按画像主体缓存，条数必须与账号数同阶而不能随请求数增长。
#: 超限按 LRU 淘汰（被淘汰的条目只影响下一次冷构造，不影响已持有它的会话）。
_TOOL_CACHE_MAX_DEFAULT = 64
_TOOL_CACHE: "OrderedDict[str, tuple[List[Any], str, ToolRegistry]]" = OrderedDict()


def _tool_cache_max() -> int:
    raw = (os.environ.get("JARVIS_TOOL_CACHE_MAX") or "").strip()
    try:
        value = int(raw) if raw else _TOOL_CACHE_MAX_DEFAULT
    except ValueError:
        value = _TOOL_CACHE_MAX_DEFAULT
    return max(1, value)


#: 当前正在执行工具调用的 assistant。工具表共享后，``system_status`` 不能再把
#: 某一个 assistant 的 ``stats`` 绑死在闭包里；执行时按当前上下文解析会话。
#: 用 ``ContextVar`` 而不是 ``threading.local``：工具在独立 worker 线程执行时，
#: 注册表会 ``copy_context()`` 把该上下文带过去，``system_status`` 才不会退化成
#: "provider=unknown"。
_TURN_CONTEXT: "contextvars.ContextVar[Optional[Any]]" = contextvars.ContextVar(
    "jarvis_turn_assistant", default=None
)


def current_turn_stats() -> Dict[str, Any]:
    """返回**当前上下文正在执行工具的那个 assistant** 的 stats。

    非对话路径（例如直接调用工具）没有上下文时返回占位值，绝不抛异常：
    状态查询失败不能反过来打断工具本身。
    """
    assistant = _TURN_CONTEXT.get()
    stats = getattr(assistant, "stats", None)
    if callable(stats):
        try:
            return stats()
        except Exception:  # noqa: BLE001 - 见 docstring
            pass
    return {
        "provider": "unknown",
        "model": "unknown",
        "turn": 0,
        "history_messages": 0,
    }


def _shared_tools(profile_principal: str) -> "tuple[List[Any], str, ToolRegistry]":
    """构建/复用某个画像主体的工具集（每个主体只注册一次）。

    全局锁只护缓存字典；真正的构建在按主体的 build lock 下完成，因此不同主体
    可以并发构建，同一主体只有第一个线程重放注册审计，其余线程等待后直接命中。
    """
    with _TOOL_CACHE_LOCK:
        entry = _TOOL_CACHE.get(profile_principal)
        if entry is not None:
            _TOOL_CACHE.move_to_end(profile_principal)
            return entry
        build_lock = _TOOL_BUILD_LOCKS.setdefault(profile_principal, threading.Lock())
    with build_lock:
        try:
            with _TOOL_CACHE_LOCK:
                entry = _TOOL_CACHE.get(profile_principal)
                if entry is not None:
                    _TOOL_CACHE.move_to_end(profile_principal)
            if entry is None:
                tools = make_tools(profile_principal, status_fn=current_turn_stats)
                registry = ToolRegistry()
                for tool in tools:
                    registry.register(tool)
                    registry.validate(tool.tool_id)
                    registry.approve(tool.tool_id)
                    registry.activate(tool.tool_id)
                entry = (tools, build_tool_prompt(tools), registry)
                with _TOOL_CACHE_LOCK:
                    # 已持有旧条目的会话继续用它自己的引用，不受淘汰影响；
                    # 淘汰只让"下一次冷构造"重新注册一次。
                    while len(_TOOL_CACHE) >= _tool_cache_max():
                        _TOOL_CACHE.popitem(last=False)
                    _TOOL_CACHE[profile_principal] = entry
            return entry
        finally:
            # 只在仍是当前这把锁时移除：等待者已持有引用，醒来后会命中缓存，
            # 因此不会出现同一主体并发构建两份。
            with _TOOL_CACHE_LOCK:
                if _TOOL_BUILD_LOCKS.get(profile_principal) is build_lock:
                    _TOOL_BUILD_LOCKS.pop(profile_principal, None)


def invalidate_tool_cache() -> None:
    """清掉按画像主体缓存的工具集（技能页开关变化后由网关调用）。

    已持有旧工具表的会话继续用旧引用跑完当前轮次；下一句话起
    ``_shared_tools`` 重建工具集，注册闸按新开关过滤；执行闸
    （``ToolRegistry.execute``）则立即生效，不用等缓存失效。
    """
    with _TOOL_CACHE_LOCK:
        _TOOL_CACHE.clear()


def _provider_endpoint(provider: Any) -> tuple[str, Optional[int]]:
    """从 provider 配置里取上游主机/端口（不发起任何请求）。"""
    raw = str(getattr(provider, "base_url", None) or "").strip()
    if not raw:
        name = type(provider).__name__.lower()
        if "ollama" in name:
            raw = os.environ.get("OLLAMA_BASE_URL") or "http://127.0.0.1:11434"
        elif "openai" in name:
            raw = os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com"
        elif "anthropic" in name:
            raw = "https://api.anthropic.com"
        elif "google" in name or "gemini" in name:
            raw = "https://generativelanguage.googleapis.com"
    if not raw:
        return "-", None
    parsed = urllib.parse.urlsplit(raw if "://" in raw else "//" + raw)
    host = parsed.hostname or "-"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return host, port


def _turn_failure_reason(exc: BaseException) -> Optional[str]:
    """取出 provider 在**脱敏前**算好的机器标签（``quota_exhausted`` 等）。

    异常消息已被中性化，用户看到的文案里没有 ``insufficient_quota``、
    ``revoked`` 这些词；只有这个标签能区分"去充值"和"稍后重试"。
    网络不可达返回 ``unreachable``，超时返回 ``timeout``，其余未知错误返回 ``None``。
    """
    kind = getattr(exc, "upstream_kind", None)
    if isinstance(kind, str) and kind:
        return kind
    # net_guard 的运行时拒绝原样抛出（没有 upstream_kind）：界面要能区分
    # "域名解析不了"与"地址指向内网"，否则只能落回通用文案。
    if is_address_rejected_error(exc):
        text = str(exc)
        return "dns_failed" if "解析" in text else "address_rejected"
    if is_certificate_error(exc):
        # 三类证书失败的动作不同（换网络/核对地址/核对时间），界面按
        # 细分类渲染，不能都落回一句"证书校验失败"。
        return certificate_failure_kind(exc) or "certificate"
    # 空回复没有 upstream_kind（不是 HTTP 失败），但界面需要知道"模型什么都没说"，
    # 而不是笼统的"网络异常"。
    if getattr(exc, "error_code", None) == "EMPTY_RESPONSE":
        return "empty_response"
    # provider 用 ``raise ... from`` 保留了底层连接异常；Ollama 直连路径则原样抛出
    # requests 异常。不归类的话 reason 会是 null，前端只能显示通用文案，无法区分
    # "端点填错"和"模型不存在"。
    for err in (exc, exc.__cause__):
        if err is None:
            continue
        if isinstance(err, TimeoutError) or type(err).__name__ in {
            "Timeout", "ReadTimeout", "ConnectTimeout", "ConnectTimeoutError",
        }:
            return "timeout"
        if isinstance(err, OSError):
            return "unreachable"
    return None


#: 预算（额度）拒绝与权限拒绝必须分开说、分开编码：前者是可自我修复的
#: 「钱不够」，后者是「不允许」，把两者都写成「权限不足」会让用户去改错地方。
BUDGET_DENIAL_REASON = "budget_exceeded"
PERMISSION_DENIAL_REASON = "permission_denied"
BUDGET_DENIAL_MESSAGE = (
    "本次调用会超出可用预算（按保守 token 估算），请调整额度或换更便宜的模型。"
)
PERMISSION_DENIAL_MESSAGE = "权限不足：当前账号未被授权执行对话操作。"


def _denial_reason(decision: Any) -> str:
    """把 policy 的拒绝归因到预算或权限（按实际命中的规则 id 判断）。

    只有 ``quota_enforcement`` 规则命中才算预算拒绝；其余（默认拒绝、
    账号越权等）都按权限拒绝处理。绝不靠文案猜测。
    """
    rules = getattr(decision, "denied_rules", None) or []
    rule_ids = {str(getattr(rule, "id", "") or "") for rule in rules}
    return BUDGET_DENIAL_REASON if "quota_enforcement" in rule_ids else PERMISSION_DENIAL_REASON


_UPSTREAM_CODE_RE = re.compile(r"""['"]code['"]\s*:\s*['"]([^'"]{1,80})['"]""")
_UPSTREAM_TYPE_RE = re.compile(r"""['"]type['"]\s*:\s*['"]([^'"]{1,80})['"]""")


def _upstream_token(value: Any) -> str:
    """上游 ``code`` / ``type`` 是单个标识符：去掉空白、引号与超长尾巴。"""
    text = str(value or "").strip()
    if not text:
        return "-"
    return text.split()[0][:64].replace('"', "").replace("'", "")


def _upstream_error_fields(exc: BaseException) -> tuple[str, str]:
    """上游返回的 ``code`` / ``type``，原样记进事件，让日志自己判断错误类型。

    额度耗尽（``insufficient_quota``）和模型不存在（``model_not_found``）以前只能
    靠 ``status=402/404`` 猜；把上游 code/type 原样落盘后，以后新出现的错误码
    也能在日志里被认出来，不需要改代码。

    取值的优先级：``ProviderHTTPError`` 在脱敏前保存的 ``upstream_code`` /
    ``upstream_type`` → OpenAI SDK 已解析的 ``body`` → 异常原文里的
    ``'code': '...'``。provider 会把错误体换成中性文案，所以第一条是主路径。
    """
    code = getattr(exc, "upstream_code", None)
    error_type = getattr(exc, "upstream_type", None)
    body = getattr(exc, "body", None)
    if isinstance(body, (dict, str, bytes)) and not (code and error_type):
        try:
            if isinstance(body, (str, bytes)):
                body = json.loads(body)
            if isinstance(body, dict):
                inner = body.get("error")
                source = inner if isinstance(inner, dict) else body
                code = code or source.get("code")
                error_type = error_type or source.get("type")
        except (ValueError, TypeError):
            pass
    text = f"{exc}"
    if not code:
        match = _UPSTREAM_CODE_RE.search(text)
        code = match.group(1) if match else None
    if not error_type:
        match = _UPSTREAM_TYPE_RE.search(text)
        error_type = match.group(1) if match else None
    return _upstream_token(code), _upstream_token(error_type)


def _log_llm_call_failure(
    logger: logging.Logger,
    exc: BaseException,
    provider: Any,
    *,
    correlation_id: str,
    duration_ms: float,
) -> None:
    """``evt=llm.call.failed``：一条 ERROR 同时回答"谁、连哪、为什么、多久"。

    以前只有一条 WARNING + traceback：``error.log`` 是空的，且 401 与网络不通
    在用户侧文案完全相同。这里把上游状态、错误类别、errno、DNS 主机、Key 指纹、
    超时值与来源、耗时、request_id 全部结构化，写进 ``error.log``。
    """
    try:
        try:
            from ..observability.boot_report import key_fingerprint
        except Exception:  # noqa: BLE001 - 指纹失败不影响主日志
            key_fingerprint = lambda _key: "none"  # noqa: E731

        host, port = _provider_endpoint(provider)
        text = f"{type(exc).__name__}: {exc}"
        lowered = text.lower()
        status = getattr(exc, "status_code", None)
        error_class = type(exc).__name__
        errno_value = getattr(exc, "errno", None)
        upstream_code, upstream_type = _upstream_error_fields(exc)
        dns_host = "-"
        if (
            "getaddrinfo failed" in lowered
            or "nameresolutionerror" in lowered
            or "failed to resolve" in lowered
            or "name resolution" in lowered
        ):
            error_class = "DNSFailure"
            errno_value = errno_value or 11001
            dns_host = host
        elif (
            "winerror 10061" in lowered
            or "connection refused" in lowered
            or "积极拒绝" in text
        ):
            error_class = "ConnectionRefused"
            errno_value = errno_value or 10061
        elif (
            isinstance(exc, TimeoutError)
            or "timed out" in lowered
            or "timeout" in type(exc).__name__.lower()
        ):
            error_class = "Timeout"
            errno_value = errno_value or 10060
        elif status is not None:
            error_class = (
                "AuthenticationError" if int(status) in (401, 403) else f"HTTP{status}"
            )

        provider_name = type(provider).__name__.replace("Provider", "").lower() or "unknown"
        logger.error(
            "evt=llm.call.failed provider=%s model=%s host=%s port=%s status=%s "
            "error_class=%s errno=%s dns_host=%s upstream_code=%s upstream_type=%s "
            "upstream_kind=%s key_fp=%s timeout_s=%s "
            "timeout_source=%s duration_ms=%.0f attempt=%s request_id=%s",
            provider_name,
            getattr(provider, "model", "-") or "-",
            host,
            port if port is not None else "-",
            status if status is not None else "-",
            error_class,
            errno_value if errno_value is not None else "-",
            dns_host,
            upstream_code,
            upstream_type,
            getattr(exc, "upstream_kind", None) or "-",
            key_fingerprint(getattr(provider, "api_key", None)),
            getattr(provider, "timeout", "-"),
            getattr(provider, "timeout_source", "default"),
            float(duration_ms),
            getattr(exc, "attempt", 1),
            correlation_id,
            exc_info=True,
        )
    except Exception:  # noqa: BLE001 - 诊断日志失败不能改变"生成失败"这一结论
        logger.warning(
            "chat generation failed correlation=%s provider=%s: %s",
            correlation_id,
            type(provider).__name__,
            exc,
            exc_info=True,
        )


def _json_safe_output(value: Any) -> Any:
    """Best-effort conversion to JSON-native data (dict/list/scalar)."""
    if value is None or isinstance(value, (bool, int, float, str, list, dict)):
        return value
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, default=str))
    except (TypeError, ValueError):
        return str(value)


def coerce_tool_output(value: Any) -> Any:
    """Normalise tool output to structured JSON, not a Python ``repr`` string.

    New executions return ``dict``/``list``/scalar directly. For backward
    compatibility with old records (and any legacy caller) a string that is a
    Python repr such as ``"{'a': 1, 'b': None}"`` is parsed back into structure
    when it is safe; ordinary text is returned unchanged.
    """
    value = _json_safe_output(value)
    if isinstance(value, str) and value.lstrip()[:1] in "[{":
        try:
            parsed = json.loads(value)
        except ValueError:
            try:
                parsed = ast.literal_eval(value)
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                return value
        if isinstance(parsed, (dict, list)):
            return _json_safe_output(parsed)
    return value


def _tool_output_text(value: Any) -> str:
    """Serialise a structured tool result for the model context (never repr)."""
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return str(value)


#: 回喂模型的单条工具结果上限（字符）。可用 ``JARVIS_TOOL_OUTPUT_LIMIT`` 覆盖。
DEFAULT_TOOL_OUTPUT_LIMIT = 32000


def _tool_output_limit() -> int:
    raw = (os.environ.get("JARVIS_TOOL_OUTPUT_LIMIT") or "").strip()
    try:
        value = int(raw) if raw else DEFAULT_TOOL_OUTPUT_LIMIT
    except ValueError:
        value = DEFAULT_TOOL_OUTPUT_LIMIT
    return max(1000, min(1_000_000, value))


def _persist_tool_output(text: str, tool_name: str) -> Optional[str]:
    """把超限结果完整落盘，返回路径；落盘失败返回 None（不阻断本轮）。"""
    try:
        from .workspace import workspace_root

        base = Path(workspace_root()) / "artifacts" / "tool_outputs"
        base.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^0-9A-Za-z_.-]+", "_", tool_name)[:40] or "tool"
        filename = (
            f"{time.strftime('%Y%m%d-%H%M%S')}-{safe_name}-"
            f"{uuid.uuid4().hex[:8]}.txt"
        )
        path = base / filename
        path.write_text(text, encoding="utf-8")
        return str(path)
    except Exception as exc:  # noqa: BLE001 - 落盘失败只降级为纯截断
        _log.warning("工具结果落盘失败（tool=%s）：%s", tool_name, exc)
        return None


def _limit_tool_output(text: str, tool_name: str) -> str:
    """统一结果大小上限：超限截断并落盘，给模型一个可读引用。"""
    limit = _tool_output_limit()
    if len(text) <= limit:
        return text
    reference = _persist_tool_output(text, tool_name)
    head = text[:limit]
    if reference:
        return (
            f"{head}\n\n…[结果已截断] 原始 {len(text)} 字符，仅前 {limit} 字符进入上下文；"
            f"完整结果已保存到：{reference}"
            "（需要细节时可用 read_file 读取该路径）"
        )
    return (
        f"{head}\n\n…[结果已截断] 原始 {len(text)} 字符，仅前 {limit} 字符进入上下文；"
        "完整结果落盘失败，请缩小查询范围后重试。"
    )


def _empty_tool_output_hint(tool_name: str, value: Any) -> Optional[str]:
    """工具返回空值时给模型一条明确提示，避免它把空响应当成"没有答案"。"""
    if value is None:
        return (
            f"[工具 {tool_name} 返回空结果] 工具没有返回值（null）。"
            "请检查参数是否命中数据，或用一句话告诉用户没有找到内容，不要编造。"
        )
    if isinstance(value, str) and not value.strip():
        return (
            f"[工具 {tool_name} 返回空结果] 输出为空字符串（0 字符）。"
            "这通常表示目标存在但没有内容或查询无匹配；请如实告知用户，不要编造。"
        )
    if isinstance(value, (list, tuple)) and len(value) == 0:
        return (
            f"[工具 {tool_name} 返回空结果] 输出为空列表（0 条）。"
            "请如实告知用户没有匹配项，不要编造。"
        )
    if isinstance(value, dict) and len(value) == 0:
        return (
            f"[工具 {tool_name} 返回空结果] 输出为空对象。"
            "请如实告知用户没有内容，不要编造。"
        )
    return None


def _clarification_question(value: Any) -> str:
    """工具结果是否在等用户澄清：是则返回要问用户的问题原文，否则空串。

    与 ``_tool_feedback_text`` 同一判定（needs_clarification 或带
    question），供轮末 waiting_for_input 真实生产者复用，不另立口径。
    """
    payload = value
    if isinstance(value, str) and value.lstrip()[:1] in "{[":
        try:
            payload = json.loads(value)
        except ValueError:
            payload = None
    if isinstance(payload, dict):
        status = str(payload.get("status") or "")
        question = str(payload.get("question") or "").strip()
        if status == "needs_clarification" or question:
            return question or "缺少必要信息。"
    return ""


#: 纯文本提问窄检测标记：末句问句里须有明确向用户索取信息/选择/
#: 确认的措辞才算在等输入。刻意不收泛疑问词（什么/为什么/吗）——
#: 反问、讲解式提问、泛泛收尾（还有其他问题吗）不猜成 waiting。
_PLAIN_TEXT_QUESTION_MARKERS = (
    "请问", "请告诉", "请提供", "请确认", "请回复", "请选择",
    "麻烦告诉", "麻烦确认", "告诉我", "确认一下", "回复我",
    "你想", "你希望", "你选", "你定", "你指的是", "你需要我",
    "哪一个", "哪个", "哪种", "哪一", "哪份", "哪位", "哪一天",
    "几点", "什么时候", "什么时间", "什么日期", "多少",
    "是否需要", "是否确认", "是否执行", "是否继续", "是否可以",
    "要不要", "能不能", "可不可以",
    "please tell", "please confirm", "please choose",
    "please provide", "please reply", "please let me know",
    "which one", "what time", "when would you", "would you like",
    "do you want", "should i", "can you confirm", "let me know",
)
#: 命中即不检测：反问/泛泛收尾不是在等一条具体输入。
_PLAIN_TEXT_QUESTION_EXCLUSIONS = (
    "难道", "不是吗", "何必", "怎么会", "谁不想",
    "还有其他问题", "还有什么可以帮", "还有什么需要",
    "anything else", "any other question", "isn't it",
    "don't you think",
)


def _plain_text_question(reply: Any) -> str:
    """模型纯文本回复是否明确在等用户输入：是则返回末句问题原文。

    窄口径（waiting-persist-recover，不猜）：仅完成轮回复的**最后一
    句**是问句（以 ?/？ 收尾，容忍尾随引号/括号/markdown 强调），
    且句中带明确索取标记（请告诉/你想/哪个/几点/是否/please
    confirm 等）才命中。边界（诚实不检测）：无问号的祈使索取
    （「请提供日期。」）、非末句提问、反问、引用块/代码块里的
    问句、泛泛收尾问候、超长末句——一律返回空串按普通完成处理，
    绝不把讲解/反问猜成锁定态。结构化 needs_clarification 与本地
    澄清信号优先于本检测（见 _finish_avatar_turn）。
    """
    text = str(reply or "").strip()
    if not text:
        return ""
    # 代码块里的问句不是向用户提问：先剥 fenced code 再看尾句。
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL).strip()
    if not text:
        return ""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines or lines[-1].startswith(">"):
        return ""  # 引用块收尾：引述他人问题，不猜
    tail = lines[-1].rstrip("*_`~ ")
    tail = tail.rstrip("”\"'’）)】]").rstrip("*_`~ ")
    if not tail.endswith(("?", "？")):
        return ""
    # 末句 = 最后一个句读之后的部分（含同行多句只取问句本身）。
    sentence = re.split(r"[。．.!！；;]", tail)[-1].strip()
    sentence = re.sub(
        r"^(?:[-•·]|\d+[.、)）])\s*", "", sentence).strip()
    if not sentence.endswith(("?", "？")) or len(sentence) > 200:
        return ""
    lowered = sentence.lower()
    if any(mark in lowered for mark in _PLAIN_TEXT_QUESTION_EXCLUSIONS):
        return ""
    if not any(mark in lowered for mark in _PLAIN_TEXT_QUESTION_MARKERS):
        return ""
    return sentence


def _tool_feedback_text(tool_name: str, value: Any) -> str:
    """把工具结果回喂模型时，失败/需澄清必须是"人话指令"，不是 JSON 原文。

    直接把 ``{"status":"error","error":"请提供 text…"}`` 回喂给模型，模型会
    原样复述这段 JSON（用户看到的是一堆机器字段）。这里把失败原因与下一步
    动作翻成一句可执行的中文，并明确禁止复述 JSON；成功结果仍按原结构回喂。
    """
    payload = value
    if isinstance(value, str) and value.lstrip()[:1] in "{[":
        try:
            payload = json.loads(value)
        except ValueError:
            payload = None
    if isinstance(payload, dict):
        status = str(payload.get("status") or "")
        question = str(payload.get("question") or "").strip()
        if status == "needs_clarification" or question:
            return (
                f"[工具 {tool_name} 需要确认]\n{question or '缺少必要信息。'}\n"
                "请把上面的问题原样问用户，不要自己猜，也不要复述 JSON。"
            )
        error = payload.get("error") or payload.get("detail") or payload.get("message")
        # 只有明确失败才把 message 当错误原因：成功结果里 message 是给用户看的
        # 结论（例如「已设置提醒…」），不能误判成失败。
        if status in {"error", "failed", "failure"} or payload.get("success") is False:
            reason = str(error or "工具没有返回可用结果").strip()
            return (
                f"[工具 {tool_name} 执行失败]\n原因：{reason}\n"
                "请用一句中文告诉用户失败原因和下一步怎么做，不要复述 JSON 原文。"
            )
    empty_target = payload if isinstance(payload, (dict, list)) else value
    empty_hint = _empty_tool_output_hint(tool_name, empty_target)
    if empty_hint is not None:
        return empty_hint
    return _limit_tool_output(_tool_output_text(value), tool_name)


def _history_token_count(history: Any) -> int:
    """Total prompt tokens in a (possibly malformed) history list.

    This runs on the authorization path over externally persisted data, so it
    must never raise. :func:`estimate_tokens` is the project's single token
    heuristic and already degrades non-strings to 0; a raw non-dict entry that
    happens to be text is still prompt material, so it is counted rather than
    dropped.
    """
    try:
        entries = list(history)
    except Exception:  # pragma: no cover - defensive, non-iterable history
        return 0
    total = 0
    for entry in entries:
        if isinstance(entry, dict):
            total += estimate_tokens(entry.get("content"))
        else:
            total += estimate_tokens(entry)
    return total


def _declared_max_output_tokens(provider: Any) -> int:
    """The provider's output ceiling, clamped to a credible range.

    Never raises: a malformed declaration degrades to the default. A value
    above :data:`MAX_OUTPUT_TOKENS_CEILING` is clamped **and warned about**,
    so a misconfigured provider is visible instead of silently denying every
    request it serves (the estimate is worst-case, see the caller).
    """
    capabilities = getattr(provider, "capabilities", None)
    raw = getattr(capabilities, "max_output_tokens", None)
    try:
        declared = int(raw) if raw is not None else DEFAULT_MAX_OUTPUT_TOKENS
    except (TypeError, ValueError):
        _log.warning(
            "jarvis: provider declared a non-numeric max_output_tokens=%r; "
            "falling back to %d for the budget estimate",
            raw,
            DEFAULT_MAX_OUTPUT_TOKENS,
        )
        return DEFAULT_MAX_OUTPUT_TOKENS
    if declared <= 0:
        return DEFAULT_MAX_OUTPUT_TOKENS
    if declared > MAX_OUTPUT_TOKENS_CEILING:
        _log.warning(
            "jarvis: provider declared max_output_tokens=%d, above the "
            "credible ceiling %d; clamping the budget estimate to the "
            "ceiling (the estimate is worst-case, so this prevents a "
            "self-inflicted denial of legitimate traffic)",
            declared,
            MAX_OUTPUT_TOKENS_CEILING,
        )
        return MAX_OUTPUT_TOKENS_CEILING
    return declared


class JarvisAssistant:
    """贾维斯主控：一条真实的「输入→授权→生成→记忆→审计」对话闭环。

    每次 ``chat`` 都走完整链路，不跳过任何一步。同一个实例内维护多轮历史，
    跨轮保持上下文连续。
    """

    def __init__(
        self,
        name: str = "jarvis",
        agent_type: str = "assistant",
        system_prompt: Optional[str] = None,
        provider: Optional[BaseProvider] = None,
        capabilities: Optional[List[str]] = None,
        profile_principal: Optional[str] = None,
        audit_principal: Optional[str] = None,
    ) -> None:
        self.name = name
        self.principal = name
        # 11 状态归属 id：默认 Jarvis 本体；工作台 Bot 会话由网关
        # 在 get_assistant 里绑成 bot_id，工具事件只更新对应员工。
        self.agent_id = "jarvis"
        # 审计归属主体：会话主体（name）可能是 gateway 拼出的会话级 id
        # （如 `jarvis-alice-s1`），而审计页按账号主体读；显式传入账号主体，
        # 使账本 actor（账号）与审计 principal_id（账号）能够一一对应。
        self.audit_principal = audit_principal or name
        # 画像主体：默认与会话主体一致；传入时同一用户可跨会话共享画像
        # （会话历史仍按 self.principal 隔离，二者刻意解耦）。
        self.profile_principal = profile_principal or name
        self.system_prompt = system_prompt or build_system_prompt()
        # 模型配置中心优先：界面上保存的默认模型即时生效；未配置时回退 .env。
        self.provider = provider or resolve_provider()
        self.capabilities = list(capabilities or ["chat"])
        # 能力层可观测性：结构化日志 + trace/correlation 透传（第 12 轮审计增强）。
        self._log = get_logger("jarvis")
        # 本轮被成本护栏评估出来的预估花费（无定价时为 None）——记账时复用同
        # 一个数，避免"放行时按 A 判、记账时按 B 收"的错位。
        self._turn_estimated_cost: Optional[float] = None
        # 同一次评估里策略看到的可用额度（无 COST 配额时为 None）。
        self._turn_quota_available: Optional[float] = None
        # provider 生命周期：新请求会替换 provider；旧实例必须在安全时机
        # 关闭（httpx/openai client 不关闭会随请求数累积句柄）。
        self._provider_lock = threading.Lock()
        self._active_turns = 0
        self._retired_providers: List[BaseProvider] = []
        # 同一会话串行：两个标签页同时发消息时共享 turn / history，若并发进入
        # chat/chat_stream 会导致轮次号重复、记忆键（turn:N）互相覆盖。
        self._turn_lock = threading.Lock()
        # 本轮真实结果：gateway 依据它决定 done 帧状态与是否记用量。
        self.last_turn_status: Optional[str] = None
        #: P0-2 乐观保存：本轮 user 行已预存时记下它的轮次号（锁内写、同一轮次
        #: 内读；并发 preflight 只动 ``self.turn`` 不动它）；``_commit_turn``
        #: 见到它时只补 assistant 行，不再重写 user 行。``_new_turn`` 每轮复位。
        self._presaved_turn: Optional[int] = None
        self.last_turn_error: Optional[str] = None
        #: 本轮 V9 路由分级（网关每轮写入）：S3-3 深度参数 plumbing 的输入，
        #: 随 provider 调用以 route_grade kwarg 下传；"" = 未分级（不带参数）。
        self.route_grade: str = ""
        #: 机器可读的失败原因（quota_exhausted / key_revoked / ...），供网关
        #: 写进 done 帧，让界面给出"充值/换 Key"这类可行动文案。
        self.last_turn_reason: Optional[str] = None
        #: 失败轮的「技术详情」：只含上游 message（已脱敏、≤120 字），
        #: 供界面折叠展示；主文案必须是可行动的中文。
        self.last_turn_technical_detail: Optional[str] = None
        self.last_turn_correlation_id: str = ""
        #: 非流式路径的"正在重试"提示（由 provider 的重试回调写入）。
        self.last_turn_retry_notice: Optional[str] = None

        # 1. Identity — 复用 identity kernel（复用已有主体，或新建带信任分）。
        manager = get_identity_manager()
        identity = manager.get_identity_by_principal(self.principal)
        if identity is None:
            identity = manager.create_identity(principal=self.principal, trust_score=0.9)
        self.identity = identity

        # 2. Agent — 复用既有 Agent 模型（不重写）。
        self.agent = Agent(
            id=self.principal,
            agent_type=agent_type,
            name=self.principal,
            provider=self.provider,
            system_prompt=self.system_prompt,
        )

        # 3. Memory & Policy — 复用 kernel 之上的真实绑定。
        self.memory = AgentMemory(principal=self.principal)
        self.policy = AgentPolicy(principal=self.principal, capabilities=self.capabilities)

        # 4. 授权基线 — policy engine 是 default-deny，需显式注册一条
        #    "agent 主体可执行低风险动作"的授权规则，贾维斯才能被授权对话。
        self._ensure_chat_policy()

        # 5. 会话历史持久化 — 跨进程重启恢复多轮上下文（memory kernel 是
        #    内存态不落盘，对话历史走独立 ConversationStore，风格对齐 audit）。
        self._conv_store = get_conversation_store()
        self.history: List[Dict[str, str]] = self._conv_store.load_recent(
            self.principal, CONTEXT_SOURCE_MESSAGES
        )
        self.turn = self._conv_store.get_last_turn(self.principal)

        # 6. 工具注册 — 复用 ToolRegistry（§40 生命周期），暴露真实内核能力。
        #    工具集按画像主体全局缓存：注册一次、所有冷会话复用，避免每个新会话
        #    重放 40+ 条注册审计（这是冷启动的主要成本）。
        self._tool_list, tool_prompt, self.tools = _shared_tools(self.profile_principal)
        # system prompt 追加工具描述（提示词约束 + JSON 解析的诚实协议）。
        self.system_prompt = self.system_prompt + tool_prompt
        # P0-6：工具描述段单独记一份，set_allowed_tools 按 Bot 名单重建它
        # 时才知道 base 在哪里结束；allowed_tools=None = 不限制（全局默认）。
        self._tool_prompt = tool_prompt
        self.allowed_tools: Optional[set] = None

    # -- W1: 权威 agent 归属 + 11 状态真实事件 -------------------------- #
    def _avatar_agent_id(self) -> str:
        """本轮员工归属：工作台会话 bot_row.id，否则固定 jarvis。

        bot_row 由网关每轮按 ``workbench-{bot_id}`` 会话刷新挂上
        （gateway/chat._assistant_for）；普通会话没有 Bot，
        执行主体就是贾维斯本人（固定 id jarvis，权威注册表口径）。
        """
        bot_row = getattr(self, "bot_row", None)
        if isinstance(bot_row, dict):
            bot_id = str(bot_row.get("id") or "").strip()
            if bot_id:
                return bot_id
        # E 线归属绑定：显式 agent_id（员工运行时实例）次之。
        agent_id = str(getattr(self, "agent_id", "") or "").strip()
        return agent_id or "jarvis"

    def _emit_avatar(self, event_type: str, **payload: Any) -> None:
        """真实状态事件进 13 状态引擎；失败绝不拖垮聊天/工具。"""
        try:
            from src.avatar_state_adapters import emit_runtime_event

            emit_runtime_event(
                self._avatar_agent_id(), event_type,
                session_id=str(getattr(self, "principal", "") or "")
                or None,
                payload={"source": "ai.jarvis", **payload})
        except Exception:  # noqa: BLE001
            pass

    def _note_tool_output(self, tool_output: Any) -> None:
        """记下本轮工具的澄清问题（waiting_for_input 生产者暂存）。

        工具 needs_clarification 时模型会把问题原样问用户；轮次结束
        后员工真实在等用户回复，轮末据此发 user_input.required
        （prompt=问题原文），用户下一条消息 msg.sent 已发
        user_input.received 解除锁定。只记最后一个问题。
        """
        question = _clarification_question(tool_output)
        if question:
            self._note_clarification(question)

    def _note_clarification(self, question: str) -> None:
        """暂存待澄清问题 + 本轮归属（mascot-waiting 真生产者）。

        task_id=chat:{principal}:turn:{n}（本轮聊天任务）、
        run_id=本轮 correlation、session_id=principal（会话主体）；
        轮末 USER_INPUT_REQUIRED 带全，回复解除按同 id 对位。
        """
        self._pending_clarification = str(question or "")
        principal = str(getattr(self, "principal", "") or "")
        self._pending_clarification_meta = {
            "task_id": f"chat:{principal}:turn:{getattr(self, 'turn', 0)}",
            "run_id": str(
                getattr(self, "last_turn_correlation_id", "") or ""
            ) or None,
            "session_id": principal or None,
        }

    def _clear_pending_clarification(self) -> None:
        self._pending_clarification = ""
        self._pending_clarification_meta = {}

    def _finish_avatar_turn(
        self, status: str, reply_text: str = ""
    ) -> None:
        """轮末状态：完成且有待澄清问题 → waiting_for_input（锁定，
        显示等待内容）；否则原 task.done/task.failed/idle 口径不变。

        待澄清来源优先级：结构化信号（工具 needs_clarification /
        本地提醒澄清，_pending_clarification）> 纯文本窄检测
        （_plain_text_question，末句明确索取问句才命中，不猜）。
        两路同走 notify_user_input_required 带 task/run/session，
        落盘持久化后重启恢复、回复逐作用域解除（mascot-persist）。
        """
        question = str(getattr(self, "_pending_clarification", "") or "")
        meta = dict(getattr(self, "_pending_clarification_meta", {}) or {})
        self._clear_pending_clarification()
        if status == "completed" and not question and reply_text:
            plain = _plain_text_question(reply_text)
            if plain:
                self._note_clarification(plain)
                question = plain
                meta = dict(self._pending_clarification_meta)
                self._clear_pending_clarification()
        if status == "completed" and question:
            try:
                from src.avatar_state_adapters import (
                    notify_user_input_required,
                )

                notify_user_input_required(
                    self._avatar_agent_id(), prompt=question,
                    task_id=meta.get("task_id"),
                    run_id=meta.get("run_id"),
                    session_id=meta.get("session_id"))
                return
            except Exception:  # noqa: BLE001 - 状态面不拖垮聊天
                pass
        self._emit_avatar(
            "task.done" if status == "completed"
            else "task.failed" if status == "error" else "idle.timeout",
            turn=getattr(self, "turn", 0), status=status)

    def _authorized_mcp_tool_ids(self) -> set:
        """本轮员工+Space 当前能拿到的 MCP tool_id（新鲜读配置）。"""
        try:
            from src.mcp_client.bridge import authorized_mcp_tool_ids

            bot_row = getattr(self, "bot_row", None)
            space_id = (str(bot_row.get("space_id") or "")
                        if isinstance(bot_row, dict) else None)
            return authorized_mcp_tool_ids(
                self._avatar_agent_id(), space_id)
        except Exception:  # noqa: BLE001 - 授权面故障 fail-closed
            return set()

    def set_allowed_tools(self, tool_ids: Optional[Sequence[str]]) -> None:
        """按 Bot 限制本会话可用工具（P0-6 工具权限）。

        ``None`` = 不限制（沿用全局工具开关）；``[]`` = 一个工具都不许；
        否则只允许名单里的工具。名单里写工具名（如 ``system_status``）
        或工具 id（如 ``jarvis.system.status``），两者都认。

        两道闸：① 提示闸——system_prompt 里的工具描述段按名单重建，
        模型看不到未授权工具；② 执行闸——``_execute_tool`` 对名单外的
        调用返回 ``forbidden`` 明确拒绝。只在名单变化时重建 prompt；
        本轮内 knowledge/fewshot 临时追加的恢复逻辑不受影响（它们保存
        的是调用时的完整 system_prompt）。
        """
        normalized = (
            None if tool_ids is None else {str(item) for item in tool_ids}
        )
        # MCP 授权按本轮员工+Space 现算（工具表跨员工共享缓存）：
        # 名单没变但 server 被撤销/移出 visible_bots 时，提示闸
        # 也必须立刻收回工具，不能只看名单变化。
        mcp_authorized = self._authorized_mcp_tool_ids()
        if normalized == self.allowed_tools and \
                mcp_authorized == getattr(self, "_mcp_authorized", None):
            return
        self.allowed_tools = normalized
        self._mcp_authorized = mcp_authorized
        old_prompt = getattr(self, "_tool_prompt", "")
        current = self.system_prompt
        base = (
            current[: -len(old_prompt)]
            if old_prompt and current.endswith(old_prompt)
            else current
        )
        allowed_list = [
            tool
            for tool in self._tool_list
            if (normalized is None
                or tool.name in normalized
                or tool.tool_id in normalized)
            and (not tool.tool_id.startswith("mcp.")
                 or tool.tool_id in mcp_authorized)
        ]
        new_prompt = build_tool_prompt(allowed_list)
        self._tool_prompt = new_prompt
        self.system_prompt = base + new_prompt

    @contextmanager
    def serialized_turn(
        self, cancel_token: Optional["TurnCancelToken"] = None
    ) -> Iterator[None]:
        """把同一会话的整轮读写串行化（principal+session 维度）。

        gateway 在 ``chat`` / ``chat_stream`` 的完整轮次（含落盘、记账、结束帧）
        外层持有它：同一账号的两个标签页并发写同一会话时严格一轮一写，
        不同账号/会话各自是独立 assistant 实例，互不阻塞。

        传入 ``cancel_token`` 时改为**可取消的获取**：客户端已经离开的请求
        不应该在锁上继续排队（那等于让已断开的连接占着一个等待位）。
        """
        if cancel_token is None:
            with self._turn_lock:
                yield
            return
        while not self._turn_lock.acquire(timeout=0.25):
            if cancel_token.cancelled:
                raise TurnCancelled(cancel_token.mode or "client_disconnected")
        try:
            yield
        finally:
            self._turn_lock.release()

    def begin_turn(self) -> None:
        """标记一轮生成正在进行；期间被替换的 provider 延后关闭。"""
        with self._provider_lock:
            self._active_turns += 1

    def end_turn(self) -> None:
        """一轮生成结束；若无其它轮次在跑，关闭已退休的 provider。"""
        to_close: List[BaseProvider] = []
        with self._provider_lock:
            if self._active_turns > 0:
                self._active_turns -= 1
            if self._active_turns == 0 and self._retired_providers:
                to_close = list(self._retired_providers)
                self._retired_providers.clear()
        for provider in to_close:
            self._close_provider_quietly(provider)

    def set_provider(self, provider: Optional[BaseProvider]) -> None:
        """替换 provider（热加载），按是否存在进行中的轮次决定何时关闭旧实例。"""
        if provider is None or provider is self.provider:
            return
        to_close: Optional[BaseProvider] = None
        with self._provider_lock:
            old = self.provider
            self.provider = provider
            if hasattr(self.agent, "provider"):
                self.agent.provider = provider
            if old is not None:
                if self._active_turns > 0:
                    self._retired_providers.append(old)
                else:
                    to_close = old
        if to_close is not None:
            self._close_provider_quietly(to_close)

    def close(self) -> None:
        """关闭当前及已退休的 provider（会话被删除/淘汰时调用）。"""
        with self._provider_lock:
            providers: List[BaseProvider] = []
            seen: set = set()
            for provider in [self.provider] + list(self._retired_providers):
                if provider is not None and id(provider) not in seen:
                    seen.add(id(provider))
                    providers.append(provider)
            self._retired_providers.clear()
        for provider in providers:
            self._close_provider_quietly(provider)

    @staticmethod
    def _close_provider_quietly(provider: BaseProvider) -> None:
        closer = getattr(provider, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception as exc:  # noqa: BLE001 - closing must not raise
                _log.warning("jarvis: provider close failed: %s", exc)

    @staticmethod
    def _ensure_chat_policy() -> None:
        """注册贾维斯 agent 低风险动作授权规则（幂等）。

        policy engine 内置规则全是 DENY（唯一 allow 是 human sovereignty，
        要求 actor.type == "human"）。agent 主体在 scope=L1 下没有任何 allow
        路径（default_deny 是 L7，被 scope filter 排除后落到 NOT_APPLICABLE）。
        这条规则补齐：agent 主体执行 LOW 风险动作（对话等）→ allow。
        """
        engine = get_policy_engine()
        engine.register_rule(
            PolicyRule(
                id="jarvis_agent_low_risk_allow",
                name="Jarvis Agent Low-Risk Allow",
                description="贾维斯 agent 主体可执行低风险动作（如对话）",
                conditions=[
                    PolicyCondition("actor.type", PolicyOperator.EQ, "agent"),
                    PolicyCondition("action.name", PolicyOperator.IN, ["chat"]),
                ],
                action=PolicyAction.ALLOW,
                scope=PolicyScope.L1,
                precedence=50,
            )
        )

    def _quota_authorize_kwargs(self, message: str) -> Dict[str, Any]:
        """Real cost/quota inputs for the policy quota rule (``chat`` gate).

        Estimates the worst-case spend of the turn about to be made -- prompt
        size plus the model's declared maximum output -- and hands it to
        ``economy_inputs``, which prices it against the real per-model price
        and the real ``COST`` quota. Anything genuinely unknown comes back
        *omitted*, never as a fabricated zero (see ``economy_inputs``); the
        policy decision then records the rule as an unapplied control.

        This is on the authorization path, so it must not raise: prompt
        estimates go through :func:`estimate_tokens` (the single project-wide
        implementation) over externally-sourced data, never raw ``len()``.
        """
        tokens_in = max(
            1,
            estimate_tokens(self.system_prompt)
            + _history_token_count(self.history)
            + estimate_tokens(message),
        )
        tokens_out = _declared_max_output_tokens(self.provider)
        inputs = economy_inputs(
            principal=self.audit_principal,
            model=getattr(self.provider, "model", None),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
        )
        # Remember exactly what the guard evaluated so the turn can be charged
        # the same number once it completes (see ``_commit_turn``). When the
        # model is unpriced there is no ``estimated_cost`` key, and we then
        # record nothing rather than inventing a 0.
        self._turn_estimated_cost = inputs.get("estimated_cost")
        self._turn_quota_available = (inputs.get("resource") or {}).get("available")
        return inputs

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #
    def _new_turn(self) -> str:
        """开一轮：轮次 +1、生成 correlation id、绑定 trace。

        网关的建流前闸门（``preflight_chat``）与 ``chat`` / ``chat_stream``
        必须共用它：轮次号与 correlation id 只能由一处产生，否则同一轮会出现
        两个编号、审计与响应也对不上。
        """
        self.turn += 1
        correlation_id = uuid.uuid4().hex[:16]
        self.last_turn_correlation_id = correlation_id
        self.last_turn_retry_notice = None
        # P0-2：新一轮开始，上一轮的预存标记复位（未走到 _commit_turn 的
        # 轮次也不得把旧标记带进新轮次）。
        self._presaved_turn = None
        # 把本轮回话 id 透传到能力层日志（供追踪"哪一轮触发了哪些 kernel action"）。
        TraceContext.set(correlation_id=correlation_id)
        return correlation_id

    def _on_retry_notice(self, notice: str) -> None:
        """provider 重试回调（非流式路径）：记录本轮正在重试，供网关外发。"""
        self.last_turn_retry_notice = str(notice or "") or None
        self._log.info(
            "chat retry notice turn=%s notice=%s", self.turn, notice
        )

    def _authorize_chat(self, message: str, *, phase: str) -> Optional[Dict[str, Any]]:
        """跑一次对话授权；拒绝时写审计并返回可直接外发的拒绝结果。

        ``phase`` 是拒绝发生的**位置**，用于把两类拒绝分清楚：

        * ``pre_stream``   —— 建流之前被拒（网关物理返回 402/403，没有 SSE）；
        * ``during_stream``—— SSE 已建立后的兜底复查被拒（只能走 ``done`` 帧）；
        * ``stream_direct``—— 直接消费 ``chat_stream`` 生成器（CLI/测试）时被拒；
        * ``non_stream``   —— ``POST /v1/chat`` 的拒绝。

        放行返回 ``None``；拒绝返回与 ``chat()`` 同构的结果（含 ``reply`` /
        ``reason`` / ``correlation_id``），由调用方决定走 HTTP 还是事件流。
        """
        decision = self.policy.authorize(
            "chat", risk_level="LOW", **self._quota_authorize_kwargs(message)
        )
        if decision.is_allowed:
            return None
        denial_reason = _denial_reason(decision)
        denial_message = (
            BUDGET_DENIAL_MESSAGE
            if denial_reason == BUDGET_DENIAL_REASON
            else PERMISSION_DENIAL_MESSAGE
        )
        correlation_id = self.last_turn_correlation_id
        self.last_turn_status = "denied"
        self.last_turn_error = denial_message
        self.last_turn_reason = denial_reason
        self.last_turn_technical_detail = None
        log_event(
            AuditEventType.ACCESS_DENIED,
            principal_id=self.audit_principal,
            scope=AuditScope.L1,
            outcome="deny",
            details={
                "turn": self.turn,
                "action": "chat",
                "reason": denial_reason,
                # 拒绝发生在建流前还是流中：审计与日志用同一个标签，便于
                # 排查"用户说没建流，日志却是 done 帧"这类口径错位。
                "phase": phase,
                "estimated_cost": self._turn_estimated_cost,
                "available": self._turn_quota_available,
            },
            correlation_id=correlation_id,
        )
        self._log.info(
            "chat turn denied phase=%s reason=%s correlation=%s",
            phase, denial_reason, correlation_id,
        )
        return {
            "reply": denial_message,
            "status": "denied",
            "reason": denial_reason,
            "turn": self.turn,
            "correlation_id": correlation_id,
            "agent": self.principal,
        }

    def preflight_chat(self, message: str) -> Optional[Dict[str, Any]]:
        """建流前的授权闸门（网关在返回 ``StreamingResponse`` 之前调用）。

        返回 ``None`` 表示已放行，且本轮 turn/correlation 已经就绪 —— 后续
        必须用 ``chat_stream(..., turn_prepared=True)``，不能再开一轮。
        返回 dict 表示已拒绝（已写 ACCESS_DENIED 审计），网关据此物理返回
        402/403，**不建立事件流**。
        """
        self._new_turn()
        return self._authorize_chat(message, phase="pre_stream")

    @observe("JarvisAssistant.chat")
    def _local_no_model_reply(self, message: str) -> Optional[str]:
        """没配模型时的本地兜底：只接“记下来/提醒我 + 具体时间”的提醒请求。

        没配模型时聊天本应只回“没配模型”提示，但开场示例自己就是
        “记下来：明天早上提醒我开会”——那句话按提示走是死路（走查 F13）。
        这里用确定性解析（``src/tasks/reminder_time.py``，与提醒接口同一
        套）把这类请求排成**真提醒**（经排程器到点触发，F15 已修好），
        不经过模型、不编时间。

        * 时间能唯一确定 → 建提醒，返回一句确认；
        * 触发词明确、时间含糊（“明天提醒我开会”）→ 返回解析器的反问，
          让用户补具体时间，而不是回“没配模型”的死路；
        * 其余消息、或兜底本身出错 → 返回 None，走原来的“没配模型”提示。
          兜底绝不能把聊天搞坏：任何意外都静默让位。
        """
        provider = self.provider
        if provider is None:
            return None
        if not isinstance(provider, MockProvider) and not any(
            isinstance(inner, MockProvider)
            for inner in getattr(provider, "_providers", ()) or ()
        ):
            return None
        text = (message or "").strip()
        if not text or not any(
            trigger in text for trigger in _LOCAL_REMINDER_TRIGGERS
        ):
            return None
        try:
            from ..tasks.reminder_time import NeedsClarification
            from ..tasks.reminders import get_reminder_service, read_account_timezone
        except Exception:  # noqa: BLE001 - 兜底不可用时静默让位
            return None
        cleaned = _LOCAL_REMINDER_PREFIX_RE.sub("", text, count=1)
        user_id = self.audit_principal or self.principal
        try:
            created = get_reminder_service().create(
                user_id, cleaned, tz=read_account_timezone(user_id)
            )
        except NeedsClarification as exc:
            # 真在等 Hughes 补具体时间：记待澄清，轮末发
            # USER_INPUT_REQUIRED（mascot-waiting），回复后解除。
            self._note_clarification(str(exc))
            return str(exc)
        except Exception as exc:  # noqa: BLE001 - 兜底失败不挡聊天
            self._log.warning("本地提醒兜底失败，走原来没配模型提示：%s", exc)
            return None
        title = str(created.get("title") or "提醒")
        repeat = str(created.get("repeat") or "once")
        if repeat in ("daily", "weekly"):
            when = str(created.get("human_time") or "")
        else:
            when = str(created.get("time_text") or created.get("human_time") or "")
        return f"记下了：{when}提醒你{title}。到点会弹出来，点「知道了」就行。"

    def chat(
        self, message: str, *, attachments: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """处理一条用户消息，返回结构化结果（回复 + 状态 + 审计）。

        链路：授权 → 生成 → 记忆 → 审计。任一步的失败都诚实登记。
        """
        correlation_id = self._new_turn()

        # 1. 授权（policy kernel，default-deny）。
        denial = self._authorize_chat(message, phase="non_stream")
        if denial is not None:
            return denial
        # W1: 真实聊天开始 -> thinking（带权威 agent_id）。
        self._clear_pending_clarification()
        self._emit_avatar("msg.sent", turn=getattr(self, "turn", 0))

        # 2-3. 构建 messages（system + 历史 + 当前）+ 生成（真实 LLM / mock）。
        #    构建也放进 try：历史裁剪超出模型窗口时抛 ``ContextBudgetExceeded``
        #    （带 ``upstream_kind=context_length_exceeded``），要按统一的失败文案
        #    与 ``reason`` 收口，而不是冒成 500。
        _gen_started = time.perf_counter()
        reason: Optional[str] = None
        technical_detail: Optional[str] = None
        try:
            local_reply = self._local_no_model_reply(message)
            if local_reply is not None:
                reply = local_reply
                status = "completed"
                error_text: Optional[str] = None
            else:
                messages = self._build_messages(message)
                reply = self._generate_with_tools(messages)
                status = "completed"
                error_text = None
        except ProviderTruncatedError as exc:
            # 非流式：内容真实但没说完。保留已产出的正文，状态必须是
            # truncated（不是 completed），并附上中文提示。
            _log_llm_call_failure(
                self._log,
                exc,
                self.provider,
                correlation_id=correlation_id,
                duration_ms=(time.perf_counter() - _gen_started) * 1000.0,
            )
            reply = exc.partial_text or TRUNCATED_RESPONSE_MESSAGE
            status = "truncated"
            error_text = TRUNCATED_RESPONSE_MESSAGE
            reason = "truncated"
            technical_detail = technical_detail_for(exc)
        except Exception as exc:  # 真实失败，诚实返回，不伪造
            # 原始异常只进日志/诊断；用户侧与状态字段只保留中性中文说明。
            _log_llm_call_failure(
                self._log,
                exc,
                self.provider,
                correlation_id=correlation_id,
                duration_ms=(time.perf_counter() - _gen_started) * 1000.0,
            )
            # 错误文案按失败类型分开：空回复不是网络问题，断流不是彻底失败，
            # 超时更不该让用户去查 API Key。
            failure_text = user_facing_failure(
                exc, model=getattr(self.provider, "model", None)
            )
            reply = failure_text
            status = "error"
            error_text = failure_text
            reason = _turn_failure_reason(exc)
            technical_detail = technical_detail_for(exc)

        self.last_turn_status = status
        self.last_turn_error = error_text
        self.last_turn_reason = reason
        self.last_turn_technical_detail = technical_detail

        # 4-5. 记忆 + 会话落盘 + 审计（chat / chat_stream 共用）。
        self._commit_turn(
            message, reply, correlation_id, status, attachments=attachments
        )
        # W1: 本轮真实终态 -> completed / error / idle(truncated)；
        # 有待澄清问题时完成轮进 waiting_for_input 等用户回复。
        self._finish_avatar_turn(status, reply)

        return {
            "reply": reply,
            "status": status,
            "turn": self.turn,
            "correlation_id": correlation_id,
            "agent": self.principal,
        }

    def chat_stream(
        self,
        message: str,
        *,
        turn_prepared: bool = False,
        cancel_token: Optional[TurnCancelToken] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ):
        """流式处理一条消息：逐 token yield，收尾时落盘记忆 + 审计。

        与 ``chat`` 走同一条授权链路（policy → 生成 → 记忆 → 审计），生成阶段
        改为逐 token 产出。生成器既 yield ``str``（逐 token），也 yield ``dict``
        （工具调用事件，``{"type": "tool", "name": ..., "args": ..., "output": ...}``），
        供 SSE / 前端渲染工具卡片。生成器是惰性的：SSE / CLI 消费时才真正执行。

        ``turn_prepared=True``：网关已经在建流前跑过 ``preflight_chat``（轮次与
        correlation id 已就绪）。这里仍会**再授权一次**，但只作为兜底 —— 等会话
        锁期间额度可能被别的会话花光。兜底被拒时只能走 ``done`` 帧（SSE 已建立）。

        ``cancel_token``：客户端断开时由网关置位。生成器在每个 token / 每个工具轮
        之间检查它，命中后按「用户中断」收口（不记失败、不写记忆、不记成功），
        让``serialized_turn`` 的锁尽快归还给下一条请求。
        """

        def _cancelled() -> bool:
            return cancel_token is not None and cancel_token.cancelled

        if not turn_prepared:
            # 没有前置闸门（CLI / 测试直接消费生成器）：沿用原有的流中判定。
            self._new_turn()
        self._log.debug("ENTER JarvisAssistant.chat_stream turn=%s", self.turn)

        # 1. 授权（policy kernel，default-deny）。兜底路径与前置闸门同源。
        denial = self._authorize_chat(
            message, phase="during_stream" if turn_prepared else "stream_direct"
        )
        if denial is not None:
            yield denial["reply"]
            return
        # W1: 真实聊天开始 -> thinking（带权威 agent_id）。
        self._clear_pending_clarification()
        self._emit_avatar("msg.sent", turn=getattr(self, "turn", 0))

        # P0-2 乐观保存 backstop：网关已在 event_stream 里预存时
        # _presaved_turn 已置位，这里不再重复；直接消费生成器（无 preflight）
        # 时在这里先写 user turn，流中断也不丢用户消息。拒绝轮次不预存
        # （授权检查在上面，已拒绝的直接返回）。
        if self._presaved_turn is None:
            self._presave_user_turn(message, attachments=attachments)

        # 本轮 turn / correlation 可能由 preflight_chat 提前开好。
        correlation_id = self.last_turn_correlation_id

        # 没配模型时的本地兜底（与 chat() 同一条）：能确定性解析的提醒请
        # 求直接排成真提醒，不经过模型；其余消息返回 None，走原来的流式生成。
        local_reply = self._local_no_model_reply(message)
        if local_reply is not None:
            yield local_reply
            self.last_turn_status = "completed"
            self.last_turn_error = None
            self.last_turn_reason = None
            self.last_turn_technical_detail = None
            self._commit_turn(
                message, local_reply, correlation_id, "completed",
                attachments=attachments,
            )
            # 与 chat() 同口径：本地澄清反问进 waiting_for_input，
            # 否则 task.done（mascot-waiting 修流式绕过）。
            self._finish_avatar_turn("completed", local_reply)
            self._log.info("EXIT chat_stream status=completed")
            return

        # 2. 构建 messages（system + 历史 + 当前）。
        messages = self._build_messages(message)

        # 3. 流式生成 + 工具调用 loop。每轮逐 token yield；命中工具时 yield
        #    结构化工具事件（前端据此渲染工具卡片）；最后一轮强制为纯文本
        #    回复（不再检测工具，防 LLM 死循环）。
        final_reply = ""
        status = "completed"
        error_text: Optional[str] = None
        reason: Optional[str] = None
        technical_detail: Optional[str] = None
        round_chunks: List[str] = []
        _gen_started = time.perf_counter()
        try:
            for round_idx in range(MAX_TOOL_ROUNDS + 1):
                if _cancelled():
                    status = "interrupted"
                    reason = "client_disconnected"
                    break
                round_chunks = []
                # W1: 进入真实生成轮 -> working。
                self._emit_avatar("plan.done", turn=getattr(self, "turn", 0))
                stream_call = getattr(self.provider, "stream_with_retry", None)
                if callable(stream_call):
                    stream = (
                        stream_call(
                            messages,
                            cancel_token=cancel_token,
                            route_grade=self.route_grade,
                            static_system_prefix=self.system_prompt,
                        )
                        if cancel_token is not None
                        else stream_call(
                            messages,
                            route_grade=self.route_grade,
                            static_system_prefix=self.system_prompt,
                        )
                    )
                else:
                    stream = self.provider.chat_stream(
                        messages,
                        route_grade=self.route_grade,
                        static_system_prefix=self.system_prompt,
                    )
                for item in stream:
                    if _cancelled():
                        # 客户端已离开：不再消费 token，也不把半截内容当完整回答。
                        status = "interrupted"
                        reason = "client_disconnected"
                        final_reply = "".join(round_chunks)
                        break
                    if isinstance(item, dict):
                        # provider 的可见反馈（例如"正在重试"）：直接透传给
                        # 前端，不计入回复正文。
                        yield item
                        continue
                    round_chunks.append(item)
                    yield item
                if _cancelled():
                    # provider 可能因取消而"正常返回"（关闭上游流后迭代结束）。
                    # 这同样属于客户端断开，不能把已收到的半截内容判成 completed。
                    status = "interrupted"
                    reason = "client_disconnected"
                    final_reply = "".join(round_chunks)
                    break
                if status == "interrupted":
                    break
                round_reply = "".join(round_chunks)
                final_reply = round_reply

                if round_idx == MAX_TOOL_ROUNDS:
                    break  # 已达工具轮上限，强制收口为纯文本轮。

                tool_call = parse_tool_call(round_reply)
                if tool_call is None:
                    break  # 纯文本回复，结束。
                if _cancelled():
                    # 不再发起有副作用的新工具调用（已跑完的保持原样）。
                    status = "interrupted"
                    reason = "client_disconnected"
                    break
                tool_name, args = tool_call
                tool_output = self._execute_tool(tool_name, args)
                self._note_tool_output(tool_output)
                yield {
                    "type": "tool",
                    "name": tool_name,
                    "args": args,
                    "output": tool_output,
                    # 工具 JSON 原文：前端据此从流式内容里精确剥离工具调用片段。
                    "raw": round_reply,
                }
                messages.append({"role": "assistant", "content": round_reply})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"[工具 {tool_name} 结果]\n"
                            f"{_tool_feedback_text(tool_name, tool_output)}"
                        ),
                    }
                )
        except ProviderTruncatedError as exc:
            # 流式：已 yield 的 token 是真内容，必须保留；但不能算 completed，
            # 也不能把提示文案塞进正文（由 done 帧的 truncated/error 表达）。
            status = "truncated"
            _log_llm_call_failure(
                self._log,
                exc,
                self.provider,
                correlation_id=correlation_id,
                duration_ms=(time.perf_counter() - _gen_started) * 1000.0,
            )
            error_text = TRUNCATED_RESPONSE_MESSAGE
            final_reply = "".join(round_chunks) if round_chunks else exc.partial_text
            reason = "truncated"
            technical_detail = technical_detail_for(exc)
        except ProviderStreamIncompleteError as exc:
            if _cancelled():
                # 取消导致的"断流"不是上游故障：不写失败日志、不给错误文案。
                status = "interrupted"
                reason = "client_disconnected"
                final_reply = "".join(round_chunks)
                error_text = None
                technical_detail = None
            else:
                # 已收到的 token 是真内容，必须保留；但这一轮不能算 completed：
                # 上游没有给出结束标记，用户看到的是一段没有结尾的回答。
                status = "incomplete"
                _log_llm_call_failure(
                    self._log,
                    exc,
                    self.provider,
                    correlation_id=correlation_id,
                    duration_ms=(time.perf_counter() - _gen_started) * 1000.0,
                )
                error_text = user_facing_failure(
                    exc, model=getattr(self.provider, "model", None)
                )
                final_reply = "".join(round_chunks) if round_chunks else error_text
                reason = "stream_incomplete"
        except Exception as exc:  # 真实失败，诚实返回，不伪造
            if _cancelled():
                # 关闭上游流通常会让阻塞的读取抛异常；这属于主动取消，不是失败。
                status = "interrupted"
                reason = "client_disconnected"
                final_reply = "".join(round_chunks)
                error_text = None
                technical_detail = None
            else:
                status = "error"
                # 原始异常只写日志；用户侧与事件流都只看到中性中文说明。
                _log_llm_call_failure(
                    self._log,
                    exc,
                    self.provider,
                    correlation_id=correlation_id,
                    duration_ms=(time.perf_counter() - _gen_started) * 1000.0,
                )
                failure_text = user_facing_failure(
                    exc, model=getattr(self.provider, "model", None)
                )
                error_text = failure_text
                final_reply = failure_text
                reason = _turn_failure_reason(exc)
                technical_detail = technical_detail_for(exc)
                yield final_reply

        self.last_turn_status = status
        self.last_turn_error = error_text
        self.last_turn_reason = reason
        self.last_turn_technical_detail = technical_detail
        # 4-5. 记忆 + 会话落盘 + 审计（共用 _commit_turn）。
        self._commit_turn(
            message, final_reply, correlation_id, status, attachments=attachments
        )
        # W1: 本轮真实终态 -> completed / error / idle(中断·截断)；
        # 有待澄清问题时完成轮进 waiting_for_input 等用户回复。
        self._finish_avatar_turn(status, final_reply)
        self._log.info("EXIT chat_stream status=%s", status)

    # ------------------------------------------------------------------ #
    # 内部
    # ------------------------------------------------------------------ #
    def _generate_with_tools(self, messages: List[Dict[str, str]]) -> str:
        """生成回复，并在 LLM 请求工具时执行真实工具、把结果喂回。

        协议：LLM 需要查询系统信息时输出 ``{"tool": ..., "args": {...}}``，
        主控解析后执行工具、把结果作为下一条 user 消息喂回，直到 LLM 输出
        纯文本回复（或达到 ``MAX_TOOL_ROUNDS`` 上限防死循环）。
        """
        for _ in range(MAX_TOOL_ROUNDS):
            # W1: 进入真实生成轮 -> working。
            self._emit_avatar("plan.done", turn=getattr(self, "turn", 0))
            chat_call = getattr(self.provider, "chat_with_retry", None)
            if callable(chat_call):
                # 非流式路径没有 SSE 通道：把"正在重试"经回调写到本轮状态上，
                # 由网关放进响应体的 notice 字段（流式路径由 provider yield）。
                reply = chat_call(
                    messages,
                    on_retry=self._on_retry_notice,
                    route_grade=self.route_grade,
                    static_system_prefix=self.system_prompt,
                )
            else:
                reply = self.provider.chat(
                    messages,
                    route_grade=self.route_grade,
                    static_system_prefix=self.system_prompt,
                )
            tool_call = parse_tool_call(reply)
            if tool_call is None:
                return reply
            tool_name, args = tool_call
            tool_output = self._execute_tool(tool_name, args)
            self._note_tool_output(tool_output)
            # 把工具调用与结果加入上下文，继续生成最终回复。
            messages.append({"role": "assistant", "content": reply})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"[工具 {tool_name} 结果]\n"
                        f"{_tool_feedback_text(tool_name, tool_output)}"
                    ),
                }
            )
        return reply

    def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Any:
        """按工具名查找并执行，返回结构化结果（含失败信息，不抛异常）。

        ``output`` 直接返回 dict/list/scalar，让 SSE 与下游可以按 JSON 解析；
        绝不把 ``str(result.output)`` 的 Python repr 抛给调用方。

        P0-6 工具权限（执行闸）：本会话有 Bot 工具名单时，名单外的工具
        一律返回 ``forbidden`` 明确拒绝，不执行、不透传给注册表。

        急停单点闸（V1.0 封版必修，架构建议 §3.2）：治理急停/全局暂停
        在位时全部工具调用返回 ``blocked``，不执行。语义定版：停自主
        执行 + 工具调用（副作用面），Owner 本人纯文本聊天可继续——本闸
        只拦工具分发，不拦生成。其余执行面逐点接线为有记录例外
        （覆盖清单见 governance_control.EXECUTION_SURFACE_COVERAGE）。
        """
        from .governance_control import execution_blocked, track_inflight

        blocked = execution_blocked()
        if blocked is not None:
            return {
                "success": False,
                "status": "blocked",
                "error": (
                    "急停/暂停中，工具执行已被治理闸拒绝"
                    f"（{blocked.get('blocked_by') or 'blocked'}）："
                    f"{blocked.get('reason') or ''}"
                ),
            }
        for tool in self._tool_list:
            if tool.name == tool_name:
                allowed = getattr(self, "allowed_tools", None)
                if (
                    allowed is not None
                    and tool.name not in allowed
                    and tool.tool_id not in allowed
                ):
                    return {
                        "success": False,
                        "status": "forbidden",
                        "error": f"该 Bot 未被授权调用工具: {tool_name}",
                    }
                # MCP 授权执行闸（优先7）：按本轮员工+Space 新鲜复核，
                # 未分配员工拿不到、撤销后下一次调用即拒，不等缓存淘汰。
                if tool.tool_id.startswith("mcp.") and \
                        tool.tool_id not in self._authorized_mcp_tool_ids():
                    return {
                        "success": False,
                        "status": "forbidden",
                        "error": (
                            f"该员工未被授权使用 MCP 工具: {tool_name}"
                            "（server 未分配给该员工/Space 或已撤销）"),
                    }
                # Hermes 参数强制转换在权限/审批闸之前：批准所见与
                # 审批指纹即转换后真正执行的入参（vault_ref 未声明字段
                # 不转换，注入明文在闸后加入、永不转换）。
                if isinstance(args, dict):
                    from src.integrations.hermes.arg_coercion import (
                        coerce_tool_args,
                    )

                    args = coerce_tool_args(tool.schema, args)
                # W1 权限中心双轴闸：执行前 evaluate。denied 拦截；
                # requires_approval 生成审批请求并暂停该操作（不
                # 执行，批准后重试凭一次性凭据放行）；保留边界
                # 必审批。未配置员工 compat 放行非保留操作，
                # 不锁死现有功能（见 permission_center.runtime_gate）。
                from src.permission_center import runtime_gate
                from src.permission_center.runtime_gate import check_tool

                # 保险库运行时取用（vault-runtime）：args 声明
                # vault_ref 时，权限闸看剥掉引用的参数（引用本身
                # 不是保留操作声明）；闸放行后才解析注入，批准
                # 消费只发生在真执行前。flag 关时原样透传旧行为。
                from .vault_runtime import (
                    VAULT_REF_KEY,
                    current_agent_space,
                    inject_vault_refs_claimed,
                    parse_vault_refs,
                    preflight_vault_execution,
                    scrub_secrets,
                    vault_is_locked,
                    vault_runtime_enabled,
                )

                vault_refs = None
                gate_args = args if isinstance(args, dict) else {}
                if vault_runtime_enabled() and isinstance(args, dict) \
                        and VAULT_REF_KEY in args:
                    try:
                        vault_refs = parse_vault_refs(args)
                    except ValueError as exc:
                        return {
                            "success": False,
                            "status": "forbidden",
                            "error": f"保险库引用非法，拒绝执行：{exc}",
                            "code": "vault_ref_invalid",
                        }
                    gate_args = {
                        k: v for k, v in args.items()
                        if k != VAULT_REF_KEY
                    }
                bot_row = getattr(self, "bot_row", None)
                session_space = (
                    str(bot_row.get("space_id") or "")
                    if isinstance(bot_row, dict) else None
                )
                if vault_refs:
                    # 两单顺序定版（vault-write-order）+ claim 收口
                    # （vault-chat-atomic）：peek 工具闸 -> 预检保险
                    # 库 -> claim 工具批准 -> claim 保险库批准注入
                    # -> 执行前批量 finalize。任一暂停/竞态失败
                    # release 恢复已认领批准，任一单拒绝/过期重试
                    # 只重建该单，另一单批准原样保留；崩溃遗留
                    # claim 租约过期对账恢复，重复提交复用同单。
                    runtime_gate.reconcile_claims()
                    peek = check_tool(
                        self._avatar_agent_id(), tool.name,
                        tool_id=tool.tool_id, args=gate_args, peek=True,
                    )
                    if peek["decision"] == "deny":
                        return {
                            "success": False,
                            "status": "forbidden",
                            "error": (
                                f"权限中心拦截工具 {tool_name}："
                                f"{peek.get('reason') or '权限未授予'}"
                            ),
                            "permission_gate": peek,
                        }
                    if peek.get("claim_in_progress"):
                        # 在途重复提交：复用同一工具单暂停，不建
                        # 保险库单、不刷新卡。
                        peek_request = peek.get("approval_request") or {}
                        return {
                            "success": False,
                            "status": "awaiting_approval",
                            "code": "tool_approval_claimed",
                            "error": (
                                f"工具 {tool_name} 已批准并在执行中，"
                                "重复提交复用同一审批单，不重复建卡；"
                                "稍后重试同一操作即可。"),
                            "approval_request_id":
                                peek_request.get("request_id"),
                            "approval_order": ["vault", "tool"],
                            "claim_in_progress": True,
                        }
                    if session_space is not None and \
                            current_agent_space(
                                self._avatar_agent_id()) != session_space:
                        # 员工已迁 Space：旧会话 Space 的保险库批准
                        # 不消费、工具批准不烧、不建新单；刷新会话
                        # 后按新 Space 预检建单，工具批准仍可复用。
                        return {
                            "success": False,
                            "status": "awaiting_approval",
                            "code": "vault_space_moved",
                            "error": (
                                "员工已迁移 Space，旧 Space 审批不"
                                "消费；请刷新会话后重试同一操作，"
                                "将按新 Space 重新审批保险库使用。"),
                            "approval_order": ["vault", "tool"],
                        }
                    vault_pause = preflight_vault_execution(
                        args, agent_id=self._avatar_agent_id(),
                        space_id=session_space, tool_name=tool.name)
                    if vault_pause is not None:
                        peek_request = peek.get("approval_request") or {}
                        return {
                            **vault_pause,
                            "approval_order": ["vault", "tool"],
                            "tool_approval_status": peek["decision"],
                            "tool_approval_request_id":
                                peek_request.get("request_id"),
                        }
                gate = check_tool(
                    self._avatar_agent_id(), tool.name,
                    tool_id=tool.tool_id,
                    args=gate_args,
                    # vault 两单：工具批准只 claim 占位，注入失败
                    # release 恢复，不再竞态烧单。
                    claim=bool(vault_refs),
                )
                if gate["decision"] == "deny":
                    return {
                        "success": False,
                        "status": "forbidden",
                        "error": (
                            f"权限中心拦截工具 {tool_name}："
                            f"{gate.get('reason') or '权限未授予'}"
                        ),
                        "permission_gate": gate,
                    }
                if gate["decision"] == "awaiting_approval":
                    request = gate.get("approval_request") or {}
                    return {
                        "success": False,
                        "status": "awaiting_approval",
                        "error": (
                            f"工具 {tool_name} 已暂停，等待 Hughes 审批"
                            f"（{gate.get('reason') or '审批策略要求请示'}）；"
                            "批准后重试同一操作即可执行。"
                        ),
                        "approval_request_id": request.get("request_id"),
                        "permission_gate": gate,
                        # 带 vault_ref 时走到这里说明保险库批准已在位
                        # 且未消费；工具单批准后重试同一操作即可。
                        **({"vault_status": "approved",
                            "approval_order": ["vault", "tool"]}
                           if vault_refs else {}),
                    }
                # tool_running 由 E 线 notify_tool_started 单点发出
                # （集成去重：W1 _emit_avatar tool.start 已移除）。
                # 工具表是跨会话共享的：``system_status`` 需要看到"当前这一轮"
                # 的 turn/history，因此把 assistant 放进上下文中，执行完即还原
                # （保留外层上下文，避免嵌套调用时被清空）。
                token = _TURN_CONTEXT.set(self)
                from ..avatar_state_adapters import (
                    notify_tool_finished,
                    notify_tool_started,
                )

                # 闸已放行：解析 vault_ref 并注入执行参数副本。
                # 未批准 -> 建/复用审批暂停（不执行）；明文只进
                # exec_args 内存，原 args 不变（SSE/LLM/历史所见）。
                exec_args = args
                secret_values: list = []
                sensitive_keys = None
                claim_ids: list = []
                tool_claim = gate.get("approval_claim") or {}
                if tool_claim.get("claim_id"):
                    claim_ids.append(tool_claim["claim_id"])
                if vault_refs:
                    injected, secret_values, vault_error, \
                        vault_claim_ids = inject_vault_refs_claimed(
                            args, vault_refs,
                            agent_id=self._avatar_agent_id(),
                            space_id=session_space,
                            tool_name=tool.name,
                        )
                    if vault_error is not None:
                        # 注入竞态失败（被锁/批准被别处消费/过期/
                        # 迁 Space）：release 工具 claim，批准恢复
                        # 复用同一单，不烧单不丢单。
                        released = runtime_gate.release_claims(
                            claim_ids,
                            agent_id=self._avatar_agent_id(),
                            reason="vault_inject_failed")
                        return {
                            **vault_error,
                            "approval_order": ["vault", "tool"],
                            "tool_approval_request_id":
                                tool_claim.get("request_id"),
                            "tool_approval_released": bool(released),
                        }
                    claim_ids.extend(vault_claim_ids)
                    exec_args = injected
                    sensitive_keys = [
                        ref["inject_as"] for ref in vault_refs]
                    # 执行前最后复核：claim 后被锁/权限被撤/迁
                    # Space 一律 release 两单，不执行不烧单。
                    recheck = check_tool(
                        self._avatar_agent_id(), tool.name,
                        tool_id=tool.tool_id, args=gate_args,
                        peek=True)
                    moved = session_space is not None and \
                        current_agent_space(
                            self._avatar_agent_id()) != session_space
                    if vault_is_locked() or moved or \
                            recheck["decision"] == "deny":
                        runtime_gate.release_claims(
                            claim_ids,
                            agent_id=self._avatar_agent_id(),
                            reason="pre_execute_recheck_failed")
                        code = ("vault_locked" if vault_is_locked()
                                else "vault_space_moved" if moved
                                else "permission_revoked")
                        return {
                            "success": False,
                            "status": "forbidden",
                            "code": code,
                            "error": (
                                "执行前复核未通过（保险库锁定/员工"
                                "迁移 Space/权限变更），两单批准已"
                                "恢复未消费；处理后重试同一操作"
                                "即可复用。"),
                            "approval_order": ["vault", "tool"],
                            "tool_approval_request_id":
                                tool_claim.get("request_id"),
                            "tool_approval_released": True,
                        }
                    # 批量 finalize（全有全无）：此后工具真正执行，
                    # 失败/崩溃为 at-most-once 不自动重跑；finalize
                    # 失败（claim 已被对账恢复）绝不执行，release
                    # 其余后重试复用批准。
                    _fin = runtime_gate.finalize_claims_detailed(
                        claim_ids,
                        agent_id=self._avatar_agent_id())
                    if not _fin["ok"]:
                        runtime_gate.release_claims(
                            claim_ids,
                            agent_id=self._avatar_agent_id(),
                            reason="claim_finalize_failed")
                        if _fin["outcome"] in (
                                "already_finalized",
                                "already_completed"):
                            # 重复 finalize：执行权只发过一次，
                            # 不重复执行、不冒充批准已恢复。
                            return {
                                "success": False,
                                "status": "forbidden",
                                "code": ("approval_claim_"
                                         "already_finalized"),
                                "error": (
                                    "审批已 finalize（工具已执行或"
                                    "执行中），重复提交不重复执行；"
                                    "如需再执行请重新发起并重新"
                                    "审批。"),
                                "approval_order": ["vault", "tool"],
                                "tool_approval_request_id":
                                    tool_claim.get("request_id"),
                                "tool_approval_released": False,
                            }
                        return {
                            "success": False,
                            "status": "awaiting_approval",
                            "code": "approval_claim_expired",
                            "error": (
                                "审批认领已过期并恢复，工具未执行；"
                                "重试同一操作即可复用原批准。"),
                            "approval_order": ["vault", "tool"],
                            "tool_approval_request_id":
                                tool_claim.get("request_id"),
                            "tool_approval_released": True,
                        }
                notify_tool_started(self._avatar_agent_id(), tool.name)
                try:
                    # 在途登记：同步工具调用不可取消，急停在此期间
                    # 触发时状态面显示「停止请求中」直到本调用返回。
                    from src.kernels.memory import memory_space_context

                    with track_inflight("tool_dispatch", cancellable=False), \
                            memory_space_context(session_space):
                        # B-11：工具执行期绑定会话 Space，kernel 记忆
                        # 读写只在该 Space 内（search_memory 等）。
                        result = self.tools.execute(
                            tool.tool_id, exec_args,
                            principal_id=self.audit_principal,
                            correlation_id=self.last_turn_correlation_id or None,
                            sensitive_input_keys=sensitive_keys,
                        )
                except Exception as exc:
                    if claim_ids:
                        runtime_gate.complete_claims(
                            claim_ids,
                            agent_id=self._avatar_agent_id())
                    notify_tool_finished(
                        self._avatar_agent_id(), tool.name, success=False)
                    if secret_values and any(
                            v and v in str(exc) for v in secret_values):
                        # 异常文本含注入明文：脱敏后以中性异常抛出，
                        # 明文不进上层日志/聊天。
                        raise RuntimeError(scrub_secrets(
                            str(exc), secret_values)) from None
                    raise
                finally:
                    _TURN_CONTEXT.reset(token)
                if claim_ids:
                    runtime_gate.complete_claims(
                        claim_ids, agent_id=self._avatar_agent_id())
                notify_tool_finished(
                    self._avatar_agent_id(), tool.name,
                    success=bool(result.success))
                if result.success:
                    # 工具若回显注入明文，返回前脱敏（注册表已脱
                    # 一次，此处为分发层兜底，SSE/LLM/历史永不见）。
                    return scrub_secrets(
                        coerce_tool_output(result.output), secret_values)
                return {
                    "success": False,
                    "status": "failed",
                    "error": scrub_secrets(
                        str(result.error), secret_values),
                }
        return {
            "success": False,
            "status": "unknown_tool",
            "error": f"未知工具: {tool_name}",
        }

    def adopt_presaved_turn(self, turn_no: int) -> None:
        """认领一条即时保存的轮次（Wave 3 P1(b)）。

        ``POST /v1/chat/presave`` 已把 user 行写库（状态 pending）时，
        流式请求不再另开一轮、不再重复写 user 行：轮次号回到 presave
        的那一轮，``_presaved_turn`` 置位后 :meth:`_commit_turn` 只补
        assistant 行（并把 user 行状态翻成轮次终态）。
        """
        self.turn = int(turn_no)
        self._presaved_turn = int(turn_no)

    def _presave_user_turn(
        self,
        message: str,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """P0-2 乐观保存：先写 user turn，再流式生成 assistant turn。

        只在轮次已打开（``_new_turn`` / preflight 之后）调用；写失败即抛
        ``ConversationStoreError``，调用方按 503 处理，不让生成先跑起来
        再发现历史写不进去。写完记下 ``_presaved_turn``，``_commit_turn``
        见到它时只补 assistant 行。
        """
        turn_no = int(self.turn)
        self._conv_store.append(
            self.principal,
            turn_no,
            "user",
            message,
            owner_principal=self.audit_principal,
            attachments=list(attachments or []),
        )
        self._presaved_turn = turn_no

    def _commit_turn(
        self, message: str, reply: str, correlation_id: str, status: str,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """落盘一轮对话：记忆 kernel + 会话存储 + 审计 hash-chain。

        顺带把本轮花费记账进 ``COST`` 配额 —— 否则配额的 ``used`` 永远是 0，
        成本护栏只在配额被人为设紧时才有意义（见
        ``docs/QUOTA-ACCOUNTING-DESIGN.md``）。

        P0-2：``interrupted``（客户端断开）既不是成功也不是失败：不记账、
        不写记忆，但**要写历史**——user 行已乐观保存（或现在补写），
        assistant 行以 ``status='interrupted'`` + 已生成的 partial 文本
        落盘，前端据此标“未完成，可重发”，状态本身可恢复（重发续聊）。
        ``error`` 轮次仍不写 assistant 行（失败轮次不进历史的原口径），
        但 user 行已预存的不撤回。
        """
        # 先取走预存标记：无论本轮走到哪个分支，下一轮都不得复用它。
        presaved_turn = self._presaved_turn
        self._presaved_turn = None
        # ``truncated`` 是"内容真实但没说完"：照常落盘/记账（token 确实被上游
        # 消耗了，正文也确实产出了），但审计结果单独记为 truncated，不记成功。
        if status in ("completed", "truncated", "interrupted"):
            if status in ("completed", "truncated"):
                self._account_turn_spend()
            # 失败轮次不进入历史、不写会话存储、不写记忆：否则用户会在下一轮
            # 上下文里反复看到失败文案，而"这次没拿到回复"并不属于对话内容。
            self.history.append({"role": "user", "content": message})
            self.history.append({"role": "assistant", "content": reply})
            if presaved_turn is not None:
                # P0-2：user 行已乐观保存，只补 assistant 行（同轮次号）。
                self._conv_store.append(
                    self.principal,
                    int(presaved_turn),
                    "assistant",
                    reply,
                    owner_principal=self.audit_principal,
                    status=status,
                )
                # Wave 3 P1(b)：presave 的 user 行状态从 pending 翻成轮次
                # 终态（completed/truncated/interrupted），与 P0-2 旧行
                # 口径一致；翻转失败不否决已落盘的对话（best-effort）。
                try:
                    self._conv_store.mark_user_turn_status(
                        self.principal, int(presaved_turn), status
                    )
                except Exception as exc:  # noqa: BLE001 - 状态翻转是附属写
                    self._log.warning(
                        "evt=presave.status_flip_failed principal=%s "
                        "turn=%s error=%s",
                        self.principal,
                        presaved_turn,
                        exc,
                    )
            else:
                # user/assistant 两行一次事务写入 + 一条审计：此前两次 append 各自
                # commit 并各写一条审计，把一轮里的固定落盘成本翻倍且没有额外语义。
                self._conv_store.append_turn(
                    self.principal,
                    self.turn,
                    message,
                    reply,
                    owner_principal=self.audit_principal,
                    assistant_status=status,
                    attachments=list(attachments or []),
                )
            if status in ("completed", "truncated"):
                # MEM-005：把滑出 240 条窗口的消息增量折进持久化摘要，避免早期
                # 约束（预算/期限/禁用词）在长会话里彻底消失。
                try:
                    self._conv_store.summarize_overflow(
                        self.principal, CONTEXT_SOURCE_MESSAGES
                    )
                except Exception as exc:  # noqa: BLE001 - 摘要失败不否决已保存的对话
                    self._log.warning(
                        "evt=context.summary_update_failed principal=%s error=%s",
                        self.principal,
                        exc,
                    )
                try:
                    _bot_row = getattr(self, "bot_row", None)
                    _turn_space = (
                        str(_bot_row.get("space_id") or "")
                        if isinstance(_bot_row, dict) else ""
                    )
                    self.memory.store(
                        f"turn:{self.principal}:{self.turn}",
                        {"user": message, "assistant": reply},
                        tags={"conversation", "assistant:jarvis"},
                        # B-11：Bot 会话的轮次记忆落该 Bot 的 Space；
                        # 无 Bot 的账号级会话落 global_legacy 桶。
                        space_id=_turn_space,
                    )
                except Exception as exc:  # noqa: BLE001
                    # 会话正文已经提交成功：memory 只是附属索引，失败不能把整轮
                    # 报成失败，否则用户重试会写出重复轮次。这里只留警告，正文仍
                    # 可从 conversation_store 读回。
                    _log.warning(
                        "memory store failed after conversation committed "
                        "(principal=%s turn=%s): %s",
                        self.principal,
                        self.turn,
                        exc,
                    )
        # 事件类型按结果如实选择：
        # - completed → ACCESS_ALLOWED（授权通过且本轮成功）
        # - interrupted → STATE_CHANGE + outcome="interrupted"（用户中断，不是失败）
        # - 否则（生成失败等）→ STATE_CHANGE + outcome="error"
        #
        # 修复（2026-09-11）：此前非 completed 分支错误地记为 POLICY_EVAL，
        # 导致一次「生成失败」被读成「策略评估失败」，并在驾驶舱 breakdown 里
        # 形成虚假的 `policy_eval:error` 计数。生成失败与策略无关，如实记为
        # 状态变更即可。
        if status == "completed":
            event_type = AuditEventType.ACCESS_ALLOWED
            outcome = "allow"
        elif status == "truncated":
            # 不是成功：如实记成"被长度上限截断"，避免驾驶舱把它算成完成。
            event_type = AuditEventType.STATE_CHANGE
            outcome = "truncated"
        elif status == "interrupted":
            event_type = AuditEventType.STATE_CHANGE
            outcome = "interrupted"
        else:
            event_type = AuditEventType.STATE_CHANGE
            outcome = "error"
        # 跨模型 failover 后，真正消耗额度的是"实际应答"的那家：优先取
        # provider 记录的 last_served_owner，而不是链路里的主模型归属。
        key_owner = str(
            getattr(self.provider, "last_served_owner", "")
            or getattr(self.provider, "owner_principal", "")
            or self.audit_principal
        )
        details = {
            "turn": self.turn,
            "action": "chat",
            "chars_in": len(message),
            "chars_out": len(reply),
            # 与账本对齐：账本按 key_owner 记费、按 actor 记用量；
            # 审计在同一 correlation_id 下注明 Key 归属与实际调用账号，
            # 使"根借用子账号 Key"在审计页也能对上账本。
            "key_owner_account_id": key_owner,
            "effective_account_id": self.audit_principal,
        }
        if status == "interrupted":
            details["reason"] = "client_disconnected"
        log_event(
            event_type,
            principal_id=self.audit_principal,
            scope=AuditScope.L1,
            outcome=outcome,
            details=details,
            correlation_id=correlation_id,
        )

    def _account_turn_spend(self) -> None:
        """Charge the completed turn's spend to the ``COST`` quota.

        Best effort by design: accounting must never break or delay a turn that
        already succeeded. A failure is warned about (never swallowed silently)
        and the turn still completes -- the alternative would turn a
        bookkeeping hiccup into a user-visible outage.

        Nothing is recorded when the model is unpriced: there is no honest
        number to charge, and recording 0 would be a lie that leaves the guard
        just as blind as before.
        """
        cost = getattr(self, "_turn_estimated_cost", None)
        if not cost:
            return
        try:
            from ..kernels.resource import ResourceType, get_resource_manager

            manager = get_resource_manager()
            owner = self.audit_principal
            own_quotas = [
                q
                for q in manager.get_all_quotas(owner)
                if q.resource_type == ResourceType.COST
            ]
            if not own_quotas:
                owner = "system"
            if not manager.account_spend(ResourceType.COST, float(cost), owner):
                _log.warning(
                    "quota accounting: no COST quota to charge for principal=%r "
                    "(cost=%.6f); the spend was not recorded",
                    self.audit_principal,
                    cost,
                )
        except Exception:  # pragma: no cover - defensive
            _log.warning(
                "quota accounting failed for principal=%r (cost=%.6f); "
                "the turn still completed",
                getattr(self, "principal", "?"),
                cost,
                exc_info=True,
            )

    def _build_messages(self, message: str) -> List[Dict[str, str]]:
        """拼出给 provider 的 messages：system + 裁剪后的历史 + 当前输入。

        system 段由三部分组成（按优先级叠加）：
        1. ``DEFAULT_SYSTEM_PROMPT``（人格 + 能力边界）
        2. 工具描述段（``build_tool_prompt``）
        3. KAREN 用户画像摘要（如果存在）—— 让 LLM 按真实偏好/背景个性化回复

        历史不再按固定条数截断（固定 20 条与模型真实窗口无关）：改由
        ``context_budget.trim_history`` 按模型上下文窗口算 token 预算，保留
        最近 6 轮、最低 2 轮；system 段与当前这一句永不裁，被裁掉的早期历史
        折成确定性摘要挂回 system 段。装不下时抛 ``ContextBudgetExceeded``
        （``upstream_kind=context_length_exceeded``），调用方按「对话太长」收口。
        """
        from .personal_context import get_personal_context

        system_content = self.system_prompt
        pcm = get_personal_context()
        # 仅在真的有画像时注入：summarize() 对空画像也返回兜底说明串，
        # 直接拼接会给 system prompt 塞入无意义噪声。
        if pcm.has_profile(self.profile_principal):
            summary = pcm.summarize(self.profile_principal)
            system_content += (
                "\n\n## 用户画像（来自 KAREN Personal Intelligence）\n" + summary
            )

        # 记忆召回注入（验收 D2）：/v1/memory/entries 与聊天同源——
        # 本轮问题相关的本人记忆条目直接进上下文，模型不用先猜要调
        # 工具才「记得」。只召回 audit_principal 本人条目（不聚合
        # 子树），相关性阈值见 recall_entries_for_owners；失败降级
        # 不打断对话。
        try:
            from src.gateway.account_memory import recall_entries_for_owners

            owner = str(self.audit_principal or "")
            if owner.startswith("user-"):
                owner = owner[len("user-"):]
            _bot_row = getattr(self, "bot_row", None)
            _recall_space = (
                str(_bot_row.get("space_id") or "")
                if isinstance(_bot_row, dict) else None
            )
            recalled = (
                recall_entries_for_owners(
                    [owner], message, limit=5,
                    # B-11：Bot 会话只召回该 Space 记忆；账号级
                    # 会话保持 owner 旧口径。
                    space_id=_recall_space or None,
                )
                if owner
                else []
            )
            # Hermes 有界精选渲染（默认开）：注入形旧条目只从上下文
            # 剔除（数据不删），整块字符有界，不再无界拼接召回文本；
            # kernel 精选层（Space 内 global）同块渲染，无内容即无变化。
            from src.integrations.hermes.bounded_memory import (
                MemoryScope as _CuratedScope,
                bound_curated_texts,
                curated_render,
                parse_curated,
            )

            _curated = ""
            if _recall_space:
                try:
                    from src.kernels.memory import get_memory_kernel

                    _curated = curated_render(
                        get_memory_kernel(), space_id=_recall_space,
                        scope=_CuratedScope.GLOBAL,
                    )
                except Exception:  # noqa: BLE001 - 精选层故障不打断对话
                    _curated = ""
            _block = bound_curated_texts(
                [entry.get("text") for entry in recalled]
                + parse_curated(_curated)
            )
            if _block:
                system_content += (
                    "\n\n## 与本轮问题相关的记忆（主人此前记下的）\n"
                    + _block
                    + "\n回答时以这些记忆为准；没有提到的不要编造。"
                )
        except Exception:  # noqa: BLE001 - 召回失败不打断对话
            pass

        # 机主纠错规矩（S3-2 纠错回路）：主助手注入全局规矩；针对单个
        # Bot 的规矩在该 Bot 的 Agent.execute 处注入（见
        # src/ai/correction_rules.py）。每轮动态读取，撤销立即失效。
        try:
            from .correction_rules import correction_rules_block

            rules_block = correction_rules_block("")
            if rules_block:
                system_content += "\n\n" + rules_block
        except Exception:  # noqa: BLE001 - 规矩注入失败不打断对话（模块内已记日志）
            pass

        window_tokens, window_source = resolve_context_window(
            # ModelConfig 目前没有 context_window 字段（由模型配置线负责），
            # 先把 None 传进去：解析顺序退化为「内置家族表 → 保守 8192」。
            configured=None,
            provider=str(getattr(self.provider, "name", "") or ""),
            model=str(getattr(self.provider, "model", "") or ""),
        )
        # MEM-005：超出 240 条窗口的早期历史由持久化分层摘要兜底；摘要读取
        # 失败只降级（不阻断本轮对话），但会记 warn 方便定位。
        early_summary = ""
        if self._conv_store is not None:
            try:
                early_summary = self._conv_store.get_summary(self.principal)
            except Exception as exc:  # noqa: BLE001
                self._log.warning(
                    "evt=context.summary_load_failed principal=%s error=%s",
                    self.principal,
                    exc,
                )
        plan = trim_history(
            self.history,
            window_tokens=window_tokens,
            system_text=system_content,
            current_message=message,
            keep_recent_turns=DEFAULT_KEEP_RECENT_TURNS,
            window_source=window_source,
            early_summary=early_summary,
        )
        # 可观测性：裁剪发生时留一条结构化日志，便于用户反馈"它怎么忘了我前面
        # 说的"时回查是不是被裁掉了。只记计数与预算，不打印任何消息内容。
        if plan.dropped_turns:
            self._log.info(
                "evt=context.trim principal=%s kept_turns=%s dropped_turns=%s "
                "dropped_messages=%s estimated_tokens=%s window_tokens=%s source=%s",
                self.principal,
                plan.kept_turns,
                plan.dropped_turns,
                plan.dropped_messages,
                plan.estimated_tokens,
                plan.window_tokens,
                plan.window_source,
            )
        else:
            self._log.debug(
                "evt=context.keep principal=%s kept_turns=%s estimated_tokens=%s "
                "window_tokens=%s source=%s",
                self.principal,
                plan.kept_turns,
                plan.estimated_tokens,
                plan.window_tokens,
                plan.window_source,
            )
        # S3-4 GOV 凭据守卫（数据分级派活文书 / 第十三节凭据纪律）：
        # 凭据永不进模型上下文——发往 provider 前逐条清洗消息内容，
        # 命中的凭据串替换为脱敏标记；只记命中计数，绝不记原文。
        try:
            from .governance_control import scrub_credentials

            scrubbed_messages: List[Dict[str, str]] = []
            total_hits = 0
            for entry in plan.messages:
                content = entry.get("content")
                if isinstance(content, str) and content:
                    cleaned, findings = scrub_credentials(content)
                    total_hits += len(findings)
                    entry = {**entry, "content": cleaned}
                scrubbed_messages.append(entry)
            if total_hits:
                self._log.warning(
                    "evt=governance.credential_scrub principal=%s hits=%s",
                    self.principal,
                    total_hits,
                )
            return scrubbed_messages
        except Exception:  # noqa: BLE001 - 守卫异常不打断对话
            return plan.messages

    def reset(self) -> None:
        """清空会话历史（记忆与身份保留）。"""
        self.history = []
        self.turn = 0
        self._conv_store.clear(self.principal)

    def stats(self) -> Dict[str, Any]:
        """返回当前会话统计（含 provider / 记忆 / 审计）。"""
        return {
            "principal": self.principal,
            "provider": self.provider.__class__.__name__,
            "model": getattr(self.provider, "model", "unknown"),
            "turn": self.turn,
            "history_messages": len(self.history),
        }
