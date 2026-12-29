import hashlib, json
from src.documents.xml_job import convert_xml_folder

def test_xml_to_json_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "配置2026.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<配置 版本="2"><名称>贾维斯</名称>'
        '<项 编号="1">甲</项><项 编号="2">乙 &amp; 丙</项>'
        '<空/></配置>', encoding="utf-8")
    (src / "坏.xml").write_text("<配置><未闭合>", encoding="utf-8")
    (src / "实体.xml").write_text(
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "boom">]>'
        '<x>&e;</x>', encoding="utf-8")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_xml_folder(src, out)
    assert m["converted"] == 1 and m["failed"] == 2 and m["skipped"] == 1
    data = json.loads((out / "配置2026.json").read_text(encoding="utf-8"))
    assert data == {
        "tag": "配置", "attributes": {"版本": "2"}, "text": None,
        "children": [
            {"tag": "名称", "attributes": {}, "text": "贾维斯", "children": []},
            {"tag": "项", "attributes": {"编号": "1"}, "text": "甲", "children": []},
            {"tag": "项", "attributes": {"编号": "2"}, "text": "乙 & 丙", "children": []},
            {"tag": "空", "attributes": {}, "text": None, "children": []},
        ],
    }
    assert not (out / "坏.json").exists()
    assert not (out / "实体.json").exists()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["files"] if e["source"] == "配置2026.xml"][0]
    assert entry["output_sha256"] == hashlib.sha256(
        (out / "配置2026.json").read_bytes()).hexdigest()

def test_xml_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_xml_folder(src, src / "out"); assert False
    except ValueError:
        pass
