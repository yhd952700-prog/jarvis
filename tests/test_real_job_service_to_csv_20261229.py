import csv, hashlib
from src.documents.service_job import export_service_csv

def test_service_csv_no_secret_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"alpha.service").write_text(
        "[Unit]\nDescription=Alpha worker\nAfter=network.target\n\n"
        "[Service]\nType=simple\nExecStart=/usr/bin/alpha --token SECRET123\n"
        "Environment=API_KEY=SECRET456\nRestart=on-failure\n\n"
        "[Install]\nWantedBy=multi-user.target\n", encoding="utf-8")
    (src/"bad.service").write_text("not a unit at all\n", encoding="utf-8")
    (src/"x.txt").write_text("skip", encoding="utf-8")
    out=tmp_path/"out"/"service.csv"
    m=export_service_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==7
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]=={"source":"alpha.service","section":"Unit","key":"Description","value":"Alpha worker","has_value":"true"}
    by_key={r["key"]:r for r in rows}
    assert by_key["ExecStart"]["value"]=="" and by_key["ExecStart"]["has_value"]=="true"
    assert by_key["Environment"]["value"]==""
    assert by_key["Restart"]["value"]=="on-failure"
    assert by_key["WantedBy"]["value"]=="multi-user.target"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET123" not in blob and "SECRET456" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_service_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_service_csv(src,src/"o.csv"); assert False
    except ValueError: pass
