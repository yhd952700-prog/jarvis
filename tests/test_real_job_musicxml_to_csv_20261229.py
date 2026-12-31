import csv, hashlib
from src.documents.musicxml_job import export_musicxml_csv

def test_musicxml_csv_counts_no_title_lyric_pitch_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.musicxml").write_text(
        '<score-partwise><work><work-title>SecretTitleXYZ</work-title></work>'
        '<part-list><score-part id="P1"><part-name>PianoSecret</part-name></score-part></part-list>'
        '<part id="P1"><measure number="1">'
        '<note><pitch><step>C</step><octave>9</octave></pitch><lyric><text>SecretLyric</text></lyric></note>'
        '<note><rest/></note></measure>'
        '<measure number="2"><note><pitch><step>D</step></pitch></note></measure></part>'
        '<part id="P2"><measure number="1"><note><pitch><step>E</step></pitch></note></measure></part>'
        '</score-partwise>',encoding="utf-8")
    (src/"bad.musicxml").write_text("<score-partwise></score-partwise>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"musicxml.csv"
    m=export_musicxml_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["part_count"]=="2" and rows[0]["measure_count"]=="3"
    assert rows[0]["note_count"]=="4" and rows[0]["has_lyrics"]=="true"
    assert rows[0]["has_rest"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SecretTitleXYZ" not in blob and "SecretLyric" not in blob
    assert "PianoSecret" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_musicxml_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_musicxml_csv(src,src/"o.csv"); assert False
    except ValueError: pass
