import csv, hashlib
from src.documents.mediawiki_job import export_mediawiki_csv

WIKI = """__TOC__
= SecretTitleXYZ =
== SecretHeadXYZ ==
=== SecretSubXYZ ===
SecretParaXYZ '''SecretBoldXYZ''' ''SecretItalicXYZ'' [[SecretLinkXYZ|SecretLabelXYZ]] [[File:SecretImageXYZ|SecretAltXYZ]] [https://secret.example.xyz SecretExtXYZ] {{SecretTemplateXYZ|SecretArgXYZ}} <ref>SecretRefXYZ</ref>
* SecretItemXYZ
** second
# SecretNumXYZ
{|
|SecretCellXYZ
|}
[[Category:SecretCatXYZ]]
----
"""
PLAIN = "== OnlyHeadXYZ ==\n\nHello\n"

def test_mediawiki_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.mediawiki").write_text(WIKI, encoding="utf-8")
    (src / "b.mediawiki").write_text(PLAIN, encoding="utf-8")
    (src / "bad.mediawiki").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "mediawiki.csv"
    m = export_mediawiki_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.mediawiki"]
    assert a["heading1_count"] == "1"
    assert a["heading2_count"] == "1"
    assert a["heading3plus_count"] == "1"
    assert a["bullet_count"] == "2"
    assert a["numbered_count"] == "1"
    assert a["table_count"] == "1"
    assert a["bold_count"] == "1"
    assert a["italic_count"] == "1"
    assert a["link_count"] == "1"
    assert a["file_count"] == "1"
    assert a["external_link_count"] == "1"
    assert a["template_count"] == "1"
    assert a["ref_count"] == "1"
    assert a["category_count"] == "1"
    assert a["rule_count"] == "1"
    assert a["has_toc"] == "True"
    assert rows["b.mediawiki"]["heading2_count"] == "1"
    assert rows["b.mediawiki"]["has_toc"] == "False"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretHeadXYZ", "SecretSubXYZ", "SecretParaXYZ",
              "SecretBoldXYZ", "SecretItalicXYZ", "SecretLinkXYZ", "SecretLabelXYZ",
              "SecretImageXYZ", "SecretAltXYZ", "SecretExtXYZ", "secret.example",
              "SecretTemplateXYZ", "SecretArgXYZ", "SecretRefXYZ", "SecretItemXYZ",
              "SecretNumXYZ", "SecretCellXYZ", "SecretCatXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_mediawiki_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_mediawiki_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
