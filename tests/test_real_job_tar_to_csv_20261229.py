import csv, hashlib, io, json, tarfile
from src.documents.tar_job import export_tar_csv

def make_tar(path, members, mode="w"):
    with tarfile.open(path, mode) as tf:
        for name, data in members:
            info = tarfile.TarInfo(name)
            info.size = len(data); info.mtime = 1700000000; info.mode = 0o644
            tf.addfile(info, io.BytesIO(data))

def test_tar_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    make_tar(src / "a.tar", [("docs/说明.txt", "你好".encode()), ("b.bin", b"12345")])
    make_tar(src / "c.tar.gz", [("x.csv", b"a,b\n1,2\n")], mode="w:gz")
    (src / "bad.tar").write_bytes(b"not a tar")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "归档清单.csv"
    m = export_tar_csv(src, out)
    assert m["converted"] == 2 and m["members"] == 3
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["archive"] == "a.tar" and rows[0]["member"] == "docs/说明.txt"
    assert rows[0]["type"] == "file" and rows[0]["size"] == "6"
    assert rows[0]["mtime"] == "2023-11-14T22:13:20+00:00"
    assert rows[2]["archive"] == "c.tar.gz" and rows[2]["member"] == "x.csv"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["members"] == 3

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_tar_csv(src, out); assert False
        except ValueError:
            pass
