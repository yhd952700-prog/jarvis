import csv, hashlib
from src.documents.kml_job import export_kml_csv

def test_kml_csv_counts_no_name_or_coord_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.kml").write_text(
        '<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
        '<Folder><name>SECRET folder</name>'
        '<Placemark><name>SECRET place</name><description>SECRET desc</description>'
        '<Point><coordinates>1.5,2.5,0</coordinates></Point></Placemark>'
        '<Placemark><LineString><coordinates>1,2 3,4 5,6</coordinates></LineString></Placemark>'
        '</Folder></Document></kml>',encoding="utf-8")
    (src/"bad.kml").write_text("<kml><Document/></kml>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"kml.csv"
    m=export_kml_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["placemark_count"]=="2" and rows[0]["coordinate_count"]=="4"
    assert rows[0]["folder_count"]=="1" and rows[0]["has_document"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob and "1.5,2.5" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_kml_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_kml_csv(src,src/"o.csv"); assert False
    except ValueError: pass
