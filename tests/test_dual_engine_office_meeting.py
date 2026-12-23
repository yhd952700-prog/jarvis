"""Office-meeting judgement sole authority is the
TS core (dual213 A): src/office/meeting_minutes.py
judges through
sidecar/src/office-meeting-judgement.ts via the
resident test transport injected in conftest; only
typed facts (probe outcomes, exact float facts,
comparison matrices) cross IPC -- transcript text,
speaker names and titles never do -- and a core
outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.office_meeting_judgement as contract
from src.office import OfficeError
from src.office.meeting_minutes import align_transcript, minutes_input


def test_align_max_overlap_sorted_unknown_counted():
    segments = [
        {"start": 1.0, "end": 2.0, "text": " second "},
        {"start": 0.0, "end": 1.0, "text": "first", "speaker": 7},
        {"start": 9.0, "end": 10.0, "text": "orphan"},
        {"start": 3.0, "end": 4.0, "text": "   "},
    ]
    turns = [
        {"start": 0.5, "end": 2.5, "speaker": "a"},
        {"start": 1.0, "end": 2.0, "speaker": "b"},
    ]
    result = align_transcript(
        segments, turns, space_id="sp1",
        speaker_names={"a": "Alice", 7: "Seven"})
    assert result["space_id"] == "sp1"
    assert [t["text"] for t in result["transcript"]] == [
        "first", "second", "orphan"]
    assert [t["speaker"] for t in result["transcript"]] == [
        "Seven", "Alice", "未知说话人"]
    assert result["attendees"] == ["Seven", "Alice"]
    assert result["unknown_speaker_count"] == 1
    assert result["needs_review"] is True


def test_minutes_input_projection():
    result = minutes_input(
        "Weekly", "2026-12-23",
        [{"start": 0, "end": 1, "text": "hi", "speaker": 1}],
        space_id="sp1")
    assert result == {
        "title": "Weekly", "date": "2026-12-23",
        "attendees": ["说话人#1"],
        "transcript": [{"speaker": "说话人#1", "text": "hi"}],
        "needs_review": True,
    }


def test_shape_errors_keep_legacy_messages():
    with pytest.raises(OfficeError, match="必须带 space_id"):
        align_transcript([], space_id=" ")
    with pytest.raises(OfficeError, match="说话人轮次 start/end"):
        align_transcript(
            [], [{"start": "x", "end": 1, "speaker": 1}],
            space_id="sp1")
    with pytest.raises(OfficeError, match="转写段 时间段非法"):
        align_transcript(
            [{"start": 2, "end": 1, "text": "x"}], space_id="sp1")
    with pytest.raises(OfficeError, match="缺 speaker"):
        align_transcript(
            [], [{"start": 0, "end": 1}], space_id="sp1")


def test_tie_breaks_text_then_speaker():
    segments = [
        {"start": 0, "end": 1, "text": "b", "speaker": 2},
        {"start": 0, "end": 1, "text": "a", "speaker": 9},
        {"start": 0, "end": 1, "text": "a", "speaker": 1},
    ]
    result = align_transcript(segments, space_id="sp1")
    assert [(t["text"], t["speaker"])
            for t in result["transcript"]] == [
        ("a", "说话人#1"), ("a", "说话人#9"),
        ("b", "说话人#2")]


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        align_transcript([], space_id="sp1")
