"""字幕段序列化：清洗判定唯一权威在 TS 核心，序列化归 pysubs2。

实时字幕段的共同货币是 :class:`src.voice.stt.TranscriptSegment`
（真实段界，来自 faster-whisper）；本模块只做段提取与格式
序列化，不估时间、不均分、不补段。说话人编号已知时以
``[说话人N]`` 前缀进字幕文本，未知时不写——绝不猜说话人。

清洗判定（空文本段先跳过不验时间、字段转换错误序、
0 <= start < end、(start, end) 稳定排序、说话人标签号、
毫秒 round 半偶含 NaN/inf 失败形）已真移植到
``sidecar/src/subtitle-segments.ts``（双引擎 95A），本模块只
提取 typed facts（文本在位布尔、时间数值与 nan/inf 种类、
转换错误标记、speaker 整数；字幕文本不进 IPC）并按回码
本地回填旧文案/旧异常。核心不可用抛 RuntimeError
fail-closed，绝不本地猜清洗结果、不编造字幕。

pysubs2 缺失时抛 ``EngineUnavailableError``（503 人话），
不回退手写 SRT 拼接——回退即第二权威。
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from typing import Any

from src.common.engines import EngineUnavailableError
from src.common.subtitle_value import (
    MAX_SEGMENTS, subtitle_text_or_raise, verdict_index_or_raise,
    verdict_rows_or_raise)
from src.common.voice_shape_value import (
    segment_shape_or_raise, segments_container_or_raise)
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


def _time_fact(value: float) -> dict[str, Any]:
    if math.isnan(value):
        return {"kind": "nan"}
    if math.isinf(value):
        return {"kind": "pos_inf" if value > 0 else "neg_inf"}
    return {"kind": "finite", "value": value}


def _clean_rows(segments: Iterable[TranscriptSegment]) -> list[dict[str, Any]]:
    """提取 typed facts 交 TS 核心判定，回清洗后行（本地回填）。"""
    segments = segments_container_or_raise(segments)
    if len(segments) > MAX_SEGMENTS:
        raise ValueError("字幕段太多了。")
    facts: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    for index, seg in enumerate(segments):
        # Shape gate (voice-check): container text must not repr
        # into subtitles, bool/float/negative speaker must not
        # become a wrong label, bool/str times must not coerce.
        # Empty-text segments keep the old skip-without-time-check.
        # subtitle-check: exploding attributes / surrogates /
        # blank-line cue forgery / unbounded text fail human.
        try:
            _raw_text = getattr(seg, "text", None)
        except Exception:
            _raw_text = None
        if not (type(_raw_text) is str and not _raw_text.strip()):
            segment_shape_or_raise(seg, allow_nonfinite=True)
        fact: dict[str, Any] = {"index": index}
        entry: dict[str, Any] = {"errors": {}}
        text = subtitle_text_or_raise(_raw_text) \
            if type(_raw_text) is str else ""
        fact["text_present"] = bool(text)
        entry["text"] = text
        for field in ("start", "end"):
            try:
                value = float(getattr(seg, field, 0.0) or 0.0)
            except Exception as exc:  # noqa: BLE001
                fact[f"{field}_error"] = True
                entry["errors"][field] = exc
                value = 0.0
            entry[field] = value
            tf = _time_fact(value)
            fact[f"{field}_kind"] = tf["kind"]
            if "value" in tf:
                fact[field] = tf["value"]
        try:
            speaker = getattr(seg, "speaker", None)
        except Exception:
            speaker = None
        if speaker is None:
            fact["speaker_present"] = False
        else:
            fact["speaker_present"] = True
            try:
                fact["speaker"] = int(speaker)
            except Exception as exc:  # noqa: BLE001
                fact["speaker_error"] = True
                entry["errors"]["speaker"] = exc
        facts.append(fact)
        local.append(entry)

    from src.dual_engine import subtitle_segments as _core

    try:
        verdict = _core.default_client().call(
            "clean",
            _core.envelope_space_id(None),
            {"segments": facts},
        )
    except Exception as exc:  # noqa: BLE001 - 核心不可用 fail-closed
        raise RuntimeError(
            f"subtitle segments core unavailable: {exc}") from exc
    if type(verdict) is not dict:
        raise RuntimeError("subtitle segments core unavailable: bad verdict")
    code = verdict.get("code")
    if code is not None:
        # Exact code text: evil-eq str matched a known code by
        # hook (subtitle-check-b).
        if type(code) is not str or code not in (
                "field_error", "invalid_time",
                "ms_nan", "ms_overflow"):
            raise RuntimeError(
                "subtitle segments core unavailable: bad verdict")
        entry = local[verdict_index_or_raise(
            verdict.get("index"), len(local))]
        if code == "field_error":
            field = verdict.get("field")
            if type(field) is not str or field not in entry["errors"]:
                raise RuntimeError(
                    "subtitle segments core unavailable: bad verdict")
            raise entry["errors"][field]
        if code == "invalid_time":
            raise ValueError(
                f"字幕段时间不合法（start={entry['start']}, "
                f"end={entry['end']}），必须 0 <= start < end。"
            )
        if code == "ms_nan":
            raise ValueError("cannot convert float NaN to integer")
        raise OverflowError(
            "cannot convert float infinity to integer")
    rows = []
    for row in verdict_rows_or_raise(verdict, len(local)):
        entry = local[row["index"]]
        rows.append({
            "text": entry["text"],
            "start_ms": row["start_ms"],
            "end_ms": row["end_ms"],
            "speaker_label": row["speaker_label"],
        })
    return rows


def _to_ssa(segments: Iterable[TranscriptSegment]):
    pysubs2 = _require_pysubs2()
    subs = pysubs2.SSAFile()
    for row in _clean_rows(segments):
        text = row["text"]
        if row["speaker_label"] is not None:
            text = f"[说话人{row['speaker_label']}] {text}"
        subs.append(
            pysubs2.SSAEvent(
                start=row["start_ms"],
                end=row["end_ms"],
                text=text,
            )
        )
    return subs


def parse_subtitle_cues(text: str, format_: str) -> tuple[list[dict], int]:
    """Parse subtitle file text into cues (single pysubs2 authority).

    Returns ``(cues, comment_count)``; each cue is
    ``{"start", "end", "text", "style"}`` with millisecond bounds and
    plain text. Comment cues are counted, never returned as cues.
    Parse errors propagate for the caller to record per file.
    """
    pysubs2 = _require_pysubs2()
    subs = pysubs2.SSAFile.from_string(text, format_=format_)
    cues: list[dict] = []
    comments = 0
    for event in subs.events:
        if event.is_comment:
            comments += 1
            continue
        cues.append({
            "start": int(event.start),
            "end": int(event.end),
            "text": event.plaintext,
            "style": str(event.style or ""),
        })
    return cues, comments


def segments_to_srt(segments: Iterable[TranscriptSegment]) -> str:
    """分段 -> SRT 文本（pysubs2 序列化）。"""
    return _to_ssa(segments).to_string("srt")


def segments_to_vtt(segments: Iterable[TranscriptSegment]) -> str:
    """分段 -> WebVTT 文本（pysubs2 序列化）。"""
    return _to_ssa(segments).to_string("vtt")
