import csv, hashlib
from src.documents.off_job import export_off_csv

OFF = """OFF
# SecretCommentXYZ
4 2 0
0.111 0.222 0.333
1.111 0.222 0.333
1.111 1.222 0.333
0.111 1.222 0.333
3 0 1 2
4 0 1 2 3
"""
COFF = """COFF
3 1 0
9.111 9.222 9.333 255 0 0 255
8.111 9.222 9.333 0 255 0 255
8.111 8.222 9.333 0 0 255 255
3 0 1 2
"""

def test_off_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.off").write_text(OFF, encoding="utf-8")
    (src / "b.off").write_text(COFF, encoding="utf-8")
    (src / "bad.off").write_text("not off\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "off.csv"
    m = export_off_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.off"]["vertex_count"] == "4"
    assert rows["a.off"]["face_count"] == "2"
    assert rows["a.off"]["triangle_face_count"] == "1"
    assert rows["a.off"]["quad_face_count"] == "1"
    assert rows["a.off"]["has_color"] == "false"
    assert rows["b.off"]["has_color"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretCommentXYZ", "0.111", "9.111", "255"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_off_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_off_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
