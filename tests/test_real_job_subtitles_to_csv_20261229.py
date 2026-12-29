import csv, hashlib, json
from src.documents.subtitles_job import export_subtitles_csv

SRT = """1
00:00:01,000 --> 00:00:02,500
你好世界

2
00:00:03,000 --> 00:00:04,000
第二句
"""
VTT = """WEBVTT

00:05.000 --> 00:06.500
Hello there

00:07.000 --> 00:08.000
你好世界
"""

def test_subtitles_to_csv_dedupes_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.srt").write_text(SRT, encoding="utf-8")
    (src / "b.vtt").write_text(VTT, encoding="utf-8")
    (src / "bad.srt").write_text("not subtitles at all", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "字幕.csv"
    m = export_subtitles_csv(src, out)
    assert m["converted"] == 2 and m["cues"] == 4 and m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert [r["text"] for r in rows] == ["你好世界", "第二句", "Hello there", "你好世界"]
    assert rows[0]["start_ms"] == "1000" and rows[0]["end_ms"] == "2500"
    assert rows[0]["start"] == "00:00:01.000" and rows[2]["source"] == "b.vtt"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))["cues"] == 4

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_subtitles_csv(src, out); assert False
        except ValueError:
            pass
