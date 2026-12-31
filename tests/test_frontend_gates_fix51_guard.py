"""fix51: named file loaders round 9.

Cocos loadRemote, Google Maps loadGeoJson and HERE geojson
Reader, ArcGIS GeoJSON/CSV/KML Layer url, Highcharts
csvURL, globe.gl bump/background texture calls and props,
Ace setModuleUrl second arg, PlayCanvas pc.Asset url and
loadFromUrlAndFilename, FullCalendar eventSources url,
jspreadsheet csv and Luckysheet loadUrl, PSPDFKit
document / Apryse initialDoc / ONLYOFFICE document url,
Redoc specUrl / rapi-doc loadSpec / Stoplight
apiDescriptionUrl prop form, Babylon GUI Image second arg,
Laya Scene.load, Vosk Model, Emscripten
FS_createPreloadedFile third arg, WebLLM model_lib,
RPG Maker loadDataFile second arg, CreateJS SpriteSheet
images array, Plyr source assignment, DragonBones
loadTextureAtlasData, Shiki loadTheme/loadLanguage file
form, MathJax loader config load array file form, DuckDB
ATTACH and Perspective worker().table all used to pass
silently. Service/name/directory/template forms
(FeatureLayer service endpoint, sprite base path, glyphs
template, theme/component names, csv text) stay unjudged.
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


def test_named_file_loaders_round9_are_collected():
    js = (
        "assetManager.loadRemote('gone/tex.png');"
        "map.data.loadGeoJson('gone/data.geojson');"
        "new H.map.geojson.Reader('gone/here.geojson');"
        "new GeoJSONLayer({url:'gone/arc.geojson'});"
        "new CSVLayer({url:'gone/arc.csv'});"
        "new KMLLayer({url:'gone/arc.kml'});"
        "Highcharts.chart('c',{data:{csvURL:'gone/hc.csv'}});"
        "globe.bumpImageUrl('gone/bump.png');"
        "globe.backgroundImageUrl('gone/bg.jpg');"
        "Globe()({bumpImageUrl:'gone/bump2.png'});"
        "ace.config.setModuleUrl('ace/mode/js',"
        "'gone/mode.js');"
        "new pc.Asset('tex','texture',{url:'gone/pc.png'});"
        "app.assets.loadFromUrlAndFilename('gone/model.glb',"
        "'model.glb','container');"
        "new FullCalendar.Calendar(el,{eventSources:"
        "[{url:'gone/events.json'}]});"
        "jspreadsheet(el,{worksheets:[{csv:'gone/sheet.csv'}]});"
        "luckysheet.create({loadUrl:'gone/lucky.json'});"
        "PSPDFKit.load({document:'gone/doc.pdf'});"
        "WebViewer({initialDoc:'gone/apryse.pdf'},el);"
        "new DocsAPI.DocEditor('e',{document:"
        "{url:'gone/office.docx'}});"
        "Redoc.init({specUrl:'gone/redoc.yaml'});"
        "rapiDoc.loadSpec('gone/rapi.yaml');"
        "new StoplightElements("
        "{apiDescriptionUrl:'gone/stoplight.yaml'});"
        "new BABYLON.GUI.Image('i','gone/ui.png');"
        "Laya.Scene.load('gone/scene.json');"
        "new Vosk.Model('gone/model.tar.gz');"
        "Module.FS_createPreloadedFile('/','model.bin',"
        "'gone/model.bin',true,false);"
        "CreateMLCEngine('m',{model_lib:'gone/model.wasm'});"
        "DataManager.loadDataFile('$dataActors',"
        "'gone/Actors.json');"
        "new createjs.SpriteSheet({images:['gone/sheet.png',"
        "'gone/sheet2.png'],frames:{}});"
        "player.source={type:'video',sources:"
        "[{src:'gone/v.mp4'}],poster:'gone/p.jpg'};"
        "factory.loadTextureAtlasData('gone/atlas.json',"
        "'gone/atlas.png');"
        "highlighter.loadTheme('gone/theme.json');"
        "highlighter.loadLanguage('gone/lang.json');"
        "MathJax={loader:{load:['gone/ext.js']}};"
        "conn.query(\"ATTACH 'gone/db.duckdb'\");"
        "perspective.worker().table('gone/data.arrow');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/tex.png", "gone/data.geojson",
            "gone/here.geojson", "gone/arc.geojson",
            "gone/arc.csv", "gone/arc.kml", "gone/hc.csv",
            "gone/bump.png", "gone/bg.jpg", "gone/bump2.png",
            "gone/mode.js", "gone/pc.png", "gone/model.glb",
            "gone/events.json", "gone/sheet.csv",
            "gone/lucky.json", "gone/doc.pdf",
            "gone/apryse.pdf", "gone/office.docx",
            "gone/redoc.yaml", "gone/rapi.yaml",
            "gone/stoplight.yaml", "gone/ui.png",
            "gone/scene.json", "gone/model.tar.gz",
            "gone/model.bin", "gone/model.wasm",
            "gone/Actors.json", "gone/sheet.png",
            "gone/sheet2.png", "gone/v.mp4", "gone/p.jpg",
            "gone/atlas.json", "gone/atlas.png",
            "gone/theme.json", "gone/lang.json",
            "gone/ext.js", "gone/db.duckdb",
            "gone/data.arrow"):
        assert expected in refs, expected
    # Service / name / directory / template forms stay
    # unjudged.
    assert GUARD._js_literal_refs(
        "new FeatureLayer({url:'gone/service/0'});") == []
    assert GUARD._js_literal_refs(
        "map.setSprite('gone/sprite');") == ["gone/sprite"]
    assert GUARD._js_literal_refs(
        "map.setGlyphs('gone/{fontstack}/{range}.pbf');") == []
    assert GUARD._js_literal_refs(
        "assetManager.loadRemote('hero');") == []
    assert GUARD._js_literal_refs(
        "highlighter.loadTheme('github-dark');") == []
    assert GUARD._js_literal_refs(
        "MathJax={loader:{load:['input/tex']}};") == []
    assert GUARD._js_literal_refs(
        "Highcharts.chart('c',{data:{csv:'a,b\\n1,2'}});") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>assetManager.loadRemote('gone/tex.png');"
        "new GeoJSONLayer({url:'gone/arc.geojson'});"
        "ace.config.setModuleUrl('ace/mode/js',"
        "'gone/mode.js');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/tex.png", "gone/arc.geojson",
                     "gone/mode.js"):
        assert expected in joined, expected
