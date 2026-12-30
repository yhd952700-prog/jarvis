import csv, hashlib
from src.documents.torrent_job import export_torrent_csv

def _benc(x):
    if isinstance(x,int): return b"i"+str(x).encode()+b"e"
    if isinstance(x,bytes): return str(len(x)).encode()+b":"+x
    if isinstance(x,list): return b"l"+b"".join(_benc(i) for i in x)+b"e"
    if isinstance(x,dict): return b"d"+b"".join(_benc(k)+_benc(x[k]) for k in sorted(x))+b"e"
    raise TypeError(x)

def test_torrent_csv_no_tracker_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    info={b"name":b"ubuntu.iso",b"piece length":262144,b"length":1234567,b"private":1}
    data=_benc({b"announce":b"https://tracker.example/SECRET",b"info":info})
    (src/"a.torrent").write_bytes(data)
    info2={b"name":b"pack",b"piece length":16384,b"files":[
        {b"length":100,b"path":[b"a.txt"]},{b"length":250,b"path":[b"b.txt"]}]}
    (src/"b.torrent").write_bytes(_benc({b"info":info2}))
    (src/"bad.torrent").write_bytes(b"not bencode SECRET")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"torrent.csv"
    m=export_torrent_csv(src,out)
    assert m["converted"]==2 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==2
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["name"]=="ubuntu.iso" and rows[0]["total_bytes"]=="1234567"
    assert rows[0]["file_count"]=="1" and rows[0]["private"]=="1"
    assert rows[0]["infohash"]==hashlib.sha1(_benc(info)).hexdigest()
    assert rows[1]["name"]=="pack" and rows[1]["total_bytes"]=="350" and rows[1]["file_count"]=="2"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob and "tracker.example" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_torrent_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_torrent_csv(src,src/"o.csv"); assert False
    except ValueError: pass
