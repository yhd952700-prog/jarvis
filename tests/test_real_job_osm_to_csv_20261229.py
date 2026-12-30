import csv, hashlib
from src.documents.osm_job import export_osm_csv

def test_osm_csv_counts_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.osm").write_text(
        '<osm version="0.6" generator="SecretGenXYZ">'
        '<bounds minlat="1.111" minlon="2.222" maxlat="3.333" maxlon="4.444"/>'
        '<node id="1" lat="11.1111" lon="22.2222" user="SecretUserXYZ">'
        '<tag k="name" v="SecretPlaceXYZ"/></node>'
        '<node id="2" lat="33.3333" lon="44.4444"/>'
        '<way id="10" user="SecretUserXYZ"><nd ref="1"/><nd ref="2"/>'
        '<tag k="highway" v="SecretRoadXYZ"/></way>'
        '<relation id="20"><member type="way" ref="10" role="outer"/>'
        '<tag k="type" v="SecretRelXYZ"/></relation>'
        '</osm>',encoding="utf-8")
    (src/"bad.osm").write_text("<osm></osm>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"osm.csv"
    m=export_osm_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["node_count"]=="2"
    assert rows[0]["way_count"]=="1"
    assert rows[0]["relation_count"]=="1"
    assert rows[0]["tag_count"]=="3"
    assert rows[0]["has_bounds"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretGenXYZ","SecretUserXYZ","SecretPlaceXYZ","SecretRoadXYZ","SecretRelXYZ","11.1111","22.2222"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_osm_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_osm_csv(src,src/"o.csv"); assert False
    except ValueError: pass
