"""按模型上下文窗口规划历史裁剪（纯函数，无 I/O、无模型调用）。

背景：``JarvisAssistant`` 过去只按固定条数（20 条）截断历史，与模型真实
窗口无关——长对话在 128k 模型上被过早丢掉，短窗口模型又会把必然 400 的
超长 prompt 直接发给上游。这里把"留多少历史"改成按 token 预算计算：

* system 提示与**当前这一句**永不裁剪；
* 历史按"轮"（user + 后续 assistant）裁剪，不会留下孤立 assistant；
* 保留最近 ``keep_recent_turns`` 轮，最低 ``min_recent_turns`` 轮；
* 被裁掉的早期历史生成**确定性摘要**（每条消息首句），不调用模型；
  未来要接模型摘要时，把 ``summarize`` 回调传进来即可，本模块不感知 provider。

窗口预算 = ``window - output_reserve - system - current``。输出预留默认
``max(1024, 10% 窗口)``，避免把窗口全部塞给输入、导致模型没有空间回答。

窗口来源优先级：环境变量 ``JARVIS_CONTEXT_WINDOW`` > 模型配置显式值 >
内置模型家族表 > 保守 8192。环境变量只接受 2048–1,000,000 的整数，非法值
回落并打 warn（不影响启动）。

判定唯一权威是 TS 核心
``sidecar/src/context-budget-judgement.ts``
（双引擎 267A 真移植，判定形态 Paperclip MIT
validators，IPC ``context.budget``）：窗口来源
优先、确定性摘要分层去重截断、轮次分组与预算
装填、最低轮次强制拟合、摘要合并截断与超限
判定。此前 Python 判定已删，本模块只做旧序
分阶段探针适配保旧序短路：env 读取解析、
configured/provider/model 探针、消息角色与
内容探针、逐轮成本探针、摘要候选探针。
typed facts 进 IPC（outcome 枚举、数值、
比较/真值布尔、探针错误源、下标与长度），
system/current/history/摘要原文、provider/
model 原文与异常原文不进 IPC 本地回填，
estimate_tokens 计数、句切与关键事实正则、
等值/真值比较留 Python 数据面。旧 API 无
Space 主张，走 global_legacy 信封。核心不可用
上抛 fail-closed，绝不本地编造判定。生产
调用方 ai/jarvis 对话裁剪、ai/conversation_store
确定性摘要。

怪癖保：env 窗口胜 config 胜已知家族胜保守
默认、非法 env 回落告警；关键事实先于对话
要点收集、去重按完整带标签文本；历史从最新
轮往前装、最低轮次逐条强制拟合、early_summary
抑制 summarize 回调。收窄登记：evil 强制/
等值/hash/真值钩子留 Python 探针按旧序执行，
str 子类 hash/eq 钩子不超出适配器精确字符串
探针复现，int 子类算术钩子不超出数值探针，
非法 env 告警在探针后发出、内容逐字一致。
"""

from __future__ import annotations

import logging
import os
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger("jarvis.ai.context_budget")

from src.common.budget_value import (  # noqa: E402
    context_window_or_none,
    count_or_none,
    seq_tag_or_empty,
    text_or_empty,
)
from src.common.context_value import (  # noqa: E402
    exact_text, verdict_indices, verdict_int)

#: 未知模型时的保守窗口：宁可早一点摘要，也不要发一个必然 400 的 prompt。
DEFAULT_WINDOW_TOKENS = 8192
#: 环境变量覆盖（启动前设置即可吃到更大的上下文，不必等配置字段落地）。
CONTEXT_WINDOW_ENV = "JARVIS_CONTEXT_WINDOW"
#: 环境变量允许范围：低于 2048 连输出预留都放不下，高于 1M 基本是手误。
MIN_CONTEXT_WINDOW_TOKENS = 2048
MAX_CONTEXT_WINDOW_TOKENS = 1_000_000
#: 最近轮次上限 / 下限（一轮 = user + 其后的 assistant 消息）。
DEFAULT_KEEP_RECENT_TURNS = 6
MIN_RECENT_TURNS = 2
#: 输出预留：至少 1024 token，或窗口的 10%（取大者）。
MIN_OUTPUT_RESERVE_TOKENS = 1024
OUTPUT_RESERVE_RATIO = 0.10
#: 确定性摘要的字符上限（中文按 1 字≈1 token，800 字以内）。
SUMMARY_MAX_CHARS = 800
#: 单条消息首句的长度上限，避免一条消息把摘要占满。
SUMMARY_SENTENCE_MAX_CHARS = 120

