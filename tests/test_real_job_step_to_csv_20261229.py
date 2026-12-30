import csv, hashlib
from src.documents.step_job import export_step_csv

STEP = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('SecretDescXYZ'),'2;1');
FILE_NAME('SecretNameXYZ','2026-12-29T00:00:00',('SecretAuthorXYZ'),(''),'','','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=CARTESIAN_POINT('SecretPointXYZ',(1.111,2.222,3.333));
#2=CARTESIAN_POINT('',(4.444,5.555,6.666));
#3=DIRECTION('',(0.0,0.0,1.0));
#4=ADVANCED_FACE('SecretFaceXYZ',(),#5,.T.);
#5=PLANE('',#6);
#6=AXIS2_PLACEMENT_3D('',#1,#3,#7);
#7=DIRECTION('',(1.0,0.0,0.0));
ENDSEC;
END-ISO-10303-21;
"""

def test_step_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.step").write_text(STEP, encoding="utf-8")
    (src / "b.stp").write_text(STEP, encoding="utf-8")
    (src / "bad.step").write_text("not step\n", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "step.csv"
    m = export_step_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.step"]["entity_count"] == "7"
    assert rows["a.step"]["type_count"] == "5"
    assert rows["a.step"]["cartesian_point_count"] == "2"
    assert rows["a.step"]["advanced_face_count"] == "1"
    assert rows["a.step"]["has_data"] == "true"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretDescXYZ", "SecretNameXYZ", "SecretAuthorXYZ",
              "SecretPointXYZ", "SecretFaceXYZ", "1.111", "4.444"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_step_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_step_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
