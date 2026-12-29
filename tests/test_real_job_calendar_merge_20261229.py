import hashlib, json
from icalendar import Calendar
from src.documents.calendar_merge_job import merge_calendars

ICS_A = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//a//CN\r\n"
    "BEGIN:VEVENT\r\nUID:evt-1@test\r\nDTSTAMP:20261229T000000Z\r\n"
    "DTSTART:20270101T090000Z\r\nDTEND:20270101T100000Z\r\n"
    "SUMMARY:新年计划会\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nUID:evt-2@test\r\nDTSTAMP:20261229T000000Z\r\n"
    "DTSTART:20270102T090000Z\r\nSUMMARY:订机票\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)
ICS_B = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//b//CN\r\n"
    "BEGIN:VEVENT\r\nUID:evt-1@test\r\nDTSTAMP:20261229T000000Z\r\n"
    "DTSTART:20270101T090000Z\r\nSUMMARY:重复的新年计划会\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nUID:evt-3@test\r\nDTSTAMP:20261229T000000Z\r\n"
    "DTSTART:20270103T090000Z\r\nSUMMARY:陪聊天\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)


def test_calendar_merge_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "工作.ics").write_text(ICS_A, encoding="utf-8")
    (src / "生活.ics").write_text(ICS_B, encoding="utf-8")
    (src / "坏.ics").write_text("not a calendar", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "合并日历.ics"
    m = merge_calendars(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["events"] == 3 and m["duplicates"] == 1
    cal = Calendar.from_ical(out.read_bytes())
    events = [c for c in cal.walk() if c.name == "VEVENT"]
    assert [str(e.get("UID")) for e in events] == [
        "evt-1@test", "evt-2@test", "evt-3@test"]
    assert str(events[0].get("SUMMARY")) == "新年计划会"
    man = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    entry = [e for e in man["files"] if e["source"] == "生活.ics"][0]
    assert entry["events"] == 1 and entry["duplicates"] == 1


def test_calendar_merge_rejects(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for bad_out in (src / "x.ics", tmp_path / "x.txt"):
        try:
            merge_calendars(src, bad_out); assert False
        except ValueError:
            pass
