import csv, hashlib
from src.documents.nbib_job import export_nbib_csv

NBIB = """PMID- 12345678
TI  - SecretTitleXYZ
AU  - SecretAuthorXYZ
JT  - SecretJournalXYZ
PT  - Journal Article
PT  - Review
AID - 10.1234/SecretDoiXYZ [doi]

PMID- 87654321
TI  - Another Secret
PT  - Journal Article
"""
PLAIN = """PMID- 11111111
TI  - Plain
"""

def test_nbib_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.nbib").write_text(NBIB, encoding="utf-8")
    (src / "b.nbib").write_text(PLAIN, encoding="utf-8")
    (src / "bad.nbib").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "nbib.csv"
    m = export_nbib_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.nbib"]["entry_count"] == "2"
    assert rows["a.nbib"]["journal_count"] == "2"
    assert rows["a.nbib"]["review_count"] == "1"
    assert rows["a.nbib"]["has_doi"] == "true"
    assert rows["b.nbib"]["entry_count"] == "1"
    assert rows["b.nbib"]["has_doi"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretAuthorXYZ", "SecretTitleXYZ", "SecretDoiXYZ",
              "SecretJournalXYZ", "Another Secret", "12345678"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_nbib_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_nbib_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
