"""会议纪要适配（B02）：转写段（src/voice STT）+ 说话人轮次
（src/voice diarization）按最大重叠对齐，产出
skills/general-meeting-notes 的输入形态。纪要抽取唯一权威仍是
该 skill，本模块不抽取、不编造说话人姓名（无轮次覆盖标
「未知说话人」，姓名只认调用方给的映射）。
WhisperX BSD-2/pyannote 权重许可为后续触发项，本轮不引入。
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, Optional

from . import OfficeError, require_space

UNKNOWN = "未知说话人"


def _field(item: Any, name: str):
    return item.get(name) if isinstance(item, dict) else getattr(item, name, None)


def _span(item: Any, what: str):
    try:
        start, end = float(_field(item, "start")), float(_field(item, "end"))
    except (TypeError, ValueError):
        raise OfficeError(f"{what} start/end 必须是秒数") from None
    if not (math.isfinite(start) and math.isfinite(end)) or start < 0 or end < start:
        raise OfficeError(f"{what} 时间段非法")
    return start, end


def align_transcript(segments: Iterable[Any], turns: Iterable[Any] = (), *,
                     space_id, speaker_names: Optional[Mapping] = None) -> dict:
    space = require_space(space_id)
    names = dict(speaker_names or {})
    parsed_turns = []
    for turn in turns or []:
        start, end = _span(turn, "说话人轮次")
        speaker = _field(turn, "speaker")
        if speaker is None:
            raise OfficeError("说话人轮次缺 speaker")
        parsed_turns.append((start, end, speaker))
    transcript, attendees, unknown = [], [], 0
    rows = []
    for segment in segments or []:
        start, end = _span(segment, "转写段")
        text = str(_field(segment, "text") or "").strip()
        if text:
            rows.append((start, end, text, _field(segment, "speaker")))
    for start, end, text, speaker in sorted(rows):
        if speaker is None and parsed_turns:
            best, best_overlap = None, 0.0
            for t_start, t_end, t_speaker in parsed_turns:
                overlap = min(end, t_end) - max(start, t_start)
                if overlap > best_overlap:
                    best, best_overlap = t_speaker, overlap
            speaker = best
        if speaker is None:
            label, unknown = UNKNOWN, unknown + 1
        else:
            label = str(names.get(speaker) or f"说话人#{speaker}")
            if label not in attendees:
                attendees.append(label)
        transcript.append({"speaker": label, "text": text,
                           "start": start, "end": end})
    return {"space_id": space, "transcript": transcript,
            "attendees": attendees, "unknown_speaker_count": unknown,
            "needs_review": True}


def minutes_input(title, date, segments, turns=(), *, space_id,
                  speaker_names=None) -> dict:
    """general-meeting-notes skill 的输入形态（抽取归 skill）。"""
    aligned = align_transcript(segments, turns, space_id=space_id,
                               speaker_names=speaker_names)
    return {"title": str(title or ""), "date": str(date or ""),
            "attendees": aligned["attendees"],
            "transcript": [{"speaker": t["speaker"], "text": t["text"]}
                           for t in aligned["transcript"]],
            "needs_review": True}
