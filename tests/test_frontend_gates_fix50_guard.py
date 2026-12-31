"""fix50: named file loaders round 8.

SwaggerUI/Scalar/RedocStandalone specs, OpenLayers bare
VectorSource/ImageStatic/KML/GPX/TopoJSON url, Phaser
load.audioSprite/obj/mtl/font/tilemapImpact/unityAtlas
and atlas/bitmapFont/aseprite second file, RES.getResByUrl,
Live2DModel.from/fromSync, mxUtils.load, shapefile
open/openDbf/openShp, parseGeoraster, DuckDB
registerFileURL second arg, zingchart dataurl, amCharts
dataSource.url assignment/config, csv fromFile, arquero
fromCSV/fromJSON, Tabulator setData file form, Perspective
table data form, Nostalgist core/rom, epub.js epub(),
inkjs Story/Compiler, DragonBones/Spine data, Leaflet
GeoJSON.AJAX/shapefile, bare fromUrl, DuckDB SQL
read_csv/read_parquet, Howl src array without new, and
generic .load/.open image/audio/model/font/data/game
suffixes all used to pass silently. WMS service endpoints,
XYZ tile templates, RES resource keys and generic .load
bare .json suffix stay unjudged (backend API
indistinguishable).
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_frontend_guardrails",
    ROOT / "scripts" / "check_frontend_guardrails.py")
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


def test_named_file_loaders_round8_are_collected():
    js = (
        "SwaggerUIBundle({url:'gone/openapi.json'});"
        "Scalar.createApiReference('#app',"
        "{spec:{url:'gone/scalar.json'}});"
        "RedocStandalone.init('gone/redoc.json');"
        "new VectorSource({url:'gone/data.geojson'});"
        "new ImageStatic({url:'gone/map.png'});"
        "new KML({url:'gone/data.kml'});"
        "this.load.audioSprite('k','gone/sprite.json',"
        "['gone/sprite.mp3']);"
        "this.load.obj('k','gone/model.obj');"
        "this.load.tilemapImpact('k','gone/map.json');"
        "this.load.atlas('k','gone/atlas.png',"
        "'gone/atlas.json');"
        "this.load.bitmapFont('k','gone/font.png',"
        "'gone/font.xml');"
        "RES.getResByUrl('gone/tex.png',cb);"
        "PIXI.live2d.Live2DModel.from('gone/model.model3.json');"
        "mxUtils.load('gone/diagram.xml');"
        "shapefile.open('gone/data.shp');"
        "parseGeoraster('gone/data.tif');"
        "db.registerFileURL('data.csv','gone/data.csv',1,true);"
        "zingchart.render({dataurl:'gone/chart.json'});"
        "chart.dataSource.url='gone/am.json';"
        "csv().fromFile('gone/data.csv');"
        "aq.fromCSV('gone/aq.csv');"
        "table.setData('gone/rows.json');"
        "perspective.table('gone/data.arrow');"
        "Nostalgist.nes('gone/game.nes');"
        "Nostalgist.launch({core:'fceumm',rom:'gone/rom.nes'});"
        "epub('gone/book.epub');"
        "new inkjs.Story('gone/story.json');"
        "factory.loadDragonBonesData('gone/dragon.json');"
        "new L.GeoJSON.AJAX('gone/leaf.geojson');"
        "L.shapefile('gone/shape.zip');"
        "fromUrl('gone/geo.tif');"
        "conn.query(\"SELECT * FROM read_csv('gone/sql.csv')\");"
        "Howl({src:['gone/a.mp3','gone/a.ogg']});"
        "sound.load('gone/b.mp3');"
        "viewer.load('gone/c.arrow');"
        "model.load('gone/d.vrm');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/openapi.json", "gone/scalar.json",
            "gone/redoc.json", "gone/data.geojson",
            "gone/map.png", "gone/data.kml",
            "gone/sprite.json", "gone/model.obj",
            "gone/map.json", "gone/atlas.png",
            "gone/atlas.json", "gone/font.png",
            "gone/font.xml", "gone/tex.png",
            "gone/model.model3.json", "gone/diagram.xml",
            "gone/data.shp", "gone/data.tif",
            "gone/data.csv", "gone/chart.json",
            "gone/am.json", "gone/aq.csv",
            "gone/rows.json", "gone/data.arrow",
            "gone/game.nes", "gone/rom.nes",
            "gone/book.epub", "gone/story.json",
            "gone/dragon.json", "gone/leaf.geojson",
            "gone/shape.zip", "gone/geo.tif",
            "gone/sql.csv", "gone/a.mp3", "gone/a.ogg",
            "gone/b.mp3", "gone/c.arrow", "gone/d.vrm"):
        assert expected in refs, expected
    # Service / template / key / bare-json forms stay unjudged.
    assert GUARD._js_literal_refs(
        "new TileWMS({url:'gone/wms'});") == []
    assert GUARD._js_literal_refs(
        "new XYZ({url:'gone/{z}/{x}/{y}.png'});") == []
    assert GUARD._js_literal_refs(
        "RES.getResAsync('tex_png',cb);") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []
    assert GUARD._js_literal_refs(
        "table.setData('route-name');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>SwaggerUIBundle({url:'gone/openapi.json'});"
        "this.load.atlas('k','gone/atlas.png',"
        "'gone/atlas.json');"
        "sound.load('gone/a.mp3');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/openapi.json", "gone/atlas.png",
                     "gone/atlas.json", "gone/a.mp3"):
        assert expected in joined, expected
