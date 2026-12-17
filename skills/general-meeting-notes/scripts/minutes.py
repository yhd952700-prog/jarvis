"""general-meeting-notes entrypoint: minutes.

Chain: verbatim transcript -> marker extraction -> structured minutes
(decisions / action items / open questions / summary).

Contract (same as the Windows skill runner): params arrive in the
``JARVIS_SKILL_PARAMS`` env var (JSON, written by the runner from
input.json); the result is a single JSON object on stdout.

This skill only extracts from the transcript it is given. It never
invents speech, never claims to have transcribed audio, and never does
semantic understanding: that needs a model call, which is outside this
script (see the ``notes`` field in the output and SKILL.md).

Pure stdlib. No network, no file reads, no file writes.
"""

from __future__ import annotations

import json
import os
import re
import sys

SKILL = "general-meeting-notes"
VERSION = "1.0.0"

# Decision markers. Strong ones state a decision outright; weak ones
# (通过 / 同意) can also appear in other senses, so a line matched only
# by a weak marker is flagged low_confidence.
DECISION_STRONG = ("决定", "决议", "就这么定", "已通过", "表决通过", "定下来")
DECISION_WEAK = ("通过", "同意")

# Action markers. Strong ones name an owner or a deadline; weak ones
# (之前 / 下周) only imply timing, so a line matched only by a weak
# marker is flagged low_confidence.
ACTION_STRONG = ("负责", "去做", "完成", "截止")
ACTION_WEAK = ("之前", "下周")

# Open-question markers. A line ending in ？ is a question; a line that
# only contains 吗 / 是否 / 需确认 / 待定 without a ？ is flagged
# low_confidence (it may be a statement, e.g. a 待定 item).
QUESTION_MARKERS = ("吗", "是否", "需确认", "待定")

# Date expressions extracted verbatim into an action item's due field.
DUE_RE = re.compile(
    r"(\d{1,2}月\d{1,2}[日号]|下周[一二三四五六日天]?|本周[一二三四五六日天]|明天|后天|月底)"
)


def _decision_low_confidence(text: str):
    """None if the line is not a decision; else its low_confidence flag."""
    if any(marker in text for marker in DECISION_STRONG):
        return False
    if any(marker in text for marker in DECISION_WEAK):
        return True
    return None


def _action_low_confidence(text: str):
    """None if the line is not an action item; else its low_confidence flag."""
    if any(marker in text for marker in ACTION_STRONG):
        return False
    if any(marker in text for marker in ACTION_WEAK):
        return True
    return None


def _question_low_confidence(text: str):
    """None if the line is not an open question; else its low_confidence flag."""
    if text.rstrip().endswith("？"):
        return False
    if any(marker in text for marker in QUESTION_MARKERS):
        return True
    return None


def _find_owner(text: str, speaker: str, attendees) -> str:
    """Owner: a named attendee mentioned in the line, else the speaker."""
    best = ""
    for name in attendees:
        if name and name in text and len(name) > len(best):
            best = name
    return best or speaker


def build_minutes(title: str, date: str, attendees, transcript) -> dict:
    decisions = []
    action_items = []
    open_questions = []
    speakers = set()
    for turn in transcript:
        speaker = str(turn.get("speaker") or "").strip()
        text = str(turn.get("text") or "")
        if speaker:
            speakers.add(speaker)
        if not text.strip():
            continue
        low = _decision_low_confidence(text)
        if low is not None:
            decisions.append(
                {"speaker": speaker, "text": text, "low_confidence": low}
            )
        low = _action_low_confidence(text)
        if low is not None:
            due = DUE_RE.search(text)
            action_items.append(
                {
                    "speaker": speaker,
                    "owner": _find_owner(text, speaker, attendees),
                    "text": text,
                    "due": due.group(1) if due else None,
                    "low_confidence": low,
                }
            )
        low = _question_low_confidence(text)
        if low is not None:
            open_questions.append(
                {"speaker": speaker, "text": text, "low_confidence": low}
            )
    return {
        "skill": SKILL,
        "version": VERSION,
        "title": title,
        "date": date,
        "attendees": list(attendees),
        "decisions": decisions,
        "action_items": action_items,
        "open_questions": open_questions,
        "summary": {
            "speaker_count": len(speakers),
            "turn_count": len(transcript),
            "decision_count": len(decisions),
            "action_item_count": len(action_items),
            "open_question_count": len(open_questions),
        },
        "notes": [
            "本技能只根据给定的逐字稿做标记抽取，不做音频转写；音频转写需语音 STT 能力。",
            "语义级纪要（归纳、判断、改写、消歧）需模型调用，不在本脚本内；"
            "低置信度抽取项已标 low_confidence，请人工复核后再采用。",
        ],
    }


def _fail(message: str) -> int:
    print(json.dumps({"status": "failed", "error": message},
                     ensure_ascii=False))
    return 1


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        return _fail(f"参数不是合法 JSON：{exc}")
    if not isinstance(params, dict):
        return _fail("参数须为 JSON 对象。")
    title = params.get("title") or ""
    date = params.get("date") or ""
    attendees = params.get("attendees") or []
    transcript = params.get("transcript")
    if not isinstance(title, str):
        return _fail("title 须为字符串。")
    if not isinstance(date, str):
        return _fail("date 须为字符串。")
    if not isinstance(attendees, list) or not all(
        isinstance(name, str) for name in attendees
    ):
        return _fail("attendees 须为字符串列表。")
    if not isinstance(transcript, list):
        return _fail("transcript 须为列表。")
    for turn in transcript:
        if not isinstance(turn, dict) or not isinstance(turn.get("text"), str):
            return _fail("transcript 每条须为对象，且含字符串 text。")
        speaker = turn.get("speaker")
        if speaker is not None and not isinstance(speaker, str):
            return _fail("transcript 每条的 speaker 须为字符串。")
    result = build_minutes(title.strip(), date.strip(),
                           [name.strip() for name in attendees if name.strip()],
                           transcript)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
