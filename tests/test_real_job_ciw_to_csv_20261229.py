import csv, hashlib
from src.documents.ciw_job import export_ciw_csv

CIW = """%0 Journal Article
%T SecretTitleXYZ
%A SecretAuthorXYZ
%J SecretJournalXYZ
%R 10.1234/SecretDoiXYZ
%U https://example.invalid/SecretUrlXYZ

%0 Book
%T Another Secret

%0 Conference Paper
%T Third Secret
"""
PLAIN = """%0 Journal Article
%T Plain
"""

def test_ciw_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.ciw").write_text(CIW, encoding="utf-8")
    (src / "b.ciw").write_text(PLAIN, encoding="utf-8")
    (src / "bad.ciw").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "ciw.csv"
    m = export_ciw_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.ciw"]["entry_count"] == "3"
    assert rows["a.ciw"]["journal_count"] == "1"
    assert rows["a.ciw"]["book_count"] == "1"
    assert rows["a.ciw"]["conference_count"] == "1"
    assert rows["a.ciw"]["has_doi"] == "true"
    assert rows["a.ciw"]["has_url"] == "true"
    assert rows["b.ciw"]["entry_count"] == "1"
    assert rows["b.ciw"]["has_doi"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretAuthorXYZ", "SecretTitleXYZ", "SecretDoiXYZ",
              "SecretJournalXYZ", "SecretUrlXYZ", "Another Secret"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_ciw_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_ciw_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
