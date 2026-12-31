import csv, hashlib
from src.documents.iges_job import export_iges_csv

def _line(content, section, seq):
    return content.ljust(72)[:72] + section + str(seq).rjust(7)

IGES = "\n".join([
    _line("SecretStartXYZ", "S", 1),
    _line("1H,,1H;,13HSecretNameXYZ,13HSecretAuthXYZ,", "G", 1),
    _line("     110       1       0       0       0       0       0       0", "D", 1),
    _line("     110       0       0       1       0       0       0       0", "D", 2),
    _line("     126       2       0       0       0       0       0       0", "D", 3),
    _line("     126       0       0       1       0       0       0       0", "D", 4),
    _line("110,1.111,2.222,3.333,4.444,5.555,6.666;               1", "P", 1),
    _line("126,3,3,1,0,0,1;                                       3", "P", 2),
    _line("S      1G      1D      4P      2", "T", 1),
]) + "\n"

def test_iges_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.iges").write_text(IGES, encoding="utf-8")
    (src / "b.igs").write_text(IGES, encoding="utf-8")
    (src / "bad.iges").write_text("not iges\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "iges.csv"
    m = export_iges_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.iges"]["entity_count"] == "2"
    assert rows["a.iges"]["type_count"] == "2"
    assert rows["a.iges"]["line_entity_count"] == "1"
    assert rows["a.iges"]["spline_entity_count"] == "1"
    assert rows["a.iges"]["has_terminate"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretStartXYZ", "SecretNameXYZ", "SecretAuthXYZ", "1.111", "4.444"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_iges_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_iges_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
