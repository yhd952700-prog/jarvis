import hashlib, json
from src.documents.yaml_job import convert_yaml_folder

def test_yaml_to_json_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "配置2026.yaml").write_text("名称: 贾维斯\n端口: 19052\n开关: true\n列表:\n  - 甲\n  - 2\n", encoding="utf-8")
    (src / "清单.yml").write_text("- a\n- b\n", encoding="utf-8")
    (src / "坏.yaml").write_text("a: [1,\n", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_yaml_folder(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    data = json.loads((out / "配置2026.json").read_text(encoding="utf-8"))
    assert data == {"名称": "贾维斯", "端口": 19052, "开关": True, "列表": ["甲", 2]}
    assert json.loads((out / "清单.json").read_text(encoding="utf-8")) == ["a", "b"]
    assert not (out / "坏.json").exists()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "配置2026.yaml"][0]
    assert entry["output_sha256"] == hashlib.sha256((out / "配置2026.json").read_bytes()).hexdigest()

def test_yaml_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_yaml_folder(src, src / "out"); assert False
    except ValueError:
        pass
