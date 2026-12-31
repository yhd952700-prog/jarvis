import csv, hashlib
from src.documents.log_job import export_log_csv

def test_log_csv_no_content_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"app.log").write_text(
        "2026-12-29T10:00:00 INFO start SECRET\n"
        "2026-12-29T10:01:00 ERROR boom SECRET\n"
        "2026-12-29T10:02:00 WARNING slow SECRET\n"
        "plain line SECRET\n", encoding="utf-8")
    (src/"bad.log").write_bytes(b"\xff\xfe SECRET")
    (src/"x.txt").write_text("skip", encoding="utf-8")
    out=tmp_path/"out"/"log.csv"
    m=export_log_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["source"]=="app.log" and rows[0]["lines"]=="4"
    assert rows[0]["error_lines"]=="1" and rows[0]["warning_lines"]=="1"
    assert rows[0]["first_timestamp"]=="2026-12-29T10:00:00"
    assert rows[0]["last_timestamp"]=="2026-12-29T10:02:00"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_log_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_log_csv(src,src/"o.csv"); assert False
    except ValueError: pass
