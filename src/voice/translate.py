"""语音文本翻译：走既有模型网关唯一权威，不另开翻译通道。

判定（清洗空门/5000 字上限/target 空门/source 回落
auto/provider 解析序与 None/mock 门/chat 空译文门/
model 回落/tier/segments 先解析 provider）唯一权威
是 TS 核心 ``sidecar/src/voice-translate-judgement.ts``
（IPC ``voice.translate``，global_legacy 信封，双引擎
第 180 批 A）；本模块旧判定已删，只做适配：按 TS
phase 步进提取 typed facts（清洗后长度/空布尔、
provider 在位与类名小写、探针 outcome），用户文本/
译文/语言原文/agent_id/model 原文本地回填不进 IPC，
探针异常按 TS 选定来源旧序本地重抛，核心不可用
fail-closed 绝不编造译文结论。provider 解析（Model
Hub 凭证引用）、provider.chat 网络探针、消息组装与
TranscriptSegment 数据面留 Python。

诚实分档（不造假）：

* **模型网关档**（本模块唯一实现）：经
  ``src.model_hub.runtime.provider_for_agent`` 取员工绑定/全局
  默认模型（凭证只经 Model Hub 凭证仓引用、绝不进日志/返回值），
  文本发往用户已配置的那个模型——与聊天同一出站面，不新增
  第三方翻译服务、不新增凭证面。
* **未配置档**：没有配置模型、或配置的是 mock 演示模型 ->
  ``EngineUnavailableError``（503 人话），绝不拿 mock 编译文、
  绝不原样回显冒充翻译。
* 离线翻译库（如 Argos Translate）本片未装：模型包体积与语言对
  覆盖需另行选型登记，未装就不宣称离线可译。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.common.engines import EngineUnavailableError
from src.voice.stt import TranscriptSegment

MAX_TRANSLATE_CHARS = 5000

_HINT = (
    "翻译走已配置的模型：先在「连接模型」里连一个真实模型"
    "（员工绑定或全局默认），再回来翻译。"
)


@dataclass(frozen=True)
class TranslateResult:
    text: str
    source_language: str
    target_language: str
    tier: str  # 恒 "model-gateway"；未配置时抛错，不产出结果
    model: str


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import voice_translate_judgement as _core

    return _core.judge(method, params)


def _clean_probe(raw: Any, default: str = "") -> tuple[Any, Any]:
    """旧 ``str(raw or default).strip()`` 探针：值留本地，只报 outcome。"""
    try:
        return str(raw or default).strip(), None
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        return None, exc


def _resolve_probe(agent_id: Any) -> tuple[Any, Any]:
    """旧 provider 解析探针：agent_id 清洗 + provider_for_agent。"""
    try:
        from src.model_hub.runtime import provider_for_agent

        return provider_for_agent(str(agent_id or "")), None
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        return None, exc


def translate_text(
    text: str,
    target_language: str,
    source_language: str = "auto",
    agent_id: str = "",
    provider=None,
) -> TranslateResult:
    """文本 -> 译文（模型网关档）。``provider`` 仅供测试注入。"""
    errors: dict[str, Any] = {}
    cleaned, exc = _clean_probe(text)
    errors["text"] = exc
    text_params: dict[str, Any] = {"phase": "text", "error": exc is not None}
    if exc is None:
        try:
            text_params["cleaned_empty"] = not cleaned
            if cleaned:
                text_params["cleaned_len"] = len(cleaned)
        except BaseException as probe_exc:  # noqa: BLE001
            text_params = {"phase": "text", "error": True}
            errors["text"] = probe_exc
    verdict = _judge("translate", text_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_empty_text":
        raise ValueError("要翻译的文字是空的。")
    if verdict.get("action") == "raise_too_long":
        raise ValueError(
            f"要翻译的文字太长（上限 {verdict['max_chars']} 字）。")

    target, exc = _clean_probe(target_language)
    errors["target"] = exc
    target_params: dict[str, Any] = {
        "phase": "target", "error": exc is not None}
    if exc is None:
        try:
            target_params["target_empty"] = not target
        except BaseException as probe_exc:  # noqa: BLE001
            target_params = {"phase": "target", "error": True}
            errors["target"] = probe_exc
    verdict = _judge("translate", target_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_empty_target":
        raise ValueError("请指定目标语言。")

    source, exc = _clean_probe(source_language, "auto")
    errors["source"] = exc
    source_params: dict[str, Any] = {
        "phase": "source",
        "error": exc is not None,
        "provider_arg_present": provider is not None,
    }
    if exc is None:
        try:
            source_params["source_empty"] = not source
        except BaseException as probe_exc:  # noqa: BLE001
            source_params = {
                "phase": "source", "error": True,
                "provider_arg_present": provider is not None,
            }
            errors["source"] = probe_exc
    verdict = _judge("translate", source_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("source_fallback"):
        source = "auto"

    # 语言标签走 locale_value 唯一判定（locale-sweep 2026-12-26）：
    # 目标/源语种原文直进翻译系统提示，无界字符串即提示注入面；
    # 合法标签规范化（ZH_cn -> zh-CN），垃圾标签诚实拒绝。
    # auto 只许作源语种（translate-sweep 2026-12-26，
    # translate_value 唯一判定）：目标 auto 原样进提示词。
    from src.common.translate_value import (
        translate_source_or_none,
        translate_target_or_none,
    )

    normalized_target = translate_target_or_none(target)
    if normalized_target is None:
        raise ValueError("目标语言须是语言代码（如 zh-CN / en / ja）。")
    target = normalized_target
    normalized_source = translate_source_or_none(source)
    if normalized_source is None:
        raise ValueError("源语言须是语言代码（如 zh-CN / en / ja）或 auto。")
    source = normalized_source

    provider_params: dict[str, Any] = {"phase": "provider"}
    if verdict.get("action") == "resolve_provider":
        provider, exc = _resolve_probe(agent_id)
        errors["resolve"] = exc
        provider_params["resolve_error"] = exc is not None
    provider_params["provider_present"] = provider is not None
    if provider is not None and not provider_params.get("resolve_error"):
        try:
            provider_params["class_name_lower"] = \
                type(provider).__name__.lower()
        except BaseException as probe_exc:  # noqa: BLE001
            provider_params["class_error"] = True
            errors["class_name"] = probe_exc
    verdict = _judge("translate", provider_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_unavailable":
        raise EngineUnavailableError(
            "还没配置可用的真实模型，翻译不了（不拿演示模型编译文）。",
            _HINT,
        )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a translation engine. Translate the user text "
                f"from {source} to {target}. Output only the translation, "
                "no explanations, no quotes."
            ),
        },
        {"role": "user", "content": cleaned},
    ]
    chat_params: dict[str, Any] = {"phase": "chat"}
    try:
        translated = str(provider.chat(messages) or "").strip()
        chat_params["translated_empty"] = not translated
    except BaseException as probe_exc:  # noqa: BLE001
        translated = None
        chat_params["error"] = True
        errors["chat"] = probe_exc
    verdict = _judge("translate", chat_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    if verdict.get("action") == "raise_empty_translation":
        raise EngineUnavailableError(
            "模型没有返回译文，请重试一次。", _HINT
        )

    model_params: dict[str, Any] = {"phase": "model"}
    try:
        model = str(getattr(provider, "model", "") or "")
        model_params["model_empty"] = not model
    except BaseException as probe_exc:  # noqa: BLE001
        model = None
        model_params["error"] = True
        errors["model"] = probe_exc
    verdict = _judge("translate", model_params)
    if verdict.get("action") == "raise":
        raise errors[verdict["source"]]
    return TranslateResult(
        text=translated,
        source_language=source,
        target_language=target,
        tier=verdict["tier"],
        model="" if verdict.get("model_fallback") else model,
    )


def translate_segments(
    segments,
    target_language: str,
    source_language: str = "auto",
    agent_id: str = "",
    provider=None,
) -> tuple:
    """逐段翻译字幕段：时间/说话人原样保留，只换文本。"""
    verdict = _judge("segments", {
        "phase": "start",
        "provider_arg_present": provider is not None,
    })
    if verdict.get("action") == "resolve_provider":
        provider, exc = _resolve_probe(agent_id)
        verdict = _judge("segments", {
            "phase": "resolved", "error": exc is not None,
        })
        if verdict.get("action") == "raise":
            raise exc
    translated_segments = []
    for seg in segments or []:
        result = translate_text(
            seg.text, target_language, source_language,
            agent_id=agent_id, provider=provider,
        )
        translated_segments.append(
            TranscriptSegment(
                start=seg.start, end=seg.end, text=result.text,
                speaker=getattr(seg, "speaker", None),
            )
        )
    return tuple(translated_segments)
