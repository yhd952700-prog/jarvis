"""会议纪要适配（B02）：转写段（src/voice STT）+ 说话人轮次
（src/voice diarization）按最大重叠对齐，产出
skills/general-meeting-notes 的输入形态。纪要抽取唯一权威仍是
该 skill，本模块不抽取、不编造说话人姓名（无轮次覆盖标
「未知说话人」，姓名只认调用方给的映射）。
WhisperX BSD-2/pyannote 权重许可为后续触发项，本轮不引入。

判定唯一权威是 TS 核心
``sidecar/src/office-meeting-judgement.ts``
（双引擎 213A 真移植，判定形态 Paperclip MIT
validators，IPC ``office.meeting``）：span 门、
轮次 speaker 门、空文本跳过、(start,end,text,
speaker) 元组排序、最大重叠指派（严格正重叠、
并列首胜）、未知计数、参会者去重与纪要输入
投影门。此前 Python 判定已删，本模块只做
分阶段探针适配保旧序短路：space 门、姓名映射
dict 探针、轮次迭代（逐轮 span 后 speaker）、
转写段迭代（逐段 span 后 text/speaker）、排序/
重叠对齐、逐行标签探针、标题/日期探针。
typed facts 进 IPC（探针结果、精确 float 事实、
text/speaker 比较矩阵），转写文本、说话人姓名/
id、标题原文不进 IPC，标签/文本/错误文案本地
回填。信封为调用方真 Space；无效 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/office_api 纪要端点）。

怪癖保：轮次先于转写段全解析；无 speaker 的
轮次即使无人用也拒绝；空文本段不探 speaker；
自带 speaker 的段不查轮次；映射名 falsy 回落
编号标签；标题/日期在对齐成功后才探；探针
错误只在旧判定抛出处按旧序抛。收窄登记：
精确 (start,end,text) 并列内的 speaker 排序由
适配器成对探针（先 eq 后 lt、同对象身份短路），
非传递 evil __lt__ 在旧 Timsort 未比较对上的
错误/副作用不复现；姓名查找的 speaker 身份留
Python dict 数据面。
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, Optional

from . import OfficeError

UNKNOWN = "未知说话人"


def _judge(method: str, envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.office_meeting_judgement import judge

    verdict = judge(method, envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"office meeting probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(method: str, space_id: Any) -> tuple[str, str]:
    """Probe the legacy require_space coercion in
    order; the TS core decides the refusal. An
    invalid claim travels under global_legacy."""
    from src.dual_engine.office_meeting_judgement import (
        GLOBAL_SPACE,
    )

    errors: dict[str, BaseException] = {}
    space = ""
    try:
        space = str(space_id or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    kind = "ok" if space else "blank"
    envelope = str.__str__(space) if space else GLOBAL_SPACE
    verdict = _judge(
        method, envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise OfficeError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _probe_phase(method: str, envelope: str,
                 errors: dict[str, BaseException]) -> None:
    _judge(
        method, envelope,
        {"phase": "probe",
         "error_source": next(iter(errors), None)},
        errors)


def _field(item: Any, name: str):
    return item.get(name) if isinstance(item, dict) else getattr(
        item, name, None)


def _float_fact(value: float) -> dict[str, Any]:
    if math.isnan(value):
        return {"kind": "nan"}
    if math.isinf(value):
        return {"kind": "inf" if value > 0 else "-inf"}
    return {"kind": "finite", "repr": repr(value)}


def _begin(method: str, envelope: str, items: Any):
    """Legacy ``for x in items or []``: bool probe
    then iter probe, TS decides the raise."""
    errors: dict[str, BaseException] = {}
    iterator = None
    try:
        iterator = iter(items or [])
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["begin_probe"] = exc
    _probe_phase(method, envelope, errors)
    return iterator


def _pull_span(method: str, envelope: str, iterator: Any,
               phase: str, what: str):
    """Pull one item and probe its span in legacy
    order; returns (item, start, end) or None at
    exhaustion. TS decides done/refusals/raise."""
    errors: dict[str, BaseException] = {}
    item = None
    pull = "item"
    start = end = None
    error_kind = None
    try:
        item = next(iterator)
    except StopIteration:
        pull = "end"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        pull = "error"
        error_kind = "raw"
        errors["span_probe"] = exc
    if pull == "item":
        # Legacy _span: field probe and float() share
        # one try; TypeError/ValueError from either
        # converts to the seconds refusal, end is
        # probed only after start converts.
        try:
            start = float(_field(item, "start"))
            end = float(_field(item, "end"))
        except (TypeError, ValueError) as exc:
            error_kind = "converted"
            errors["span_probe"] = exc
            start = end = None
        except BaseException as exc:  # noqa: BLE001
            error_kind = "raw"
            errors["span_probe"] = exc
            start = end = None
    verdict = _judge(
        method, envelope,
        {"phase": phase, "pull": pull,
         "error_source": next(iter(errors), None),
         "error_kind": error_kind,
         "start": _float_fact(start) if start is not None else None,
         "end": _float_fact(end) if end is not None else None},
        errors)
    action = verdict.get("action")
    if action == "done":
        return None
    if action == "refuse_span_seconds":
        raise OfficeError(f"{what} start/end 必须是秒数")
    if action == "refuse_span_invalid":
        raise OfficeError(f"{what} 时间段非法")
    return item, start, end


def _align(method: str, segments: Any, turns: Any, *,
           space_id: Any, speaker_names: Any) -> dict:
    envelope, space = _space_gate(method, space_id)
    errors: dict[str, BaseException] = {}
    names: dict = {}
    try:
        names = dict(speaker_names or {})
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["names_probe"] = exc
    _probe_phase(method, envelope, errors)

    parsed_turns = []
    turn_iter = _begin(method, envelope, turns)
    while True:
        pulled = _pull_span(
            method, envelope, turn_iter,
            "turn_span", "说话人轮次")
        if pulled is None:
            break
        turn, start, end = pulled
        speaker_errors: dict[str, BaseException] = {}
        speaker = None
        try:
            speaker = _field(turn, "speaker")
        except BaseException as exc:  # noqa: BLE001
            speaker_errors["speaker_probe"] = exc
        verdict = _judge(
            method, envelope,
            {"phase": "turn_speaker",
             "error_source": next(iter(speaker_errors), None),
             "speaker_none": speaker is None},
            speaker_errors)
        if verdict.get("action") == "refuse_speaker_missing":
            raise OfficeError("说话人轮次缺 speaker")
        parsed_turns.append((start, end, speaker))

    rows = []
    segment_iter = _begin(method, envelope, segments)
    while True:
        pulled = _pull_span(
            method, envelope, segment_iter,
            "segment_span", "转写段")
        if pulled is None:
            break
        segment, start, end = pulled
        text_errors: dict[str, BaseException] = {}
        text = ""
        speaker = None
        try:
            text = str(_field(segment, "text") or "").strip()
            if text:
                speaker = _field(segment, "speaker")
        except BaseException as exc:  # noqa: BLE001
            text_errors["text_probe"] = exc
        verdict = _judge(
            method, envelope,
            {"phase": "segment_text",
             "error_source": next(iter(text_errors), None),
             "text_nonempty": bool(text),
             "speaker_none": speaker is None if text else None},
            text_errors)
        if verdict.get("action") == "include":
            rows.append((start, end, text, speaker))

    # Comparison matrices as typed facts: text order
    # for every pair (plain str, no side effects),
    # speaker eq/lt only inside exact ties, probed
    # pairwise in index order, first error stops.
    cmp_errors: dict[str, BaseException] = {}
    row_facts = []
    for i, (start, end, text, speaker) in enumerate(rows):
        speaker_cmp: dict[str, Any] = {}
        for j in range(i + 1, len(rows)):
            o_start, o_end, o_text, o_speaker = rows[j]
            if cmp_errors or start != o_start or end != o_end \
                    or text != o_text:
                continue
            try:
                # Legacy sort compares the later row
                # against the earlier (Timsort run
                # detection), so probe j against i:
                # eq/lt direction and TypeError operand
                # order match the deleted judgement.
                eq = True if speaker is o_speaker else bool(
                    o_speaker == speaker)
                lt = False if eq else bool(o_speaker < speaker)
            except BaseException as exc:  # noqa: BLE001
                cmp_errors["speaker_cmp_probe"] = exc
                break
            speaker_cmp[str(j)] = {"eq": eq, "lt": lt}
        row_facts.append({
            "start": _float_fact(start),
            "end": _float_fact(end),
            "speaker_none": speaker is None,
            "text_lt": [text < other[2] for other in rows],
            "text_eq": [text == other[2] for other in rows],
            "speaker_cmp": speaker_cmp,
        })
    verdict = _judge(
        method, envelope,
        {"phase": "align",
         "error_source": next(iter(cmp_errors), None),
         "turns": [{"start": _float_fact(t[0]),
                    "end": _float_fact(t[1])}
                   for t in parsed_turns],
         "rows": row_facts},
        cmp_errors)

    transcript, attendees, unknown = [], [], 0
    for entry in verdict.get("order") or []:
        start, end, text, speaker = rows[entry["row"]]
        source = entry.get("source")
        if source == "turn":
            speaker = parsed_turns[entry["turn"]][2]
        label_errors: dict[str, BaseException] = {}
        label = UNKNOWN
        label_eq_attendee = None
        if source != "none":
            try:
                label = str(names.get(speaker)
                            or f"说话人#{speaker}")
            except BaseException as exc:  # noqa: BLE001
                label_errors["label_probe"] = exc
            else:
                label_eq_attendee = any(
                    label == attendee for attendee in attendees)
        label_verdict = _judge(
            method, envelope,
            {"phase": "label",
             "unknown": source == "none",
             "error_source": next(iter(label_errors), None),
             "label_eq_attendee": label_eq_attendee},
            label_errors)
        action = label_verdict.get("action")
        if action == "unknown":
            unknown += 1
        elif action == "append":
            attendees.append(label)
        transcript.append({"speaker": label, "text": text,
                           "start": start, "end": end})
    return ({"space_id": space, "transcript": transcript,
             "attendees": attendees,
             "unknown_speaker_count": unknown,
             "needs_review": True}, envelope)


def align_transcript(segments: Iterable[Any], turns: Iterable[Any] = (), *,
                     space_id, speaker_names: Optional[Mapping] = None) -> dict:
    result, _envelope = _align(
        "align_transcript", segments, turns,
        space_id=space_id, speaker_names=speaker_names)
    return result


def minutes_input(title, date, segments, turns=(), *, space_id,
                  speaker_names=None) -> dict:
    """general-meeting-notes skill 的输入形态（抽取归 skill）。"""
    aligned, envelope = _align(
        "minutes_input", segments, turns,
        space_id=space_id, speaker_names=speaker_names)
    errors: dict[str, BaseException] = {}
    title_text = date_text = ""
    try:
        title_text = str(title or "")
        date_text = str(date or "")
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["minutes_probe"] = exc
    _judge(
        "minutes_input", envelope,
        {"phase": "minutes",
         "error_source": next(iter(errors), None)},
        errors)
    return {"title": title_text, "date": date_text,
            "attendees": aligned["attendees"],
            "transcript": [{"speaker": t["speaker"], "text": t["text"]}
                           for t in aligned["transcript"]],
            "needs_review": True}
