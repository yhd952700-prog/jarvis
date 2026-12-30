import csv, hashlib
from src.documents.enw_job import export_enw_csv

ENW = """%0 Journal Article
%A SecretAuthorXYZ
%T SecretTitleXYZ
%R 10.1234/SecretDoiXYZ
%U https://example.invalid/SecretUrlXYZ

%0 Book
%T Another Secret

%0 Conference Proceedings
%B SecretVenueXYZ
"""
PLAIN = """%0 Generic
%T Plain
"""

def test_enw_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.enw").write_text(ENW, encoding="utf-8")
    (src / "b.enw").write_text(PLAIN, encoding="utf-8")
    (src / "bad.enw").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "enw.csv"
    m = export_enw_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.enw"]["entry_count"] == "3"
    assert rows["a.enw"]["journal_count"] == "1"
    assert rows["a.enw"]["book_count"] == "1"
    assert rows["a.enw"]["conference_count"] == "1"
    assert rows["a.enw"]["has_doi"] == "true"
    assert rows["a.enw"]["has_url"] == "true"
    assert rows["b.enw"]["entry_count"] == "1"
    assert rows["b.enw"]["has_doi"] == "false"
    assert rows["b.enw"]["has_url"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretAuthorXYZ", "SecretTitleXYZ", "SecretDoiXYZ",
              "SecretUrlXYZ", "SecretVenueXYZ", "Another Secret"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_enw_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_enw_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
