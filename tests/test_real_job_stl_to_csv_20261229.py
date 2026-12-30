import csv, hashlib, struct
from src.documents.stl_job import export_stl_csv

def test_stl_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.stl").write_text(
        "solid SecretSolidXYZ\n"
        " facet normal 0.111 0.222 0.333\n"
        "  outer loop\n"
        "   vertex 1.111 2.222 3.333\n"
        "   vertex 4.444 5.555 6.666\n"
        "   vertex 7.777 8.888 9.999\n"
        "  endloop\n"
        " endfacet\n"
        " facet normal 0 0 1\n"
        "  outer loop\n"
        "   vertex 0 0 0\n   vertex 1 0 0\n   vertex 0 1 0\n"
        "  endloop\n endfacet\n"
        "endsolid SecretSolidXYZ\n",
        encoding="utf-8")
    tri = struct.pack("<12fH", 0, 0, 1, 1.111, 2, 3, 4, 5, 6, 7, 8, 9.999, 0)
    (src / "b.stl").write_bytes(b"SecretHeaderXYZ".ljust(80, b" ") + struct.pack("<I", 1) + tri)
    (src / "bad.stl").write_text("solid empty\nendsolid empty\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "stl.csv"
    m = export_stl_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.stl"]["format"] == "ascii"
    assert rows["a.stl"]["facet_count"] == "2"
    assert rows["a.stl"]["vertex_count"] == "6"
    assert rows["b.stl"]["format"] == "binary"
    assert rows["b.stl"]["facet_count"] == "1"
    assert rows["b.stl"]["vertex_count"] == "3"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretSolidXYZ", "SecretHeaderXYZ", "1.111", "7.777", "9.999"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_stl_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_stl_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
