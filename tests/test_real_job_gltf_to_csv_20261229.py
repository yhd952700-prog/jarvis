import csv, hashlib, json
from src.documents.gltf_job import export_gltf_csv

def test_gltf_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.gltf").write_text(json.dumps({
        "asset": {"version": "2.0", "generator": "SecretGenXYZ"},
        "scene": 0,
        "scenes": [{"name": "SecretSceneXYZ", "nodes": [0]}],
        "nodes": [{"name": "SecretNodeXYZ", "mesh": 0}, {"name": "SecretNode2XYZ"}],
        "meshes": [{"name": "SecretMeshXYZ", "primitives": []},
                   {"name": "SecretMesh2XYZ", "primitives": []}],
        "materials": [{"name": "SecretMatXYZ"}],
        "animations": [{"name": "SecretAnimXYZ", "channels": [], "samplers": []}],
        "images": [{"uri": "SecretUriXYZ.png"}],
        "buffers": [{"uri": "SecretBufXYZ.bin", "byteLength": 4}],
    }), encoding="utf-8")
    (src / "bad.gltf").write_text('{"asset": {"version": "2.0"}}', encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "gltf.csv"
    m = export_gltf_csv(src, out)
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 1
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["mesh_count"] == "2"
    assert rows[0]["material_count"] == "1"
    assert rows[0]["node_count"] == "2"
    assert rows[0]["animation_count"] == "1"
    assert rows[0]["has_scene"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretGenXYZ", "SecretSceneXYZ", "SecretNodeXYZ", "SecretMeshXYZ",
              "SecretMatXYZ", "SecretAnimXYZ", "SecretUriXYZ", "SecretBufXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_gltf_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_gltf_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
