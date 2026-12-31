import csv, hashlib
from src.documents.hosts_job import export_hosts_csv

def test_hosts_csv_no_comment_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"office.hosts").write_text(
        "# SECRET comment\n127.0.0.1 localhost # local SECRET\n"
        "192.168.1.10 nas.local printer.local\n::1 ip6-localhost\n", encoding="utf-8")
    (src/"bad.hosts").write_text("999.1.1.1 nope.local\n", encoding="utf-8")
    (src/"x.txt").write_text("skip", encoding="utf-8")
    out=tmp_path/"out"/"hosts.csv"
    m=export_hosts_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==3
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[1]=={"source":"office.hosts","address":"192.168.1.10","family":"ipv4","hostnames":"nas.local printer.local","hostname_count":"2"}
    assert rows[2]["family"]=="ipv6"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_hosts_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_hosts_csv(src,src/"o.csv"); assert False
    except ValueError: pass
