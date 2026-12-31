import csv, hashlib
from src.documents.ply_job import export_ply_csv

def test_ply_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.ply").write_text(
        "ply\nformat ascii 1.0\ncomment SecretCommentXYZ\n"
        "element vertex 3\nproperty float x\nproperty float y\nproperty float z\n"
        "element face 1\nproperty list uchar int vertex_indices\nend_header\n"
        "1.111 2.222 3.333\n4.444 5.555 6.666\n7.777 8.888 9.999\n3 0 1 2\n",
        encoding="utf-8")
    (src / "b.ply").write_bytes(
        b"ply\nformat binary_little_endian 1.0\ncomment SecretBinXYZ\n"
        b"element vertex 2\nproperty float x\nproperty float y\nproperty float z\n"
        b"element face 0\nproperty list uchar int vertex_indices\nend_header\n"
        + b"\x00" * 24)
    (src / "bad.ply").write_text("not ply\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "ply.csv"
    m = export_ply_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.ply"]["format"] == "ascii"
    assert rows["a.ply"]["vertex_count"] == "3"
    assert rows["a.ply"]["face_count"] == "1"
    assert rows["a.ply"]["property_count"] == "4"
    assert rows["b.ply"]["format"] == "binary_little_endian"
    assert rows["b.ply"]["vertex_count"] == "2"
    assert rows["b.ply"]["face_count"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretCommentXYZ", "SecretBinXYZ", "1.111", "7.777", "9.999"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_ply_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_ply_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
