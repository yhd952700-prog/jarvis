import csv, hashlib
from src.documents.dae_job import export_dae_csv

def test_dae_csv_counts_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.dae").write_text(
        '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">'
        '<asset><contributor><author>SecretAuthorXYZ</author></contributor></asset>'
        '<library_geometries>'
        '<geometry id="g1" name="SecretGeomXYZ"><mesh><source id="s1"><float_array id="f1" count="3">1 2 3</float_array></source></mesh></geometry>'
        '<geometry id="g2" name="SecretGeom2XYZ"><mesh/></geometry>'
        '</library_geometries>'
        '<library_materials><material id="m1" name="SecretMatXYZ"/></library_materials>'
        '<library_animations><animation id="a1" name="SecretAnimXYZ"/></library_animations>'
        '<library_visual_scenes><visual_scene id="v1" name="SecretSceneXYZ">'
        '<node id="n1" name="SecretNodeXYZ"><instance_geometry url="#g1"/></node>'
        '<node id="n2" name="SecretNode2XYZ"/>'
        '</visual_scene></library_visual_scenes>'
        '</COLLADA>',encoding="utf-8")
    (src/"bad.dae").write_text("<COLLADA></COLLADA>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"dae.csv"
    m=export_dae_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["geometry_count"]=="2"
    assert rows[0]["material_count"]=="1"
    assert rows[0]["animation_count"]=="1"
    assert rows[0]["node_count"]=="2"
    assert rows[0]["has_visual_scene"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretAuthorXYZ","SecretGeomXYZ","SecretMatXYZ","SecretAnimXYZ","SecretSceneXYZ","SecretNodeXYZ"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_dae_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_dae_csv(src,src/"o.csv"); assert False
    except ValueError: pass
