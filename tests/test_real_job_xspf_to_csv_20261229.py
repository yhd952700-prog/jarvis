import csv, hashlib
from src.documents.xspf_job import export_xspf_csv

def test_xspf_csv_counts_no_title_path_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.xspf").write_text(
        '<playlist xmlns="http://xspf.org/ns/0/" version="1"><title>SecretListXYZ</title>'
        '<trackList>'
        '<track><location>file:///secret/path1.mp3</location><title>SecretSong1</title><creator>SecretArtist</creator><duration>123000</duration></track>'
        '<track><location>https://example.invalid/secret2.mp3</location><title>SecretSong2</title></track>'
        '</trackList></playlist>',encoding="utf-8")
    (src/"bad.xspf").write_text("<playlist></playlist>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"xspf.csv"
    m=export_xspf_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["track_count"]=="2" and rows[0]["location_count"]=="2"
    assert rows[0]["has_duration"]=="true" and rows[0]["total_duration_ms"]=="123000"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretListXYZ","SecretSong1","SecretArtist","secret/path1","example.invalid"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_xspf_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_xspf_csv(src,src/"o.csv"); assert False
    except ValueError: pass
