import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.common.google_value import (gw_count_value, gw_event_out, gw_id_or_raise, gw_keywords, gw_max_results_or_raise, gw_message_out, gw_message_rows, gw_query_or_raise, gw_sheet_values, gw_text_or_raise, gw_text_value, gw_values_or_raise)
from src.integrations.google_workspace import GmailClient, GoogleCalendarClient
SECRET = "sk-" + "A" * 40
class EvilStr(str):
    def strip(self): return SECRET
class EvilList(list):
    def __iter__(self): return iter([SECRET] * 5)
class EvilDict(dict):
    def get(self, k, d=None): raise RuntimeError(SECRET)
    def items(self): raise RuntimeError(SECRET)
class EvilInt(int):
    def __index__(self): return 9999

def test_evil_hooks_never_run():
    for fn in (lambda: gw_query_or_raise(EvilStr("hi")),
               lambda: gw_id_or_raise(EvilStr("abc")),
               lambda: gw_max_results_or_raise(EvilInt(10)),
               lambda: gw_text_or_raise(EvilStr("hi"), "title")):
        try:
            fn(); assert False
        except ValueError: pass
    assert gw_text_value(EvilStr("hi")) == ""
    assert gw_keywords(EvilList()) == []
    assert gw_keywords(EvilStr("hi")) == []
    assert gw_count_value(EvilStr("999")) == 0
    assert gw_message_rows(EvilDict()) == []
    assert gw_message_out(EvilDict(), "1")["id"] == "1"
    assert gw_event_out(EvilDict())["id"] == ""

def test_secret_bidi_never_ride():
    assert gw_message_rows({"messages": [{"id": "1", "api_key": SECRET, "threadId": SECRET}]}) == [{"id": "1"}]
    out = gw_message_out({"id": SECRET, "snippet": SECRET, "payload": {"headers": [{"name": "Subject", "value": SECRET}, {"name": "From", "value": "a@x.com"}]}}, "fallback")
    assert SECRET not in str(out) and out["from"] == "a@x.com"
    assert gw_text_value("hi\u202eevil") == ""
    try:
        gw_query_or_raise("hi\u202e"); assert False
    except ValueError: pass
    ev = gw_event_out({"id": "1", "summary": SECRET, "htmlLink": SECRET,
                       "conferenceData": {"entryPoints": [{"entryPointType": "video", "uri": "javascript:" + SECRET}]}})
    assert SECRET not in str(ev) and ev["meet_url"] == ""

def test_bounded_and_duplicate_header():
    assert len(gw_message_rows({"messages": [{"id": str(i)} for i in range(5000)]})) == 50
    out = gw_message_out({"id": "1", "payload": {"headers": [
        {"name": "From", "value": "a@x.com"}, {"name": "From", "value": "evil@x.com"}]}}, "1")
    assert out["from"] == ""
    assert len(gw_keywords(["k"] * 5000)) == 100
    rows = gw_sheet_values({"values": [["x"] * 5000] * 5000})
    assert len(rows) <= 10000 and len(rows[0]) <= 256
    assert sum(len(r) for r in rows) <= 100000
    for bad in ([["x"]] * 5000, EvilList(), [["x"] * 5000]):
        try:
            gw_values_or_raise(bad); assert False
        except ValueError: pass

def test_normal_paths_still_work():
    assert gw_query_or_raise("is:unread") == "is:unread"
    assert gw_max_results_or_raise(10) == 10
    assert gw_message_rows({"messages": [{"id": "1", "threadId": "t1"}]}) == [{"id": "1", "threadId": "t1"}]
    out = gw_message_out({"id": "1", "snippet": "hello", "payload": {"headers": [{"name": "From", "value": "A <a@x.com>"}, {"name": "Subject", "value": "Hi"}]}}, "1")
    assert out == {"id": "1", "from": "A <a@x.com>", "subject": "Hi", "date": "", "snippet": "hello"}
    assert gw_sheet_values({"values": [["a", 1]]}) == [["a", "1"]]
    assert gw_values_or_raise([["a", 1]]) == [["a", 1]]
    ev = gw_event_out({"id": "1", "summary": "Meet", "conferenceData": {"entryPoints": [{"entryPointType": "video", "uri": "https://meet.google.com/abc-defg-hij"}]}})
    assert ev["meet_url"] == "https://meet.google.com/abc-defg-hij"

def test_tampered_client_attrs():
    c = GmailClient.__new__(GmailClient)
    c.__dict__["_token"] = SECRET + " token with spaces"
    c.__dict__["_transport"] = None
    try:
        c._headers(); assert False
    except AssertionError: raise
    except Exception: pass
    cal = GoogleCalendarClient.__new__(GoogleCalendarClient)
    cal.__dict__["_calendar_id"] = EvilStr("primary")
    try:
        cal._base(); assert False
    except AssertionError: raise
    except Exception: pass
