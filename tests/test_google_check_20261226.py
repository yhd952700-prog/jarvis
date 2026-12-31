"""google-check 守卫：Gmail/Calendar/Sheets 残留面形状（离线 mock）。"""
import httpx
import pytest

from src.integrations.base_adapter import IntegrationConfig
from src.integrations.google_sheets_adapter import GoogleSheetsAdapter
from src.integrations.google_workspace import (
    GmailClient, GoogleCalendarClient, GoogleWorkspaceNotConfiguredError,
    apply_mail_rules)


def _transport(payload, calls=None):
    def handler(request):
        if calls is not None:
            calls.append((request.method, str(request.url)))
        return httpx.Response(200, json=payload)
    return httpx.MockTransport(handler)


def test_token_and_calendar_id_shape():
    for bad in (123, ["t"], "a\r\nX-Evil: 1", "a b"):
        with pytest.raises(GoogleWorkspaceNotConfiguredError):
            GmailClient(token=bad, transport=_transport({}))
    with pytest.raises(ValueError):
        GoogleCalendarClient(token="tok", calendar_id=["x"],
                             transport=_transport({}))


def test_gmail_write_shape_zero_call_and_read_cleaning():
    calls = []
    client = GmailClient(token="tok", transport=_transport(
        {"messages": [{"id": {"token": "S"}}, "junk", {"id": "m1"}]}, calls))
    for kwargs in ({"query": {"q": 1}}, {"query": ["a"]},
                   {"query": "a\x00b"}, {"max_results": "x"}):
        with pytest.raises(ValueError):
            client.list_messages(**kwargs)
    assert calls == []
    assert client.list_messages() == [{}, {"id": "m1"}]


def test_gmail_get_message_cleaning():
    payload = {"id": {"x": 1}, "snippet": ["s"],
               "payload": {"headers": [
                   {"name": "From", "value": {"token": "S"}},
                   {"name": "Subject", "value": "hi"}]}}
    client = GmailClient(token="tok", transport=_transport(payload))
    out = client.get_message("m1")
    assert out == {"id": "m1", "from": "", "subject": "hi",
                   "date": "", "snippet": ""}


def test_mail_rules_bare_string_and_garbage():
    rule = {"id": "r", "name": "n",
            "match_subject_contains": "待办", "match_from_contains": []}
    # 裸串是一个关键词，不是逐字拆
    assert apply_mail_rules({"subject": "x待y"}, rules=[rule]) is None
    assert apply_mail_rules({"subject": "请待办"}, rules=[rule]) is not None
    assert apply_mail_rules(["x"]) is None
    assert apply_mail_rules({"subject": {"t": 1}}, rules=[
        {"match_subject_contains": [123, None]}]) is None
    assert apply_mail_rules({"subject": "hi"}, rules="junk") is None


def test_calendar_write_shape_zero_call():
    calls = []
    client = GoogleCalendarClient(token="tok",
                                  transport=_transport({}, calls))
    for fn in (lambda: client.list_events(max_results="x"),
               lambda: client.list_events(time_min={"t": 1}),
               lambda: client.create_event({"t": 1}, "2026-01-01T00:00:00Z"),
               lambda: client.create_event("", "2026-01-01T00:00:00Z"),
               lambda: client.create_event("t", ""),
               lambda: client.update_event("e1"),
               lambda: client.update_event("e1", bogus="x"),
               lambda: client.update_event(["e"], title="x"),
               lambda: client.delete_event({"e": 1})):
        with pytest.raises(ValueError):
            fn()
    assert calls == []


def test_calendar_read_cleaning():
    payload = {"items": [
        {"id": "e1", "summary": {"t": 1}, "start": "bad",
         "conferenceData": {"entryPoints": "bad"}},
        "junk",
        {"id": "e2", "summary": "ok",
         "start": {"dateTime": "2026-01-01T00:00:00Z"},
         "end": {"date": "2026-01-02"},
         "conferenceData": {"entryPoints": [
             "junk", {"entryPointType": "video",
                      "uri": "https://meet.google.com/abc-defg-hij"}]}}]}
    client = GoogleCalendarClient(token="tok",
                                  transport=_transport(payload))
    out = client.list_events()
    assert out[0]["id"] == "e1" and out[0]["title"] == ""
    assert out[0]["start"] == "" and out[0]["meet_url"] == ""
    assert out[1]["title"] == "ok"
    assert out[1]["meet_url"] == "https://meet.google.com/abc-defg-hij"
    bad = GoogleCalendarClient(token="tok", transport=_transport(["x"]))
    assert bad.list_events() == []


def _sheets(payload, calls=None):
    cfg = IntegrationConfig(
        name="google_sheets", base_url="https://sheets.googleapis.com/v4",
        access_token="tok")
    return GoogleSheetsAdapter(cfg, transport=_transport(payload, calls))


def test_sheets_read_cleaning_and_shape():
    calls = []
    adapter = _sheets({"values": [["a", {"token": "S"}, 5, True],
                                   "row", 123, ["b"]]}, calls)
    assert adapter.get_values("sid", "A1:B2") == [["a", "", "5", ""], ["b"]]
    for args in (({"x": 1}, "A1"), ("sid", ["A1"]), ("", "A1"),
                 ("sid", "")):
        with pytest.raises(ValueError):
            adapter.get_values(*args)
    assert len(calls) == 1


def test_sheets_write_shape_before_approval_and_counts():
    calls = []
    adapter = _sheets({"spreadsheetId": {"x": 1}, "updates": "bad",
                       "updatedRows": "x", "updatedCells": True}, calls)
    # 形状垃圾在审批门之前拒绝（不烧审批、不发请求）
    for values in ("row", [["a"], "row"], [[{"t": 1}]], []):
        with pytest.raises(ValueError):
            adapter.append_values("sid", "Sheet1", values)
    with pytest.raises(ValueError):
        adapter.append_values("sid", "Sheet1", [["a"]],
                              value_input_option="BOGUS")
    assert calls == []
