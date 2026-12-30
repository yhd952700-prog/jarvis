import csv, hashlib
from src.documents.wrl_job import export_wrl_csv

WRL = """#VRML V2.0 utf8
# SecretCommentXYZ Shape Shape
WorldInfo { title "SecretTitleXYZ Shape" }
Transform { translation 5.555 5.666 5.777 children [
  Shape { appearance Appearance { material Material { diffuseColor 0.111 0.222 0.333 } }
          geometry Box { size 9.111 9.222 9.333 } }
  Shape { geometry Sphere { radius 7.777 } }
] }
Viewpoint { description "SecretViewXYZ" position 1.111 2.222 3.333 }
"""
PLAIN = """#VRML V2.0 utf8
Shape { geometry Cylinder { } }
"""

def test_wrl_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.wrl").write_text(WRL, encoding="utf-8")
    (src / "b.wrl").write_text(PLAIN, encoding="utf-8")
    (src / "bad.wrl").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "wrl.csv"
    m = export_wrl_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.wrl"]["shape_count"] == "2"
    assert rows["a.wrl"]["geometry_count"] == "2"
    assert rows["a.wrl"]["transform_count"] == "1"
    assert rows["a.wrl"]["has_material"] == "true"
    assert rows["a.wrl"]["has_viewpoint"] == "true"
    assert rows["b.wrl"]["has_material"] == "false"
    assert rows["b.wrl"]["has_viewpoint"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretCommentXYZ", "SecretTitleXYZ", "SecretViewXYZ", "0.111", "9.111", "7.777", "5.555"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_wrl_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_wrl_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
