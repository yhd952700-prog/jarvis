"""Meeting link platform judgement: TS sole authority (dual125 A).

The meeting-link judgement of src/gateway/meetings.py
(Meet over Teams over Zoom platform priority regardless of
position in the text, empty platform when no link is found,
join-hint variant selection) lives in
sidecar/src/meeting-link.ts; Python only extracts typed facts
(per-event meet/teams/zoom regex-hit booleans) and refills the
meeting URL locally by chosen platform. Location, description
and meeting URLs never cross IPC. Core unavailable fails
closed.
"""
from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from src.dual_engine import meeting_link as contract
from src.gateway import meetings as meetings_module


def _event(location="", description=""):
    return SimpleNamespace(
        id="evt-1",
        title="Weekly sync",
        start=datetime(2026, 12, 22, 10, 0, tzinfo=UTC),
        end=datetime(2026, 12, 22, 11, 0, tzinfo=UTC),
        location=location,
        description=description,
        source="local",
    )


def test_contract_methods_and_envelope():
    assert "resolve" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_meeting_url_priority_through_ts_core():
    # Zoom appears first in the text; Meet still wins by priority.
    link = meetings_module._meeting_url(
        "https://zoom.us/j/123456",
        "backup https://meet.google.com/abc-defg-hij",
    )
    assert link == {
        "url": "https://meet.google.com/abc-defg-hij",
        "platform": "meet",
    }
    link = meetings_module._meeting_url(
        "",
        "https://zoom.us/j/123456 or "
        "https://teams.microsoft.com/l/meetup-join/xyz",
    )
    assert link["platform"] == "teams"
    assert link["url"].startswith("https://teams.microsoft.com/")
    assert meetings_module._meeting_url("office", "no link") == {
        "url": "",
        "platform": "",
    }
    assert meetings_module._meeting_url(None, None) == {
        "url": "",
        "platform": "",
    }


def test_event_out_and_join_info_through_ts_core():
    out = meetings_module._event_out(
        _event(location="https://us02web.zoom.us/j/987654"))
    assert out["meeting_platform"] == "zoom"
    assert out["meeting_url"] == "https://us02web.zoom.us/j/987654"
    assert out["bot_attended"] is False
    join = meetings_module._join_info(_event(description="agenda"))
    assert join["meeting_url"] == ""
    assert "没有会议链接" in join["join_hint"]
    join = meetings_module._join_info(
        _event(location="https://meet.google.com/abc-defg-hij"))
    assert "点 meeting_url 进会" in join["join_hint"]


def test_batch_event_outs_one_plan():
    events = [
        _event(location="https://meet.google.com/abc-defg-hij"),
        _event(description="plain room"),
        _event(location="https://zoom.us/j/123456"),
    ]
    outs = meetings_module._event_outs(events)
    assert [o["meeting_platform"] for o in outs] == [
        "meet", "", "zoom"]
    joins = meetings_module._join_infos(events)
    assert [bool(j["meeting_url"]) for j in joins] == [
        True, False, True]


def test_core_unavailable_fails_closed(monkeypatch):
    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        meetings_module._meeting_url(
            "https://meet.google.com/abc-defg-hij", "")
