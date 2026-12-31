import hashlib, json
from src.documents.csv_job import convert_csv_folder

def test_csv_to_json_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "名单2026.csv").write_text(
        "姓名,城市,备注\n"
        "叶宏达, Tijuana,\"含,逗号\"\n"
        "贾维斯,,\"多行\n备注\"\n",
        encoding="utf-8-sig")
    (src / "坏行.csv").write_text("a,b\n1\n", encoding="utf-8")
    (src / "重复表头.csv").write_text("a,a\n1,2\n", encoding="utf-8")
    (src / "空.csv").write_text("", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_csv_folder(src, out)
    assert m["converted"] == 1 and m["failed"] == 3 and m["skipped"] == 1
    data = json.loads((out / "名单2026.json").read_text(encoding="utf-8"))
    assert data == [
        {"姓名": "叶宏达", "城市": " Tijuana", "备注": "含,逗号"},
        {"姓名": "贾维斯", "城市": "", "备注": "多行\n备注"},
    ]
    assert not (out / "坏行.json").exists()
    assert not (out / "重复表头.json").exists()
    assert not (out / "空.json").exists()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "名单2026.csv"][0]
    assert entry["rows"] == 2
    assert entry["output_sha256"] == hashlib.sha256(
        (out / "名单2026.json").read_bytes()).hexdigest()

def test_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_csv_folder(src, src / "out"); assert False
    except ValueError:
        pass
