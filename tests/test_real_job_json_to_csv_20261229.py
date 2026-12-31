import csv, hashlib, io, json
from src.documents.json_job import export_json_csv

def test_json_folder_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "订单2026.json").write_text(json.dumps(
        [{"name": "叶宏达", "qty": 3, "paid": True, "tags": ["急", "空运"]},
         {"name": "客户乙", "qty": 1, "note": None}], ensure_ascii=False),
        encoding="utf-8")
    (src / "单条.jsonl").write_text(
        '{"name": "客户丙", "qty": 2}\nnot json\n{"name": "客户丁"}\n',
        encoding="utf-8")
    (src / "坏文件.json").write_text("{broken", encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "records.csv"
    m = export_json_csv(src, out)
    assert m["converted"] == 2 and m["records"] == 4
    assert m["failed"] == 1 and m["failed_lines"] == 1 and m["skipped"] == 1
    rows = list(csv.reader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert rows[0] == ["name", "qty", "paid", "tags", "note", "source"]
    by_name = {r[0]: r for r in rows[1:]}
    assert by_name["叶宏达"][1] == "3" and by_name["叶宏达"][2] == "true"
    assert json.loads(by_name["叶宏达"][3]) == ["急", "空运"]
    assert by_name["客户乙"][4] == "" and by_name["客户丙"][1] == "2"
    assert by_name["客户丁"][5] == "单条.jsonl"
    man = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_json_to_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_json_csv(src, src / "out.csv"); assert False
    except ValueError:
        pass