#: 关键事实提示：早期约束/数字/否定条件不能只靠"首句"规则保留。
#: MEM-005 实测：``我要做一个个人记账工具。预算只有三百元。`` 的首句规则会把
#: 预算整句吃掉；这里对每个消息逐句扫描，命中提示的句子进「关键事实」层。
_KEY_FACT_HINTS = re.compile(
    r"预算|金额|价格|费用|上限|下限|总共|一共|元|块钱|万元|"
    r"不要|不能|禁止|别|必须|务必|只能|只允许|不允许|"
    r"截止|期限|deadline|目标|要求|偏好|喜欢|讨厌|"
    r"地址|电话|日期|时间|账号|密码|版本|规则|约束|记住|"
    r"必须用|改用|替换|删除|保留",
    re.IGNORECASE,
)
_SENTENCE_BREAK = re.compile(r"(?<=[。！？!?\n])|(?<=\.)\s+")


def _split_sentences(text: Any, *, max_chars: int = SUMMARY_SENTENCE_MAX_CHARS) -> list[str]:
    """按中英文句末标点/换行切句，压成单行并逐句截断。"""
    text = exact_text(text)
    if text is None or not text.strip():
        return []
    normalized = " ".join(text.split())
    pieces = [part.strip() for part in _SENTENCE_BREAK.split(normalized) if part.strip()]
    return [piece[:max_chars] for piece in pieces]


#: 已知模型家族前缀探针表（窗口数值判定在 TS 核心，
#: 按 "provider model" 小写串做前缀包含探针，旧序不变）。
_KNOWN_WINDOW_PREFIXES = (
    "gpt-4.1",
    "gpt-4o",
    "gpt-4-turbo",
    "claude",
    "deepseek",
    "gemini",
    "qwen",
    "moonshot",
    "kimi",
    "llama",
    "mistral",
    "ollama",
    "local",
)


class ContextBudgetExceeded(RuntimeError):
    """窗口连「system + 当前这一句」（外加最低轮次）都装不下。

    ``upstream_kind`` 与上游的上下文超限同码：``user_facing_failure`` /
    流式 ``done`` 帧据此给出「对话太长，请新开会话或分段发送」，而不是
    「请检查密钥与网络」。
    """

    upstream_kind = "context_length_exceeded"

    def __init__(self, *, window_tokens: int, needed_tokens: int):
        self.window_tokens = window_tokens
        self.needed_tokens = needed_tokens
        super().__init__(
            f"对话太长：仅系统提示与当前输入就约 {needed_tokens} token，"
            f"超过模型窗口 {window_tokens}。"
        )


@dataclass(frozen=True)
class TrimResult:
    """一次裁剪的完整结论（既给 provider 用，也给日志/测试看）。"""

    messages: list[dict[str, str]]
    kept_turns: int
    dropped_turns: int
    dropped_messages: int
    estimated_tokens: int
    prompt_budget_tokens: int
    window_tokens: int
    window_source: str
    summary: str
    summary_tokens: int


