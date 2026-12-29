import hashlib, json
from src.documents.toml_job import convert_toml_folder

def test_toml_to_json_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "配置2026.toml").write_text('"名称" = "贾维斯"\n"端口" = 19052\n"开关" = true\n"日期" = 2026-12-29\n["列表"]\n"项" = ["甲", 2]\n', encoding="utf-8")
    (src / "坏.toml").write_text("a = [\n", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_toml_folder(src, out)
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    data = json.loads((out / "配置2026.json").read_text(encoding="utf-8"))
    assert data == {"名称": "贾维斯", "端口": 19052, "开关": True, "日期": "2026-12-29", "列表": {"项": ["甲", 2]}}
    assert not (out / "坏.json").exists()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "配置2026.toml"][0]
    assert entry["output_sha256"] == hashlib.sha256((out / "配置2026.json").read_bytes()).hexdigest()

def test_toml_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_toml_folder(src, src / "out"); assert False
    except ValueError:
        pass
