import csv, hashlib
from src.documents.ris_job import export_ris_csv

RIS = """TY  - JOUR
AU  - SecretAuthorXYZ
TI  - SecretTitleXYZ
DO  - 10.1234/SecretDoiXYZ
UR  - https://example.invalid/SecretUrlXYZ
ER  -
TY  - BOOK
TI  - Another Secret
ER  -
TY  - CONF
T2  - SecretVenueXYZ
ER  -
"""
PLAIN = """TY  - GEN
TI  - Plain
ER  -
"""

def test_ris_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.ris").write_text(RIS, encoding="utf-8")
    (src / "b.ris").write_text(PLAIN, encoding="utf-8")
    (src / "bad.ris").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "ris.csv"
    m = export_ris_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.ris"]["entry_count"] == "3"
    assert rows["a.ris"]["journal_count"] == "1"
    assert rows["a.ris"]["book_count"] == "1"
    assert rows["a.ris"]["conference_count"] == "1"
    assert rows["a.ris"]["has_doi"] == "true"
    assert rows["a.ris"]["has_url"] == "true"
    assert rows["b.ris"]["entry_count"] == "1"
    assert rows["b.ris"]["has_doi"] == "false"
    assert rows["b.ris"]["has_url"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretAuthorXYZ", "SecretTitleXYZ", "SecretDoiXYZ",
              "SecretUrlXYZ", "SecretVenueXYZ", "Another Secret"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_ris_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_ris_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
