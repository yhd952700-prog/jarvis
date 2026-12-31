import csv, hashlib
from src.documents.m3u_job import export_m3u_csv

def test_m3u_csv_no_url_or_path_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.m3u").write_text(
        '#EXTM3U\n#EXTINF:200,First Song\n/private/SECRET/one.mp3\n'
        '#EXTINF:180.5,Second\nhttps://example.com/SECRET/two.mp3?token=x\n',encoding="utf-8")
    (src/"b.m3u8").write_text('plain.mp3\nother.flac\n',encoding="utf-8")
    (src/"bad.m3u").write_text("#EXTM3U\n# only comments SECRET\n",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"m3u.csv"
    m=export_m3u_csv(src,out)
    assert m["converted"]==2 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==2
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["entry_count"]=="2" and rows[0]["total_duration_seconds"]=="380.5"
    assert rows[0]["first_title"]=="First Song" and rows[0]["has_extm3u"]=="true"
    assert rows[1]["entry_count"]=="2" and rows[1]["has_extm3u"]=="false"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob and "example.com" not in blob and "/private/" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_m3u_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_m3u_csv(src,src/"o.csv"); assert False
    except ValueError: pass