def estimate_tokens(text: Any) -> int:
    """粗估文本 token 数。

    启发式：CJK 等非 ASCII 字符按 1 字 ≈ 1 token，ASCII 按 4 字符 ≈ 1 token。
    这是**上界倾向**的估算（不同 tokenizer 有差异），用于预算而不是计费；
    非字符串（损坏的历史条目）按 0 计。

    **全项目唯一的 token 估算实现**：裁剪预算、配额拦截、用量账本与知识库
    注入都必须调用这里，不得再写 ``len(text) // 4`` 之类的第二套口径。
    双引擎分工：计数是数据面探针留 Python，预算判定在 TS 核心。
    """
    text = exact_text(text)
    if text is None or not text:
        return 0
    wide_chars = 0
    ascii_chars = 0
    for ch in text:
        if ord(ch) < 128:
            ascii_chars += 1
        else:
            wide_chars += 1
    return wide_chars + (ascii_chars + 3) // 4


def _judge(method: str, facts: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.context_budget_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge(method, GLOBAL_SPACE, facts)
    if type(verdict) is not dict:
        raise TypeError("context budget verdict rejected")
    if verdict.get("action") == "raise":
        # Exact bounded source: evil/secret source text was
        # echoed into the TypeError (c).
        source = exact_text(verdict.get("source"), 64) or ""
        if source in errors:
            raise errors[source]
        raise TypeError(
            "context budget probe failed without a captured error")
    return verdict



class _ContextBudgetProbe:
    """Legacy-order probe state: facts for the TS
    core and captured probe errors. Probing stops
    at the first potential refusal or probe error,
    exactly where legacy would have raised."""

    def __init__(self) -> None:
        self.facts: dict[str, Any] = {
            "stop": None, "error_source": None}
        self.errors: dict[str, BaseException] = {}

    @property
    def stopped(self) -> bool:
        return self.facts["stop"] is not None

    def error(self, source: str, exc: BaseException) -> None:
        self.facts["stop"] = "error"
        self.facts["error_source"] = source
        self.errors[source] = exc

    def judge(self, method: str) -> dict[str, Any]:
        return _judge(method, self.facts, self.errors)


def resolve_context_window(
    *,
    configured: int | None = None,
    provider: str = "",
    model: str = "",
) -> tuple[int, str]:
    """解析模型窗口，返回 ``(窗口, 来源)``。

    来源顺序：``env``（``JARVIS_CONTEXT_WINDOW``，唯一能"不改代码就调大"的入口）
    → ``config``（用户/模型配置显式值，且 > 0）→ ``known``（内置家族表）
    → ``default``（保守 8192）。环境变量是覆盖语义，优先级高于配置；
    ModelConfig 目前没有 ``context_window`` 字段，调用方可先传 ``None``。
    判定在 TS 核心；本适配按旧序探针并在首个潜在定案处停探。
    """
    configured = context_window_or_none(
        configured, MAX_CONTEXT_WINDOW_TOKENS)
    provider = exact_text(provider, 256) or ""
    model = exact_text(model, 256) or ""
    probe = _ContextBudgetProbe()
    env_value: int | None = None
    raw = ""
    stage = "env_probe"
    try:
        raw = (os.environ.get(CONTEXT_WINDOW_ENV) or "")[:128].strip()
        if not raw:
            probe.facts["env_state"] = "absent"
        else:
            try:
                value = int(raw)
            except (TypeError, ValueError):
                probe.facts["env_state"] = "not_integer"
            else:
                if value < MIN_CONTEXT_WINDOW_TOKENS or \
                        value > MAX_CONTEXT_WINDOW_TOKENS:
                    probe.facts["env_state"] = "out_of_range"
                else:
                    probe.facts["env_state"] = "ok"
                    env_value = value
        if probe.facts["env_state"] != "ok":
            stage = "configured_probe"
            is_int = isinstance(configured, int)
            probe.facts["configured_is_int"] = is_int
            positive = bool(configured > 0) if is_int else False
            probe.facts["configured_positive"] = positive
            if not (is_int and positive):
                stage = "provider_probe"
                haystack = f"{provider or ''} {model or ''}".lower()
                hits: list[bool] = []
                for prefix in _KNOWN_WINDOW_PREFIXES:
                    hit = prefix in haystack
                    hits.append(hit)
                    if hit:
                        break
                probe.facts["prefix_hits"] = hits
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(stage, exc)
    verdict = probe.judge("resolve_context_window")
    warn = verdict.get("warn")
    if warn == "not_an_integer":
        logger.warning(
            "evt=context.window.invalid env=%s reason=not_an_integer "
            "action=fallback",
            CONTEXT_WINDOW_ENV,
        )
    elif warn == "out_of_range":
        logger.warning(
            "evt=context.window.invalid env=%s reason=out_of_range "
            "min=%s max=%s action=fallback",
            CONTEXT_WINDOW_ENV,
            MIN_CONTEXT_WINDOW_TOKENS,
            MAX_CONTEXT_WINDOW_TOKENS,
        )
    source = exact_text(verdict.get("source"), 32)
    if source == "env" and env_value is not None:
        return env_value, "env"
    if source == "config" and configured is not None:
        return configured, "config"
    window = verdict_int(verdict.get("window"),
                         MIN_CONTEXT_WINDOW_TOKENS,
                         MAX_CONTEXT_WINDOW_TOKENS)
    if source not in ("known", "default") or window is None:
        raise TypeError("context budget verdict rejected")
    return window, source


def _first_sentence(text: Any, *, max_chars: int = SUMMARY_SENTENCE_MAX_CHARS) -> str:
    """取第一条句子（中英文句末标点 + 换行），并压成单行。"""
    text = exact_text(text)
    if text is None or not text.strip():
        return ""
    normalized = " ".join(text.split())
    cut = len(normalized)
    for index, ch in enumerate(normalized):
        if ch in "。！？!?\n":
            cut = index + 1
            break
        if ch == "." and (
            index + 1 >= len(normalized) or normalized[index + 1] in " \t"
        ):
            cut = index + 1
            break
    return normalized[:cut][:max_chars]


def deterministic_summary(
    messages: Sequence[dict[str, str]],
    *,
    max_chars: int = SUMMARY_MAX_CHARS,
) -> str:
    """被裁消息 → 确定性分层摘要（不调用模型）。

    MEM-005：旧实现只取每条消息**首句**，像「我要做记账工具。预算只有三百元。」
    这种第二句才是关键约束的内容会被整句吃掉。这里分两层：

    * 【关键事实】逐句扫描约束/数字/否定/期限等提示词，优先保留；
    * 【对话要点】再补每条消息首句，维持原有可读性；
    * 每条摘要带 ``[#seq]`` 前缀（若调用方提供 seq），可回溯到原始消息。

    分层/去重/截断判定在 TS 核心；本适配按旧序
    探针候选（标签/句切/提示词/首句），原文不进 IPC。
    """
    if not isinstance(messages, (list, tuple)):
        return ""
    messages = [m for m in messages if isinstance(m, dict)]
    judged_max = count_or_none(max_chars, 100_000)
    max_chars = SUMMARY_MAX_CHARS if judged_max is None else judged_max
    probe = _ContextBudgetProbe()
    candidates: list[dict[str, Any]] = []
    texts: list[str] = []
    eq_ids: dict[str, int] = {}
    stage = "summary_probe"
    seen: set = set()
    used = 0
    has_parts = False

    def _tag(message: dict[str, str]) -> str:
        return seq_tag_or_empty((message or {}).get("seq"))

    def _append(layer: str, msg: int, text: str) -> bool:
        # Staging simulation in legacy order so probe
        # errors and inner-loop breaks land exactly
        # where legacy raised/stopped; the verdict
        # itself is recomputed by the TS core from
        # the recorded candidate facts.
        nonlocal used, has_parts
        exact = str.__str__(text)
        eq = eq_ids.setdefault(exact, len(eq_ids))
        candidates.append({
            "layer": layer, "msg": msg, "eq": eq,
            "len": len(text)})
        texts.append(text)
        if exact in seen:
            return True
        remaining = max_chars - used - (1 if has_parts else 0)
        if remaining <= 0:
            return False
        part = text[:remaining]
        if not part:
            return False
        seen.add(exact)
        has_parts = True
        used += len(part) + 1
        return used < max_chars

    try:
        for msg, message in enumerate(messages):
            tag = _tag(message or {})
            for sentence in _split_sentences(
                    (message or {}).get("content", "")):
                if _KEY_FACT_HINTS.search(sentence):
                    if not _append("key", msg, tag + sentence):
                        break
        for msg, message in enumerate(messages):
            tag = _tag(message or {})
            sentence = _first_sentence(
                (message or {}).get("content", ""))
            if sentence and (tag + sentence) not in seen:
                if not _append("plain", msg, tag + sentence):
                    break
        probe.facts["candidates"] = candidates
        if isinstance(max_chars, int):
            probe.facts["max_chars_kind"] = "int"
            probe.facts["max_chars_value"] = str(
                int.__int__(max_chars))
        elif isinstance(max_chars, float):
            probe.facts["max_chars_kind"] = "float"
            probe.facts["max_chars_value"] = max(
                -1e308, min(1e308, max_chars))
        else:
            probe.facts["max_chars_kind"] = "int"
            probe.facts["max_chars_value"] = "0"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(stage, exc)
        probe.facts["candidates"] = candidates
    verdict = probe.judge("deterministic_summary")
    if verdict.get("action") == "raise_slice_type":
        raise TypeError(
            "slice indices must be integers or None or "
            "have an __index__ method")
    key_parts: list[str] = []
    plain_parts: list[str] = []
    parts = verdict.get("parts")
    if type(parts) is not list or len(parts) > len(texts):
        raise TypeError("context budget verdict rejected")
    for part in parts:
        if type(part) is not dict:
            raise TypeError("context budget verdict rejected")
        index = verdict_int(part.get("i"), 0, max(len(texts) - 1, 0)) \
            if texts else None
        take = verdict_int(part.get("take"), 0, 100_000)
        layer = exact_text(part.get("layer"), 16)
        if index is None or take is None \
                or layer not in ("key", "plain"):
            raise TypeError("context budget verdict rejected")
        text = texts[index][:take]
        if layer == "key":
            key_parts.append(text)
        else:
            plain_parts.append(text)
    sections: list[str] = []
    if key_parts:
        sections.append("【关键事实】" + "；".join(key_parts))
    if plain_parts:
        sections.append("【对话要点】" + "；".join(plain_parts))
    return "".join(sections)


def trim_history(
    history: Sequence[dict[str, str]],
    *,
    window_tokens: int,
    system_text: str,
    current_message: str,
    keep_recent_turns: int = DEFAULT_KEEP_RECENT_TURNS,
    min_recent_turns: int = MIN_RECENT_TURNS,
    early_summary: str = "",
    summarize: Callable[[list[dict[str, str]]], str] | None = None,
    window_source: str = "",
) -> TrimResult:
    """按 token 预算裁剪历史，返回可直接发给 provider 的 messages。

    永不裁剪：``system_text``、``current_message``。
    裁剪顺序：从最新轮往前装，最多 ``keep_recent_turns`` 轮；若预算内不足
    ``min_recent_turns`` 轮，则强制保留最近的 ``min_recent_turns`` 轮。单条超大
    消息（例如 12000 字的助手回复）会把自己的整轮撑爆，此时整轮逐条收：放不下
    的单条进摘要，每轮至少保住 user 提问；连提问都放不下才抛
    ``ContextBudgetExceeded``（提前给出"对话太长"文案，而不是让上游 400）。

    ``early_summary``：外部算好的摘要（例如未来的模型滚动摘要）优先；
    否则用 ``summarize`` 回调（可选，用于接模型摘要）；再否则用确定性摘要。

    分组/装填/拟合/摘要合并截断判定在 TS 核心；
    本适配按旧序分阶段探针，原文不进 IPC。
    """
    judged_window = context_window_or_none(
        window_tokens, MAX_CONTEXT_WINDOW_TOKENS)
    if judged_window is None:
        raise ValueError("window_tokens must be a positive integer")
    window_tokens = judged_window
    system_text = exact_text(system_text)
    current_message = exact_text(current_message)
    if system_text is None or current_message is None:
        raise ValueError("system/current text must be text")
    if summarize is not None and not callable(summarize):
        raise ValueError("summarize must be callable")
    if not isinstance(history, (list, tuple)):
        raise ValueError("history must be a list of messages")
    if count_or_none(keep_recent_turns, 10_000) is None or \
            count_or_none(min_recent_turns, 10_000) is None:
        raise ValueError("turn counts must be non-negative integers")
    early_summary = exact_text(early_summary) or ""
    window_source = exact_text(window_source, 64) or ""
    probe = _ContextBudgetProbe()
    stage = "window_probe"
    items: list[Any] = []
    second_items: list[Any] = []
    try:
        window = max(1, int(window_tokens))
        reserve = max(
            MIN_OUTPUT_RESERVE_TOKENS,
            int(window * OUTPUT_RESERVE_RATIO))
        budget = window - reserve
        stage = "base_probe"
        base_tokens = estimate_tokens(system_text) + \
            estimate_tokens(current_message)
        room = budget - base_tokens
        probe.facts.update({
            "window": str(window), "reserve": str(reserve),
            "budget": str(budget), "base": str(base_tokens),
            "room": str(room)})
        if base_tokens <= budget:
            stage = "history_probe"
            item_facts: list[dict[str, Any]] = []
            turns: list[list[int]] = []
            for index, item in enumerate(history):
                items.append(item)
                if not isinstance(item, dict):
                    item_facts.append(
                        {"is_dict": False, "role_is_user": None})
                    continue
                role = text_or_empty(item.get("role"), 32)
                if not turns:
                    item_facts.append(
                        {"is_dict": True, "role_is_user": None})
                    turns.append([index])
                else:
                    is_user = role == "user"
                    item_facts.append(
                        {"is_dict": True, "role_is_user": is_user})
                    if is_user:
                        turns.append([index])
                    else:
                        turns[-1].append(index)
            probe.facts["items"] = item_facts
            stage = "selection_probe"
            costs: dict[str, int] = {}
            keep_values: list[Any] = []
            selected: list[list[int]] = []
            used_tokens = 0
            for turn in reversed(turns):
                keep = max(0, keep_recent_turns)
                keep_values.append(
                    min(keep, 1e308) if isinstance(keep, float)
                    else int(keep) if isinstance(keep, bool)
                    else keep)
                if len(selected) >= keep:
                    break
                turn_tokens = 0
                for index in turn:
                    cost = estimate_tokens(
                        items[index].get("content"))
                    costs[str(index)] = cost
                    turn_tokens += cost
                if used_tokens + turn_tokens > room:
                    break
                selected.insert(0, turn)
                used_tokens += turn_tokens
            probe.facts["costs"] = costs
            probe.facts["keep_values"] = keep_values
            stage = "required_probe"
            required_raw = max(0, min_recent_turns)
            probe.facts["required_raw"] = (
                min(required_raw, len(turns) + 1)
                if isinstance(required_raw, float)
                else int(required_raw)
                if isinstance(required_raw, bool)
                else required_raw)
            required = min(required_raw, len(turns))
            fit_costs: dict[str, int] = {}
            if len(selected) < required:
                stage = "fit_probe"
                forced = turns[-required:] if required else []
                fitted: list[list[int]] = []
                fitted_tokens = 0
                fit_failed = False
                for turn in forced:
                    kept_turn: list[int] = []
                    for index in turn:
                        cost = estimate_tokens(
                            items[index].get("content"))
                        fit_costs[str(index)] = cost
                        if fitted_tokens + cost <= room:
                            kept_turn.append(index)
                            fitted_tokens += cost
                    if not kept_turn:
                        fit_failed = True
                        break
                    fitted.append(kept_turn)
                if fit_failed:
                    stage = "minimal_probe"
                    minimal = 0
                    for turn in forced:
                        if turn:
                            minimal += estimate_tokens(
                                items[turn[0]].get("content"))
                    probe.facts["minimal"] = str(minimal)
                else:
                    selected = fitted
                    used_tokens = fitted_tokens
            probe.facts["fit_costs"] = fit_costs
            kept_indices = {
                index for turn in selected for index in turn}
            stage = "second_pass_probe"
            second_is_dict: list[bool] = []
            dropped_messages: list[Any] = []
            for index, item in enumerate(history):
                second_items.append(item)
                is_dict = isinstance(item, dict)
                second_is_dict.append(is_dict)
                if index not in kept_indices and is_dict:
                    dropped_messages.append(item)
            probe.facts["second_is_dict"] = second_is_dict
            stage = "early_probe"
            early_seq: list[bool] = []
            if dropped_messages:
                has_early = bool(early_summary)
                early_seq.append(has_early)
                if summarize is not None:
                    early_seq.append(bool(early_summary))
            else:
                first = bool(early_summary)
                early_seq.append(first)
                if first:
                    early_seq.append(bool(early_summary))
            probe.facts["early_truthy"] = early_seq
            probe.facts["summarize_present"] = summarize is not None
    except BaseException as exc:  # noqa: BLE001 - TS selects
        probe.error(stage, exc)
        dropped_messages = []
    verdict = probe.judge("trim_plan")
    if verdict.get("action") == "exceeded":
        exc_window = verdict_int(verdict.get("window"), 1,
                                 MAX_CONTEXT_WINDOW_TOKENS)
        exc_needed = verdict_int(verdict.get("needed"), 0, 10_000_000)
        if exc_window is None or exc_needed is None:
            raise TypeError("context budget verdict rejected")
        raise ContextBudgetExceeded(
            window_tokens=exc_window, needed_tokens=exc_needed)
    selected_indices = verdict_indices(
        verdict.get("selected_indices"), len(items))
    dropped_indices = verdict_indices(
        verdict.get("dropped_indices"), len(second_items))
    if selected_indices is None or dropped_indices is None:
        raise TypeError("context budget verdict rejected")
    # Dropped messages in second-pass order, refilled
    # locally by index (the callback and deterministic
    # summary receive the original dict objects).
    dropped_messages = [
        second_items[i] for i in dropped_indices]
    mode = exact_text(verdict.get("summary_mode"), 32)
    budget = verdict_int(verdict.get("budget"), 0, 10_000_000)
    base_tokens = verdict_int(verdict.get("base"), 0, 10_000_000)
    used_tokens = verdict_int(verdict.get("used"), 0, 10_000_000)
    dropped_turns = verdict_int(verdict.get("dropped_turns"),
                                0, 1_000_000)
    kept_turns = verdict_int(verdict.get("kept_turns"), 0, 1_000_000)
    verdict_window = verdict_int(verdict.get("window"), 1,
                                 MAX_CONTEXT_WINDOW_TOKENS)
    if mode not in ("none", "early_only", "early_deterministic",
                    "early_callback", "callback", "deterministic",
                    "empty_pieces") \
            or None in (budget, base_tokens, used_tokens,
                        dropped_turns, kept_turns, verdict_window):
        raise TypeError("context budget verdict rejected")
    # Fabricated verdicts overlapped selected/dropped and
    # spent past the budget (c): partition + relation must
    # reconcile with the probed facts.
    if set(selected_indices) & set(dropped_indices) \
            or base_tokens + used_tokens > budget \
            or verdict_window != window_tokens:
        raise TypeError("context budget verdict rejected")
    summary = ""
    if mode != "none":
        pieces: list[Any] = []
        if mode in ("early_only", "early_deterministic",
                    "early_callback"):
            pieces.append(early_summary)
        if mode in ("callback", "early_callback"):
            pieces.append(summarize(dropped_messages))  # type: ignore[misc]
        elif mode in ("deterministic", "early_deterministic"):
            pieces.append(deterministic_summary(dropped_messages))
        summary = "；".join(
            judged for piece in pieces
            if (judged := exact_text(piece)) and judged)
        header = f"\n\n## 早期对话摘要（已省略 {dropped_turns} 轮）\n"
        available = budget - base_tokens - used_tokens - \
            estimate_tokens(header)
        finish = _ContextBudgetProbe()
        stage = "truncate_probe"
        try:
            summary_truthy = bool(summary)
            finish.facts["allowed"] = str(available)
            finish.facts["summary_truthy"] = summary_truthy
            if available > 0 and summary_truthy:
                finish.facts["summary_len"] = len(summary)
                estimate = estimate_tokens(summary)
                finish.facts["summary_estimate"] = estimate
                probes: list[list[int]] = []
                if estimate > available:
                    low, high = 0, len(summary)
                    while low < high:
                        mid = (low + high + 1) // 2
                        value = estimate_tokens(summary[:mid])
                        probes.append([mid, value])
                        if value <= available:
                            low = mid
                        else:
                            high = mid - 1
                finish.facts["probes"] = probes
        except BaseException as exc:  # noqa: BLE001 - TS selects
            finish.error(stage, exc)
        finish_verdict = finish.judge("trim_finish")
        finish_mode = exact_text(finish_verdict.get("mode"), 16)
        if finish_mode == "empty":
            summary = ""
        elif finish_mode == "cut":
            take = verdict_int(finish_verdict.get("take"),
                               0, len(summary))
            if take is None:
                raise TypeError("context budget verdict rejected")
            summary = summary[:take].rstrip("； ")
        elif finish_mode != "full":
            raise TypeError("context budget verdict rejected")
    summary_block = ""
    if summary:
        summary_block = (
            f"\n\n## 早期对话摘要（已省略 {dropped_turns} 轮）\n{summary}"
        )
    system_content = system_text + summary_block
    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_content}]
    for index in selected_indices:
        item = items[index]
        if isinstance(item, dict) and (
                not isinstance(item.get("role"), str)
                or not isinstance(item.get("content"), str)):
            item = {**item,
                    "role": text_or_empty(item.get("role"), 32),
                    "content": item.get("content")
                    if isinstance(item.get("content"), str) else ""}
        messages.append(item)
    messages.append({"role": "user", "content": current_message})
    counts = _ContextBudgetProbe()
    stage = "counts_probe"
    try:
        block_estimate = estimate_tokens(summary_block)
        # Legacy estimates the block twice (elapsed and
        # summary_tokens); probe both, TS sums.
        estimate_tokens(summary_block)
        counts.facts.update({
            "base": str(base_tokens), "used": str(used_tokens),
            "summary_block_estimate": str(block_estimate)})
    except BaseException as exc:  # noqa: BLE001 - TS selects
        counts.error(stage, exc)
    counts_verdict = counts.judge("trim_counts")
    estimated = verdict_int(counts_verdict.get("estimated"),
                            0, 10_000_000)
    summary_tokens = verdict_int(counts_verdict.get("summary_tokens"),
                                 0, 10_000_000)
    if estimated is None or summary_tokens is None:
        raise TypeError("context budget verdict rejected")
    return TrimResult(
        messages=messages,
        kept_turns=kept_turns,
        dropped_turns=dropped_turns,
        dropped_messages=len(dropped_indices),
        estimated_tokens=estimated,
        prompt_budget_tokens=budget,
        window_tokens=verdict_window,
        window_source=window_source,
        summary=summary,
        summary_tokens=summary_tokens,
    )
