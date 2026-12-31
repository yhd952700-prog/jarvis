import csv, hashlib, json
from src.documents.tsv_job import export_tsv_csv


def test_tsv_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.tsv").write_text(
        "name\tcity\tnote\n张三\t上海\t\"含\t制表,逗号\"\n李四\t北京\t普通\n",
        encoding="utf-8")
    (src / "b.tsv").write_text(
        "name\tscore\n王五\t90\n", encoding="utf-8")
    (src / "bad.tsv").write_bytes(b"\xff\xfe\x00bad")
    (src / "empty.tsv").write_text("", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "表格.csv"
    m = export_tsv_csv(src, out)
    assert m["converted"] == 2 and m["rows"] == 3
    assert m["failed"] == 2 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["name"] == "张三" and rows[0]["city"] == "上海"
    assert rows[0]["note"] == "含\t制表,逗号"
    assert rows[0]["score"] == "" and rows[0]["source"] == "a.tsv"
    assert rows[2]["name"] == "王五" and rows[2]["score"] == "90"
    assert rows[2]["city"] == "" and rows[2]["source"] == "b.tsv"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["rows"] == 3


def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_tsv_csv(src, out); assert False
        except ValueError:
            pass
