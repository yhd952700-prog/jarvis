"""字幕段序列化唯一权威：pysubs2（MIT）出 SRT/VTT。

实时字幕段的共同货币是 :class:`src.voice.stt.TranscriptSegment`
（真实段界，来自 faster-whisper）；本模块只做格式序列化，
不估时间、不均分、不补段。说话人编号已知时以 ``[说话人N]``
前缀进字幕文本，未知时不写——绝不猜说话人。

pysubs2 缺失时抛 ``EngineUnavailableError``（503 人话），
不回退手写 SRT 拼接——回退即第二权威。
"""

from __future__ import annotations

from typing import Iterable, List

from src.common.engines import EngineUnavailableError
from src.voice.stt import TranscriptSegment

_HINT = (
    "字幕组件 pysubs2 没装好：重装 Jarvis 随包依赖即可，装好后重试。"
)


def _require_pysubs2():
    try:
        import pysubs2
    except Exception as exc:  # noqa: BLE001 - 缺引擎如实报 503
        raise EngineUnavailableError(
            "字幕组件没装好，生成不了字幕文件。", _HINT
        ) from exc
    return pysubs2


def _clean_segments(segments: Iterable[TranscriptSegment]) -> List[TranscriptSegment]:
    cleaned: List[TranscriptSegment] = []
    for seg in segments or []:
        text = str(getattr(seg, "text", "") or "").strip()
        if not text:
            continue
        start = float(getattr(seg, "start", 0.0) or 0.0)
        end = float(getattr(seg, "end", 0.0) or 0.0)
        if start < 0 or end <= start:
            raise ValueError(
                f"字幕段时间不合法（start={start}, end={end}），"
                "必须 0 <= start < end。"
            )
        speaker = getattr(seg, "speaker", None)
        cleaned.append(
            TranscriptSegment(
                start=start, end=end, text=text,
                speaker=int(speaker) if speaker is not None else None,
            )
        )
    cleaned.sort(key=lambda s: (s.start, s.end))
    return cleaned


def _to_ssa(segments: Iterable[TranscriptSegment]):
    pysubs2 = _require_pysubs2()
    subs = pysubs2.SSAFile()
    for seg in _clean_segments(segments):
        text = seg.text
        if seg.speaker is not None:
            text = f"[说话人{seg.speaker + 1}] {text}"
        subs.append(
            pysubs2.SSAEvent(
                start=int(round(seg.start * 1000)),
                end=int(round(seg.end * 1000)),
                text=text,
            )
        )
    return subs


def segments_to_srt(segments: Iterable[TranscriptSegment]) -> str:
    """分段 -> SRT 文本（pysubs2 序列化）。"""
    return _to_ssa(segments).to_string("srt")


def segments_to_vtt(segments: Iterable[TranscriptSegment]) -> str:
    """分段 -> WebVTT 文本（pysubs2 序列化）。"""
    return _to_ssa(segments).to_string("vtt")
