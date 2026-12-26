"""语音轮次记录（任务 7 / 7-5 第 1 步：半双工连续对话）。

只记**文字轮次的诊断信息**，不存音频：轮次号、状态转换时刻、
转写文字、回复字数、各段耗时（说完检测 / 转写 / 首字 / 首音）、
是否被打断。用途是验收时对表（7-5 §5.4 的 A–D 四段延迟），
不是第二套聊天历史——真正的历史仍在聊天会话里。

进程内内存记录（最多 200 轮，轮转丢弃）；重启即丢，不落盘。

判定唯一权威是 TS 核心
``sidecar/src/voice-turns-judgement.ts``
（双引擎 235A 真移植，判定形态 Paperclip MIT
validators，IPC ``voice.turns``）：200 轮轮转封顶、
note/finish 首匹配选取、finish 转写非空覆写门、
list 会话过滤与 limit 钳制。此前 Python 判定已删，
本模块只做分阶段探针适配保旧序短路：等值探针逐轮
到首匹配止（list 全探）、transcript 真值只在有匹配
时探、limit 比较先 ``< 100`` 后 ``> 1``。
typed facts 进 IPC（等值/真值布尔、计数、limit
比较布尔），转写原文、会话/轮次 id、事件状态、
时序键不进 IPC，值本地回填，时钟/uuid 与内存存储
留 Python 数据面。无自有 Space，信封走
global_legacy。核心不可用上抛 fail-closed，
绝不本地编造判定。冷路径（gateway/voice 诊断端点）。

怪癖保：轮转在 append 后恰好丢溢出部分；note/finish
只作用首个匹配轮；空 transcript 永不覆写已存转写；
list 钳制 ``max(1, min(100, limit))`` 按此序求值
（NaN 钳到 100，1 与 100 之间的 float 到切片处抛错）。
"""

from __future__ import annotations

import threading
import time
import uuid
from typing import Any

_MAX_TURNS = 200

_lock = threading.Lock()
_turns: list[dict[str, Any]] = []


def _now() -> float:
    return time.time()


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.voice_turns_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    return judge("voice_turns", GLOBAL_SPACE, params)


def _probe_matches(key: str, wanted: Any) -> list[bool]:
    """Old-order equality probes, stopping at the
    first match exactly where the legacy loop
    returned. Caller holds ``_lock``."""
    matches: list[bool] = []
    for turn in _turns:
        matched = bool(turn[key] == wanted)
        matches.append(matched)
        if matched:
            break
    return matches


def start_turn(conversation_id: str) -> dict[str, Any]:
    """开始一轮：返回轮次记录（调用方随后补各段时间戳）。"""
    turn = {
        "turn_id": f"vturn_{uuid.uuid4().hex[:12]}",
        "conversation_id": conversation_id,
        "started_at": _now(),
        "transcript": "",
        "reply_chars": 0,
        "interrupted": False,
        "interrupt_reason": "",
        "timings_ms": {
            "speech_end_to_transcribe": None,
            "transcribe": None,
            "first_token": None,
            "first_audio": None,
        },
        "events": [{"state": "listening", "at": _now()}],
        "ended_at": None,
    }
    with _lock:
        verdict = _judge({
            "phase": "start",
            "count_before": len(_turns),
        })
        _turns.append(turn)
        drop = verdict["drop"]
        if drop:
            del _turns[:drop]
    return turn


def note_event(turn_id: str, state: str) -> None:
    with _lock:
        matches = _probe_matches("turn_id", turn_id)
        verdict = _judge({"phase": "note", "matches": matches})
        index = verdict["index"]
        if index >= 0:
            _turns[index]["events"].append(
                {"state": state, "at": _now()})


def note_timing(turn_id: str, key: str, value_ms: float) -> None:
    with _lock:
        matches = _probe_matches("turn_id", turn_id)
        verdict = _judge({"phase": "note", "matches": matches})
        index = verdict["index"]
        if index >= 0:
            # Timing judgement is the voice authority:
            # NaN/Inf/negative/huge diagnostics read as
            # absent, never stored (voice-sweep 2026-12-26).
            from src.common.voice_value import timing_ms_or_none

            _turns[index]["timings_ms"][key] = timing_ms_or_none(value_ms)


def finish_turn(
    turn_id: str,
    *,
    transcript: str = "",
    reply_chars: int = 0,
    interrupted: bool = False,
    interrupt_reason: str = "",
) -> dict[str, Any] | None:
    with _lock:
        matches = _probe_matches("turn_id", turn_id)
        # Legacy probed transcript truthiness only
        # after a match, before any mutation.
        truthy = bool(transcript) if matches and matches[-1] else None
        verdict = _judge({
            "phase": "finish",
            "matches": matches,
            "transcript_truthy": truthy,
        })
        index = verdict["index"]
        if index < 0:
            return None
        turn = _turns[index]
        if verdict["set_transcript"]:
            turn["transcript"] = transcript
        turn["reply_chars"] = reply_chars
        turn["interrupted"] = interrupted
        turn["interrupt_reason"] = interrupt_reason
        turn["ended_at"] = _now()
        return dict(turn)


def list_turns(conversation_id: str, limit: int = 20) -> list[dict[str, Any]]:
    with _lock:
        matches = [
            bool(turn["conversation_id"] == conversation_id)
            for turn in _turns
        ]
        # Legacy clamp max(1, min(100, limit)) probed
        # in that order; the TS core decides the branch.
        lt_100 = bool(limit < 100)
        gt_1 = bool(limit > 1) if lt_100 else None
        verdict = _judge({
            "phase": "list",
            "matches": matches,
            "limit_lt_100": lt_100,
            "limit_gt_1": gt_1,
        })
        matching = [_turns[i] for i in verdict["indices"]]
        clamp = verdict["clamp"]
        if clamp == "hundred":
            sliced = matching[-100:]
        elif clamp == "one":
            sliced = matching[-1:]
        else:
            # Slice with the original limit object so
            # float TypeError / __index__ behaviour is
            # the legacy executor behaviour.
            sliced = matching[-limit:]
    return [dict(t) for t in sliced]


def reset_turns() -> None:
    """测试用：清空内存记录。"""
    with _lock:
        _turns.clear()
