import csv, hashlib
from src.documents.creole_job import export_creole_csv

CREOLE = """= SecretTitleXYZ
== SecretHeadXYZ
=== SecretSubXYZ
SecretParaXYZ **SecretBoldXYZ** //SecretItalicXYZ// [[SecretLinkXYZ|SecretLabelXYZ]] {{SecretImageXYZ|SecretAltXYZ}}
* SecretItemXYZ
** second
# SecretNumXYZ
|SecretCellXYZ|SecretCell2XYZ|
{{{
SecretCodeXYZ
}}}
----
"""
PLAIN = "= OnlyHeadXYZ\n\nHello\n"

def test_creole_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.creole").write_text(CREOLE, encoding="utf-8")
    (src / "b.creole").write_text(PLAIN, encoding="utf-8")
    (src / "bad.creole").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "creole.csv"
    m = export_creole_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.creole"]["heading1_count"] == "1"
    assert rows["a.creole"]["heading2_count"] == "1"
    assert rows["a.creole"]["heading3plus_count"] == "1"
    assert rows["a.creole"]["bullet_count"] == "2"
    assert rows["a.creole"]["numbered_count"] == "1"
    assert rows["a.creole"]["table_row_count"] == "1"
    assert rows["a.creole"]["bold_count"] == "1"
    assert rows["a.creole"]["italic_count"] == "1"
    assert rows["a.creole"]["link_count"] == "1"
    assert rows["a.creole"]["image_count"] == "1"
    assert rows["a.creole"]["nowiki_count"] == "1"
    assert rows["a.creole"]["rule_count"] == "1"
    assert rows["b.creole"]["heading2_count"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretHeadXYZ", "SecretSubXYZ", "SecretParaXYZ",
              "SecretBoldXYZ", "SecretItalicXYZ", "SecretLinkXYZ", "SecretLabelXYZ",
              "SecretImageXYZ", "SecretAltXYZ", "SecretItemXYZ", "SecretNumXYZ",
              "SecretCellXYZ", "SecretCodeXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_creole_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_creole_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
