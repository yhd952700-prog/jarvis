import csv, hashlib
from src.documents.bib_job import export_bib_csv

BIB = """% SecretCommentXYZ @article{fake,
@article{SecretKeyXYZ,
  author = {SecretAuthorXYZ},
  title = {SecretTitleXYZ},
  doi = {10.1234/SecretDoiXYZ},
  url = {https://example.invalid/SecretUrlXYZ},
}
@book{otherkey,
  title = "Another Secret",
}
@inproceedings{third,
  booktitle = {SecretVenueXYZ},
}
@string{pub = {SecretPubXYZ}}
"""
PLAIN = """@misc{plainkey, title = {Plain}}
"""

def test_bib_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.bib").write_text(BIB, encoding="utf-8")
    (src / "b.bib").write_text(PLAIN, encoding="utf-8")
    (src / "bad.bib").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "bib.csv"
    m = export_bib_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.bib"]["entry_count"] == "3"
    assert rows["a.bib"]["article_count"] == "1"
    assert rows["a.bib"]["book_count"] == "1"
    assert rows["a.bib"]["inproceedings_count"] == "1"
    assert rows["a.bib"]["has_doi"] == "true"
    assert rows["a.bib"]["has_url"] == "true"
    assert rows["b.bib"]["entry_count"] == "1"
    assert rows["b.bib"]["has_doi"] == "false"
    assert rows["b.bib"]["has_url"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretCommentXYZ", "SecretKeyXYZ", "SecretAuthorXYZ",
              "SecretTitleXYZ", "SecretDoiXYZ", "SecretUrlXYZ",
              "SecretVenueXYZ", "SecretPubXYZ", "Another Secret"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_bib_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_bib_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
