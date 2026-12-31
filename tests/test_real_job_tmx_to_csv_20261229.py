import csv, hashlib
from src.documents.tmx_job import export_tmx_csv

def test_tmx_csv_counts_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.tmx").write_text(
        '<map version="1.10" orientation="orthogonal" width="4" height="3">'
        '<tileset firstgid="1" name="SecretTilesetXYZ" tilewidth="32" tileheight="32"/>'
        '<layer id="1" name="SecretLayerXYZ" width="4" height="3">'
        '<data encoding="csv">1,2,3,4</data></layer>'
        '<layer id="2" name="SecretLayer2XYZ" width="4" height="3">'
        '<data encoding="csv">5,6,7,8</data></layer>'
        '<objectgroup id="3" name="SecretGroupXYZ">'
        '<object id="1" name="SecretObjectXYZ" x="10" y="20"/>'
        '<object id="2" name="SecretObject2XYZ" x="30" y="40"/>'
        '</objectgroup>'
        '<imagelayer id="4" name="SecretImageXYZ"/>'
        '<properties><property name="author" value="SecretAuthorXYZ"/></properties>'
        '</map>',encoding="utf-8")
    (src/"bad.tmx").write_text("<map></map>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"tmx.csv"
    m=export_tmx_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["tileset_count"]=="1"
    assert rows[0]["layer_count"]=="2"
    assert rows[0]["object_count"]=="2"
    assert rows[0]["has_objectgroup"]=="true"
    assert rows[0]["has_imagelayer"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTilesetXYZ","SecretLayerXYZ","SecretGroupXYZ","SecretObjectXYZ","SecretAuthorXYZ","SecretImageXYZ"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_tmx_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_tmx_csv(src,src/"o.csv"); assert False
    except ValueError: pass
