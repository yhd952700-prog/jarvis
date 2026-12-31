import csv, hashlib, json
from src.documents.gpx_job import export_gpx_csv

GPX = """<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">
 <wpt lat="25.0330" lon="121.5654"><ele>10.5</ele><name>台北101</name></wpt>
 <trk><name>晨跑</name><trkseg>
  <trkpt lat="25.0340" lon="121.5660"><ele>12</ele><time>2026-12-29T01:00:00Z</time></trkpt>
  <trkpt lat="25.0350" lon="121.5670"><ele>13</ele><time>2026-12-29T01:01:00Z</time></trkpt>
 </trkseg></trk>
 <rte><name>路线</name><rtept lat="25.0400" lon="121.5700"><name>终点</name></rtept></rte>
</gpx>
"""

def test_gpx_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.gpx").write_text(GPX, encoding="utf-8")
    (src / "bad.gpx").write_text("not gpx at all", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "轨迹.csv"
    m = export_gpx_csv(src, out)
    assert m["converted"] == 1 and m["points"] == 4 and m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert [r["kind"] for r in rows] == ["wpt", "trkpt", "trkpt", "rtept"]
    assert rows[0]["name"] == "台北101" and rows[0]["lat"] == "25.0330"
    assert rows[1]["track"] == "晨跑" and rows[1]["time"] == "2026-12-29T01:00:00Z"
    assert rows[3]["name"] == "终点" and rows[3]["source"] == "a.gpx"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))["points"] == 4

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_gpx_csv(src, out); assert False
        except ValueError:
            pass
