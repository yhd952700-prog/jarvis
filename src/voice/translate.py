"""语音文本翻译：走既有模型网关唯一权威，不另开翻译通道。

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
from typing import Optional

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


def _is_mock_provider(provider) -> bool:
    name = type(provider).__name__.lower()
    return "mock" in name


def translate_text(
    text: str,
    target_language: str,
    source_language: str = "auto",
    agent_id: str = "",
    provider=None,
) -> TranslateResult:
    """文本 -> 译文（模型网关档）。``provider`` 仅供测试注入。"""
    cleaned = str(text or "").strip()
    if not cleaned:
        raise ValueError("要翻译的文字是空的。")
    if len(cleaned) > MAX_TRANSLATE_CHARS:
        raise ValueError(f"要翻译的文字太长（上限 {MAX_TRANSLATE_CHARS} 字）。")
    target = str(target_language or "").strip()
    if not target:
        raise ValueError("请指定目标语言。")
    source = str(source_language or "auto").strip() or "auto"
    if provider is None:
        from src.model_hub.runtime import provider_for_agent

        provider = provider_for_agent(str(agent_id or ""))
    if provider is None or _is_mock_provider(provider):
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
    translated = str(provider.chat(messages) or "").strip()
    if not translated:
        raise EngineUnavailableError(
            "模型没有返回译文，请重试一次。", _HINT
        )
    return TranslateResult(
        text=translated,
        source_language=source,
        target_language=target,
        tier="model-gateway",
        model=str(getattr(provider, "model", "") or ""),
    )


def translate_segments(
    segments,
    target_language: str,
    source_language: str = "auto",
    agent_id: str = "",
    provider=None,
) -> tuple:
    """逐段翻译字幕段：时间/说话人原样保留，只换文本。"""
    if provider is None:
        from src.model_hub.runtime import provider_for_agent

        provider = provider_for_agent(str(agent_id or ""))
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
