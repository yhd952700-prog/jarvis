import csv, hashlib
from src.documents.tcx_job import export_tcx_csv

def test_tcx_csv_counts_no_hr_coord_time_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.tcx").write_text(
        '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2">'
        '<Activities><Activity Sport="Running"><Id>2026-01-01T00:00:00Z</Id>'
        '<Lap><Track>'
        '<Trackpoint><Time>2026-01-01T00:00:01Z</Time><Position><LatitudeDegrees>22.123456</LatitudeDegrees><LongitudeDegrees>114.654321</LongitudeDegrees></Position><HeartRateBpm><Value>187</Value></HeartRateBpm></Trackpoint>'
        '<Trackpoint><Time>2026-01-01T00:00:02Z</Time><HeartRateBpm><Value>188</Value></HeartRateBpm></Trackpoint>'
        '</Track></Lap><Lap><Track><Trackpoint/></Track></Lap>'
        '</Activity></Activities></TrainingCenterDatabase>',encoding="utf-8")
    (src/"bad.tcx").write_text("<TrainingCenterDatabase></TrainingCenterDatabase>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"tcx.csv"
    m=export_tcx_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["activity_count"]=="1" and rows[0]["lap_count"]=="2"
    assert rows[0]["trackpoint_count"]=="3" and rows[0]["has_heart_rate"]=="true"
    assert rows[0]["has_position"]=="true" and rows[0]["sport"]=="Running"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "187" not in blob and "22.123456" not in blob and "2026-01-01" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_tcx_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_tcx_csv(src,src/"o.csv"); assert False
    except ValueError: pass
