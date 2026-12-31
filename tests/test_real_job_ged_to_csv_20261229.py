import csv, hashlib
from src.documents.ged_job import export_ged_csv

GED = """0 HEAD
1 SOUR SecretSourceXYZ
1 GEDC
2 VERS 5.5.1
0 @I1@ INDI
1 NAME SecretNameXYZ /SecretSurnameXYZ/
1 BIRT
2 DATE 1 JAN 1900
2 PLAC SecretPlaceXYZ
0 @I2@ INDI
1 NAME Another Secret
0 @F1@ FAM
1 HUSB @I1@
1 WIFE @I2@
1 MARR
2 DATE 1 JAN 1925
0 @S1@ SOUR
1 TITL SecretTitleXYZ
0 TRLR
"""
PLAIN = """0 HEAD
0 @I1@ INDI
1 NAME Plain
0 TRLR
"""

def test_ged_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.ged").write_text(GED, encoding="utf-8")
    (src / "b.ged").write_text(PLAIN, encoding="utf-8")
    (src / "bad.ged").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "ged.csv"
    m = export_ged_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.ged"]["individual_count"] == "2"
    assert rows["a.ged"]["family_count"] == "1"
    assert rows["a.ged"]["source_count"] == "1"
    assert rows["a.ged"]["has_birth"] == "true"
    assert rows["a.ged"]["has_marriage"] == "true"
    assert rows["b.ged"]["individual_count"] == "1"
    assert rows["b.ged"]["has_birth"] == "false"
    assert rows["b.ged"]["has_marriage"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretNameXYZ", "SecretSurnameXYZ", "SecretPlaceXYZ",
              "SecretTitleXYZ", "SecretSourceXYZ", "Another Secret", "1900"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_ged_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_ged_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
