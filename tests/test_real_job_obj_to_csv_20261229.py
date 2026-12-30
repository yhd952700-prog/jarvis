import csv, hashlib
from src.documents.obj_job import export_obj_csv

def test_obj_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.obj").write_text(
        "# SecretCommentXYZ\n"
        "mtllib SecretLibXYZ.mtl\n"
        "o SecretObjectXYZ\n"
        "v 1.111 2.222 3.333\n"
        "v 4.444 5.555 6.666\n"
        "v 7.777 8.888 9.999\n"
        "vt 0.111 0.222\n"
        "vn 0.000 1.000 0.000\n"
        "g SecretGroupXYZ\n"
        "usemtl SecretMatXYZ\n"
        "f 1/1/1 2/1/1 3/1/1\n"
        "f 1 2 3\n",
        encoding="utf-8")
    (src / "bad.obj").write_text("# only a comment\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "obj.csv"
    m = export_obj_csv(src, out)
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 1
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["vertex_count"] == "3"
    assert rows[0]["texcoord_count"] == "1"
    assert rows[0]["normal_count"] == "1"
    assert rows[0]["face_count"] == "2"
    assert rows[0]["has_material"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretCommentXYZ", "SecretLibXYZ", "SecretObjectXYZ",
              "SecretGroupXYZ", "SecretMatXYZ", "1.111", "7.777"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_obj_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_obj_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
