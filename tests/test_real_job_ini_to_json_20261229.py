import hashlib, json
from src.documents.ini_job import convert_ini_folder

def test_ini_to_json_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "配置2026.ini").write_text(
        "[DEFAULT]\n语言 = 中文\n"
        "[服务]\n名称 = 贾维斯\n端口 = 19052\n比例 = 100%\n无值键\n"
        "[空节]\n", encoding="utf-8")
    (src / "坏.ini").write_text("没有节头 = x\n", encoding="utf-8")
    (src / "重复.cfg").write_text("[a]\nx = 1\n[a]\ny = 2\n", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_ini_folder(src, out)
    assert m["converted"] == 1 and m["failed"] == 2 and m["skipped"] == 1
    data = json.loads((out / "配置2026.json").read_text(encoding="utf-8"))
    assert data == {
        "DEFAULT": {"语言": "中文"},
        "服务": {"名称": "贾维斯", "端口": "19052", "比例": "100%",
                 "无值键": None},
        "空节": {},
    }
    assert not (out / "坏.json").exists()
    assert not (out / "重复.json").exists()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "配置2026.ini"][0]
    assert entry["output_sha256"] == hashlib.sha256(
        (out / "配置2026.json").read_bytes()).hexdigest()

def test_ini_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_ini_folder(src, src / "out"); assert False
    except ValueError:
        pass
