"""字幕残留面形状判定唯一权威（subtitle-check 2026-12-26）。

只判形状，不判业务：TS 清洗核回的 verdict 行/code 须真形状
（index 越界/负/bool/字符串原错段或 IndexError、ms bool/float/
负/天文原照收、speaker_label 容器原 repr 进字幕、code 容器原
repr 回吐）；字幕文本须真文本有界（exploding 属性原漏原文、
surrogate 原照收下游编码崩、空行原可伪造 SRT/VTT 新 cue）；
双行字幕 indices/已提交行须真形状（越界崩、负数错行、容器
文本原 repr 进字幕）。清洗/排序/纳入等业务判定仍归 TS 核，
说话人编号委托 voice_shape_value、space 委托 contract_value。
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any

from src.common.contract_value import space_id_or_empty
from src.common.voice_shape_value import speaker_index_or_none
from src.common.policy_value import exact_dict_or_none as _exact_dict_or_none
from src.common.policy_value import int_in_range_or_none
exact_verdict_or_none = _exact_dict_or_none  # sole authority: policy_value.exact_dict_or_none (ci-other-cluster-a21)

MAX_SEGMENTS = 100_000
MAX_TEXT_CHARS = 100_000
#: 一年毫秒封顶：天文 ms 进 pysubs2/SRT 只会产出假时间轴。
MAX_MS = 366 * 24 * 3600 * 1000

_BAD_VERDICT = "subtitle segments core unavailable: bad verdict"

# ASS override blocks / VTT-HTML tags / timestamp tags are markup,
# never transcript text: left literal they reposition, restyle or
# forge cues in players (subtitle-check 20261227 residual).
_VTT_TAG = re.compile(
    r"</?(?:b|i|u|v|c|ruby|rt|lang)(?:[.\s][^>]*)?>"
    r"|<\d{2}:\d{2}:\d{2}\.\d{3}>", re.IGNORECASE)
# Bidi overrides/isolates spoof displayed order; ZWJ/ZWNJ kept.
_BIDI = dict.fromkeys(
    [0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067,
     0x2068, 0x2069, 0x200E, 0x200F, 0xFEFF])


def space_or_global(value: Any, global_space: str) -> str:
    """真文本 space 去空白；容器/垃圾读全局桶不 repr。

    The fallback bucket is judged too (subtitle-check-b): a
    secret/container global rode into the envelope verbatim.
    """
    from src.common.session_value import secret_shaped_text

    for candidate in (value, global_space):
        judged = space_id_or_empty(candidate)
        if judged and not secret_shaped_text(judged):
            return judged
    return "global_legacy"


def tier_or_default(value: Any, default: str = "injected") -> str:
    """Translation tier label: exact bounded text, no secret/bidi
    riding into committed subtitle entries (subtitle-check-b)."""
    from src.common.session_value import secret_shaped_text

    if type(value) is not str or not value.strip() \
            or len(value) > 128 or secret_shaped_text(value) \
            or any(unicodedata.category(ch).startswith("C")
                   for ch in value):
        return default
    return value.strip()


def verdict_flag(verdict: Any, key: str) -> bool:
    """Verdict flag only on exact True; "false" read committed/
    spoken True by truthiness (subtitle-check-b)."""
    return type(verdict) is dict and type(key) is str \
        and verdict.get(key) is True


def verdict_action(verdict: Any) -> str:
    """Verdict action exact text; garbage/evil-eq reads empty."""
    if type(verdict) is dict:
        action = verdict.get("action")
        if type(action) is str and len(action) <= 128:
            return action
    return ""


def _strip_ass_overrides(value: str) -> str:
    """Brace-balanced ASS override strip (caption-check).

    A flat regex stops at the first ``}`` and leaves a live
    nested override behind; scan with depth instead.
    """
    out, i, n = [], 0, len(value)
    while i < n:
        if value[i] == "{" and i + 1 < n and value[i + 1] == "\\":
            depth, j = 0, i
            while j < n:
                if value[j] == "{":
                    depth += 1
                elif value[j] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j < n:
                i = j + 1
                continue
        out.append(value[i])
        i += 1
    return "".join(out)


def subtitle_text_or_raise(value: Any) -> str:
    """字幕文本：真文本有界，空行折叠防伪造新 cue。

    多行字幕保留（单换行），空行是 SRT/VTT cue 分隔符必须
    折掉；surrogate 拒绝（下游编码必崩）；其余控制字符折空格。
    """
    if type(value) is not str:
        raise ValueError("字幕段文本不对。")
    if len(value) > MAX_TEXT_CHARS:
        raise ValueError("字幕段文本太长。")
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise ValueError("字幕段文本不对。")
    # Secret-shaped transcript text rode verbatim into SRT/VTT
    # files and dual-subtitle responses (subtitle-check-b);
    # judgement delegates to the bounded session scan.
    from src.common.session_value import secret_shaped_text

    if secret_shaped_text(value):
        raise ValueError("字幕段文本不对。")
    value = _strip_ass_overrides(value)
    value = value.replace("\\N", "\n").replace("\\n", "\n") \
        .replace("\\h", " ")
    value = _VTT_TAG.sub("", value)
    # "-->" is the cue timing arrow; payload must never carry it.
    value = value.replace("-->", "-- >").translate(_BIDI)
    # C1 controls, Cf format chars (bidi/ZWSP/word-joiner;
    # ZWJ/ZWNJ kept) and Zl/Zp separators must not ride into
    # cue payloads: they spoof order or forge line breaks.
    cleaned = "".join(
        "\n" if ch in "\u2028\u2029"
        else ch if ch in "\n\t\u200c\u200d"
        or (ord(ch) >= 0x20 and not 0x7F <= ord(ch) <= 0x9F
            and unicodedata.category(ch) != "Cf")
        else " " if unicodedata.category(ch) != "Cf" else ""
        for ch in value.replace("\r\n", "\n").replace("\r", "\n"))
    lines = [line.strip() for line in cleaned.split("\n")]
    return "\n".join(line for line in lines if line)


def plain_text_or_empty(value: Any) -> str:
    """真文本去空白；容器/垃圾读空不 repr（同传 partial/译文）。"""
    if type(value) is not str or len(value) > MAX_TEXT_CHARS:
        return ""
    try:
        return subtitle_text_or_raise(value)
    except ValueError:
        return ""


def _index_or_none(value: Any, count: int) -> int | None:
    if type(value) is int and type(count) is int \
            and 0 <= value < count:
        return value
    return None


def verdict_index_or_raise(value: Any, count: int) -> int:
    index = _index_or_none(value, count)
    if index is None:
        raise RuntimeError(_BAD_VERDICT)
    return index


def _ms_or_none(value: Any) -> int | None:
    return int_in_range_or_none(value, 0, MAX_MS)


def verdict_rows_or_raise(verdict: Any, count: int) -> list[dict]:
    """TS verdict rows 白名单清洗；垃圾 fail-closed 不错段。"""
    if type(verdict) is not dict or type(count) is not int \
            or not 0 <= count <= MAX_SEGMENTS:
        raise RuntimeError(_BAD_VERDICT)
    rows = verdict.get("rows")
    if rows is None:
        rows = []
    if type(rows) is not list or len(rows) > count:
        raise RuntimeError(_BAD_VERDICT)
    out, seen = [], set()
    for row in rows:
        if type(row) is not dict:
            raise RuntimeError(_BAD_VERDICT)
        index = _index_or_none(row.get("index"), count)
        start_ms = _ms_or_none(row.get("start_ms"))
        end_ms = _ms_or_none(row.get("end_ms"))
        label = row.get("speaker_label")
        if index is None or index in seen \
                or start_ms is None or end_ms is None \
                or not start_ms < end_ms:
            raise RuntimeError(_BAD_VERDICT)
        if label is not None and (
                type(label) is not int
                or speaker_index_or_none(label - 1) is None):
            raise RuntimeError(_BAD_VERDICT)
        if out and start_ms < out[-1]["start_ms"]:
            raise RuntimeError(_BAD_VERDICT)
        seen.add(index)
        out.append({"index": index, "start_ms": start_ms,
                    "end_ms": end_ms, "speaker_label": label})
    return out


def indices_or_raise(value: Any, count: int) -> list[int]:
    """双行字幕纳入 indices：真整数在界内不重复。"""
    if type(value) is not list or type(count) is not int \
            or not 0 <= count <= MAX_SEGMENTS or len(value) > count:
        raise ValueError("字幕判定不可用。")
    out, seen = [], set()
    for item in value:
        index = _index_or_none(item, count)
        if index is None or index in seen:
            raise ValueError("字幕判定不可用。")
        seen.add(index)
        out.append(index)
    return out


def dual_entry_or_raise(entry: Any) -> dict:
    """已提交双行字幕行白名单；垃圾行 fail-closed 不骑行。"""
    if type(entry) is not dict:
        raise ValueError("字幕判定不可用。")
    start, end = entry.get("start"), entry.get("end")
    for value in (start, end):
        # Exact numeric: evil float __float__ fabricated end=999
        # from a stored 1.0 (subtitle-check-b).
        if type(value) not in (int, float) \
                or not math.isfinite(float(value)):
            raise ValueError("字幕判定不可用。")
    if not 0 <= float(start) < float(end) <= MAX_MS / 1000:
        raise ValueError("字幕判定不可用。")
    source = entry.get("source")
    translated = entry.get("translated")
    if type(source) is not str or type(translated) is not str:
        raise ValueError("字幕判定不可用。")
    return {"start": float(start), "end": float(end),
            "source": plain_text_or_empty(source),
            "translated": plain_text_or_empty(translated)}
