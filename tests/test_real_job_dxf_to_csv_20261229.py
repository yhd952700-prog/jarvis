import csv, hashlib
from src.documents.dxf_job import export_dxf_csv

DXF = """  0
SECTION
  2
ENTITIES
  0
LINE
  8
SecretLayerXYZ
 10
1.111
 20
2.222
 11
3.333
 21
4.444
  0
CIRCLE
  8
SecretLayerXYZ
 10
5.555
 20
6.666
 40
7.777
  0
TEXT
  8
SecretLayerXYZ
 10
8.888
 20
9.999
  1
SecretTextXYZ
  0
LWPOLYLINE
  8
SecretLayerXYZ
 90
3
 10
1.111
 20
2.222
  0
ENDSEC
  0
EOF
"""

def test_dxf_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.dxf").write_text(DXF, encoding="utf-8")
    (src / "bad.dxf").write_text("not dxf\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "dxf.csv"
    m = export_dxf_csv(src, out)
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 1
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.dxf"]["entity_count"] == "4"
    assert rows["a.dxf"]["line_count"] == "1"
    assert rows["a.dxf"]["circle_count"] == "1"
    assert rows["a.dxf"]["polyline_count"] == "1"
    assert rows["a.dxf"]["text_count"] == "1"
    assert rows["a.dxf"]["has_entities"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretLayerXYZ", "SecretTextXYZ", "1.111", "7.777", "9.999"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_dxf_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_dxf_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
