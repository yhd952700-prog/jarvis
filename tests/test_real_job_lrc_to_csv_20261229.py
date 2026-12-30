import csv, hashlib
from src.documents.lrc_job import export_lrc_csv

LRC = """[ti:SecretTitleXYZ]
[ar:SecretArtistXYZ]
[al:SecretAlbumXYZ]
[00:01.00]SecretLyricOneXYZ
[00:05.50][00:10.00]SecretLyricTwoXYZ
[01:00.00]
"""
PLAIN = "[00:02.00]Plain line\n"

def test_lrc_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.lrc").write_text(LRC, encoding="utf-8")
    (src / "b.lrc").write_text(PLAIN, encoding="utf-8")
    (src / "bad.lrc").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "lrc.csv"
    m = export_lrc_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.lrc"]["timed_line_count"] == "3"
    assert rows["a.lrc"]["timestamp_count"] == "4"
    assert rows["a.lrc"]["has_title"] == "true"
    assert rows["a.lrc"]["has_artist"] == "true"
    assert rows["b.lrc"]["timed_line_count"] == "1"
    assert rows["b.lrc"]["has_title"] == "false"
    assert rows["b.lrc"]["has_artist"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretArtistXYZ", "SecretAlbumXYZ",
              "SecretLyricOneXYZ", "SecretLyricTwoXYZ", "Plain line"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_lrc_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_lrc_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
