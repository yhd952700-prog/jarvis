import csv, hashlib, json
from src.documents.geojson_job import export_geojson_csv

GEOJSON = json.dumps({
    "type": "FeatureCollection",
    "features": [
        {"type": "Feature", "id": "a1",
         "geometry": {"type": "Point", "coordinates": [121.5654, 25.0330, 10.5]},
         "properties": {"name": "台北101", "kind": "地标"}},
        {"type": "Feature",
         "geometry": {"type": "LineString",
                      "coordinates": [[121.5, 25.0], [121.6, 25.1]]},
         "properties": {"name": "路线"}},
        {"type": "Feature", "geometry": None,
         "properties": {"name": "无几何"}},
    ],
}, ensure_ascii=False)

SINGLE = json.dumps({
    "type": "Feature", "id": 7,
    "geometry": {"type": "Point", "coordinates": [114.1694, 22.3193]},
    "properties": {"name": "香港"},
}, ensure_ascii=False)


def test_geojson_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.geojson").write_text(GEOJSON, encoding="utf-8")
    (src / "b.json").write_text(SINGLE, encoding="utf-8")
    (src / "bad.geojson").write_text('{"type":"Nope"}', encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "地图.csv"
    m = export_geojson_csv(src, out)
    assert m["converted"] == 2 and m["features"] == 4
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["id"] == "a1" and rows[0]["geometry_type"] == "Point"
    assert rows[0]["lon"] == "121.5654" and rows[0]["lat"] == "25.033"
    assert rows[0]["name"] == "台北101"
    assert json.loads(rows[0]["properties"])["kind"] == "地标"
    assert rows[1]["geometry_type"] == "LineString" and rows[1]["lon"] == ""
    assert rows[2]["geometry_type"] == "" and rows[2]["name"] == "无几何"
    assert rows[3]["id"] == "7" and rows[3]["name"] == "香港"
    assert rows[3]["source"] == "b.json"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["features"] == 4


def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_geojson_csv(src, out); assert False
        except ValueError:
            pass
