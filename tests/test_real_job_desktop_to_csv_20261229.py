import csv, hashlib
from src.documents.desktop_job import export_desktop_csv

def test_desktop_csv_no_exec_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.desktop").write_text("[Desktop Entry]\nType=Application\nName=Alpha\nExec=/bin/alpha --token=SECRET123\nCategories=Utility;Network;\nTerminal=false\n",encoding="utf-8")
    (src/"b.desktop").write_text("[Desktop Entry]\nType=Link\nName=Beta\nURL=https://example.com/?token=SECRET123\n",encoding="utf-8")
    (src/"bad.desktop").write_text("not ini [[[",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"apps.csv"
    m=export_desktop_csv(src,out)
    assert m["converted"]==2 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==2
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]=={"source":"a.desktop","name":"Alpha","type":"Application","categories":"Utility;Network","terminal":"false","has_exec":"true","has_url":"false"}
    assert rows[1]["has_url"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET123" not in blob and "/bin/alpha" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_desktop_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_desktop_csv(src,src/"o.csv"); assert False
    except ValueError: pass
