import csv, hashlib, io, json
from src.documents.calendar_job import export_calendar_csv

ICS = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//x//y//EN\r\n"
 "BEGIN:VEVENT\r\nUID:1@x\r\nDTSTAMP:20261229T000000Z\r\nDTSTART:20270101T090000Z\r\nDTEND:20270101T100000Z\r\nSUMMARY:新年会议\r\nLOCATION:香港办公室\r\nDESCRIPTION:季度\\, 复盘\r\nEND:VEVENT\r\n"
 "BEGIN:VEVENT\r\nUID:2@x\r\nDTSTAMP:20261229T000000Z\r\nDTSTART;VALUE=DATE:20270105\r\nSUMMARY:全天活动\r\nEND:VEVENT\r\n"
 "END:VCALENDAR\r\n")

def test_ics_folder_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "日历2026.ics").write_text(ICS, encoding="utf-8")
    (src / "坏日历.ics").write_bytes(b"not a calendar \x00\x01")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "calendar.csv"
    m = export_calendar_csv(src, out)
    assert m["converted"] == 1 and m["events"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.reader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert rows[0] == ["summary", "start", "end", "location", "description", "uid", "source"]
    assert rows[1][0] == "新年会议" and "2027-01-01" in rows[1][1] and "09:00" in rows[1][1]
    assert rows[1][3] == "香港办公室" and rows[1][5] == "1@x"
    assert rows[2][0] == "全天活动" and "2027-01-05" in rows[2][1]
    man = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_calendar_to_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_calendar_csv(src, src / "out.csv"); assert False
    except ValueError:
        pass
