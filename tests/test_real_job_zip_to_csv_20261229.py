import csv, hashlib, json, zipfile
from src.documents.zip_job import export_zip_csv

def make_zip(path, members):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members:
            info = zipfile.ZipInfo(name, date_time=(2023, 11, 14, 22, 13, 20))
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)

def test_zip_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    make_zip(src / "a.zip", [("docs/说明.txt", "你好".encode()), ("b.bin", b"12345")])
    make_zip(src / "c.zip", [("x.csv", b"a,b\n1,2\n")])
    (src / "bad.zip").write_bytes(b"not a zip")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "压缩清单.csv"
    m = export_zip_csv(src, out)
    assert m["converted"] == 2 and m["members"] == 3
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["archive"] == "a.zip" and rows[0]["member"] == "docs/说明.txt"
    assert rows[0]["type"] == "file" and rows[0]["size"] == "6"
    assert rows[0]["modified"] == "2023-11-14T22:13:20"
    assert int(rows[0]["compressed_size"]) > 0
    assert rows[2]["archive"] == "c.zip" and rows[2]["member"] == "x.csv"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["members"] == 3

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_zip_csv(src, out); assert False
        except ValueError:
            pass
