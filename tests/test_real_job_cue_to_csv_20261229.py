import csv, hashlib
from src.documents.cue_job import export_cue_csv

def test_cue_csv_no_rem_or_path_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.cue").write_text(
        'REM SECRET comment\nPERFORMER "The Band"\nTITLE "Greatest Hits"\n'
        'FILE "/private/SECRET/album.wav" WAVE\n'
        '  TRACK 01 AUDIO\n    TITLE "One"\n    INDEX 01 0:00:00\n'
        '  TRACK 02 AUDIO\n    TITLE "Two"\n    INDEX 01 3:20:00\n',encoding="utf-8")
    (src/"b.cue").write_text(
        'TITLE "Single"\nFILE "x.flac" WAVE\n  TRACK 01 AUDIO\n    INDEX 01 0:00:00\n',encoding="utf-8")
    (src/"bad.cue").write_text("not a cue SECRET\n",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"cue.csv"
    m=export_cue_csv(src,out)
    assert m["converted"]==2 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==2
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["title"]=="Greatest Hits" and rows[0]["performer"]=="The Band"
    assert rows[0]["track_count"]=="2" and rows[0]["file_count"]=="1"
    assert rows[0]["first_track_title"]=="One"
    assert rows[1]["title"]=="Single" and rows[1]["track_count"]=="1"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob and "/private/" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_cue_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_cue_csv(src,src/"o.csv"); assert False
    except ValueError: pass
