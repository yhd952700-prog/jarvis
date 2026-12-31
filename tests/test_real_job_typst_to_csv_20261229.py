import csv, hashlib
from src.documents.typst_job import export_typst_csv

TYP = """= SecretTitleXYZ
== SecretHeadXYZ
=== SecretSubXYZ
SecretParaXYZ with #strong[SecretBoldXYZ] and #link("https://secret.example.xyz/SecretPathXYZ")[SecretLinkXYZ]
- SecretItemXYZ
- second
+ SecretEnumXYZ
#table(columns: 2)[SecretCellXYZ]
$ SecretMathXYZ $
#figure(image("SecretImgXYZ.png"))
// SecretCommentXYZ
"""
PLAIN = "== OnlyHeadXYZ\n\nHello\n"

def test_typst_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.typ").write_text(TYP, encoding="utf-8")
    (src / "b.typ").write_text(PLAIN, encoding="utf-8")
    (src / "bad.typ").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "typst.csv"
    m = export_typst_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.typ"]
    assert a["heading1_count"] == "1"
    assert a["heading2_count"] == "1"
    assert a["heading3_count"] == "1"
    assert a["list_count"] == "2"
    assert a["enum_count"] == "1"
    assert a["table_count"] == "1"
    assert a["figure_count"] == "1"
    assert a["link_count"] == "1"
    assert a["math_count"] == "1"
    assert a["comment_count"] == "1"
    assert rows["b.typ"]["heading2_count"] == "1"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretHeadXYZ", "SecretSubXYZ", "SecretParaXYZ",
              "SecretBoldXYZ", "secret.example", "SecretPathXYZ", "SecretLinkXYZ",
              "SecretItemXYZ", "SecretEnumXYZ", "SecretCellXYZ", "SecretMathXYZ",
              "SecretImgXYZ", "SecretCommentXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_typst_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_typst_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
