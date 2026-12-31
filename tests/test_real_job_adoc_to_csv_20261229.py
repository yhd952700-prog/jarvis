import csv, hashlib
from src.documents.adoc_job import export_adoc_csv

ADOC = """= SecretTitleXYZ
:toc:
== SecretSectionXYZ
Body link:https://secret.example/x[SecretLinkXYZ] and image::secret.png[SecretAltXYZ]
// == CommentedOutXYZ
=== SecretSubXYZ
* item one
* item two
|===
|a |b
|===
[source,python]
----
print("SecretCodeXYZ")
----
"""
PLAIN = "= OnlyTitleXYZ\n\nHello\n"

def test_adoc_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.adoc").write_text(ADOC, encoding="utf-8")
    (src / "b.adoc").write_text(PLAIN, encoding="utf-8")
    (src / "bad.adoc").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "adoc.csv"
    m = export_adoc_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.adoc"]["title_count"] == "1"
    assert rows["a.adoc"]["section_count"] == "1"
    assert rows["a.adoc"]["subsection_count"] == "1"
    assert rows["a.adoc"]["list_item_count"] == "2"
    assert rows["a.adoc"]["table_count"] == "1"
    assert rows["a.adoc"]["code_block_count"] == "1"
    assert rows["a.adoc"]["link_count"] == "1"
    assert rows["a.adoc"]["image_count"] == "1"
    assert rows["a.adoc"]["has_toc"] == "true"
    assert rows["b.adoc"]["section_count"] == "0"
    assert rows["b.adoc"]["has_toc"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretSectionXYZ", "SecretLinkXYZ",
              "secret.example", "secret.png", "CommentedOutXYZ", "SecretCodeXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_adoc_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_adoc_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
