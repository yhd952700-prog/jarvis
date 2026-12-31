import csv, hashlib
from src.documents.x3d_job import export_x3d_csv

X3D = """<?xml version="1.0"?>
<X3D profile="Immersive" version="3.3">
 <head><meta name="title" content="SecretTitleXYZ"/></head>
 <Scene>
  <Shape><Appearance><Material diffuseColor="0.111 0.222 0.333"/></Appearance>
   <Box size="9.111 9.222 9.333"/></Shape>
  <Shape><Sphere radius="7.777"/></Shape>
  <Transform translation="5.555 5.666 5.777"><Shape><Cone/></Shape></Transform>
  <Viewpoint description="SecretViewXYZ" position="1.111 2.222 3.333"/>
 </Scene>
</X3D>
"""
PLAIN = """<X3D><Scene><Shape><Cylinder/></Shape></Scene></X3D>
"""

def test_x3d_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.x3d").write_text(X3D, encoding="utf-8")
    (src / "b.x3d").write_text(PLAIN, encoding="utf-8")
    (src / "bad.x3d").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "x3d.csv"
    m = export_x3d_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.x3d"]["shape_count"] == "3"
    assert rows["a.x3d"]["geometry_count"] == "3"
    assert rows["a.x3d"]["transform_count"] == "1"
    assert rows["a.x3d"]["has_scene"] == "true"
    assert rows["a.x3d"]["has_material"] == "true"
    assert rows["b.x3d"]["has_material"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretViewXYZ", "0.111", "9.111", "7.777", "5.555"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_x3d_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_x3d_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
