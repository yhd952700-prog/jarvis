"""fix61: named file loaders round 19.

HeadJS head.load multi-arg (only first was collected),
Leaflet L.Icon constructor iconUrl/shadowUrl (L.icon was
checked), TinyMCE theme_url and external_plugins values,
CKEditor plugins.addExternal second arg, deck.gl layer
config deck. prefix form and iconMapping/image/mesh/
texture/elevationData/scenegraph/fontAtlas keys,
Highcharts chart backgroundImage and mapData, ECharts
backgroundColor image object, FullCalendar
addEventSource, CreateJS Bitmap/SpriteSheet without new,
DPlayer/Artplayer/Aliplayer without new config forms and
Peaks constructor mediaUrl all used to pass silently.
Name-only forms, tile templates, directory forms
(imagePath/skin_url/decoder) and fetch relative targets
stay unjudged.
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


def test_named_file_loaders_round19_are_collected():
    js = (
        "head.load('gone/a.js','gone/b.js','gone/c.js');"
        "new L.Icon({iconUrl:'gone/icon.png',"
        "shadowUrl:'gone/shadow.png',"
        "iconRetinaUrl:'gone/icon2x.png'});"
        "tinymce.init({theme_url:'gone/theme.js',"
        "external_plugins:{myplugin:'gone/plugin.js'}});"
        "CKEDITOR.plugins.addExternal('myplugin',"
        "'gone/plugin2.js');"
        "new deck.IconLayer({iconAtlas:'gone/atlas.png',"
        "iconMapping:'gone/mapping.json'});"
        "new deck.BitmapLayer({image:'gone/img.png'});"
        "new deck.SimpleMeshLayer({mesh:'gone/mesh.obj',"
        "texture:'gone/tex.png'});"
        "new deck.TerrainLayer({"
        "elevationData:'gone/dem.png',"
        "texture:'gone/tex.jpg'});"
        "new deck.Tile3DLayer({data:'gone/tileset.json'});"
        "new deck.PointCloudLayer({data:'gone/points.las'});"
        "new deck.TextLayer({fontAtlas:'gone/font.png'});"
        "new deck.ScenegraphLayer({"
        "scenegraph:'gone/model.glb'});"
        "Highcharts.chart('c',{chart:{"
        "backgroundImage:'gone/bg.png'}});"
        "Highcharts.mapChart('c',{series:[{"
        "mapData:'gone/map.geojson'}]});"
        "chart.setOption({backgroundColor:{"
        "image:'gone/bg2.png'}});"
        "calendar.addEventSource('gone/events.json');"
        "createjs.Bitmap('gone/img2.png');"
        "createjs.SpriteSheet({images:['gone/sheet.png',"
        "'gone/sheet2.png'],frames:{}});"
        "DPlayer({video:{url:'gone/v.mp4',"
        "pic:'gone/poster.jpg'}});"
        "Artplayer({url:'gone/v2.mp4',"
        "poster:'gone/poster2.jpg'});"
        "Aliplayer({source:'gone/v3.mp4',"
        "cover:'gone/poster3.jpg'});"
        "new Peaks({mediaUrl:'gone/a.mp3'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.js", "gone/b.js", "gone/c.js",
            "gone/icon.png", "gone/shadow.png",
            "gone/icon2x.png", "gone/theme.js",
            "gone/plugin.js", "gone/plugin2.js",
            "gone/atlas.png", "gone/mapping.json",
            "gone/img.png", "gone/mesh.obj",
            "gone/tex.png", "gone/dem.png",
            "gone/tex.jpg", "gone/tileset.json",
            "gone/points.las", "gone/font.png",
            "gone/model.glb", "gone/bg.png",
            "gone/map.geojson", "gone/bg2.png",
            "gone/events.json", "gone/img2.png",
            "gone/sheet.png", "gone/sheet2.png",
            "gone/v.mp4", "gone/poster.jpg",
            "gone/v2.mp4", "gone/poster2.jpg",
            "gone/v3.mp4", "gone/poster3.jpg",
            "gone/a.mp3"):
        assert expected in refs, expected


def test_round19_exclusions_stay_unjudged():
    js = (
        "new L.Icon.Default({imagePath:'gone/images/'});"
        "tinymce.init({skin_url:'gone/skin/'});"
        "new deck.TileLayer({"
        "data:'gone/tiles/{z}/{x}/{y}.png'});"
        "fetch('gone/api/data');"
        "new THREE.DRACOLoader().setDecoderPath("
        "'gone/draco/');"
    )
    refs = GUARD._js_literal_refs(js)
    # fix66: decoder directory collected; rest unjudged.
    assert refs == ["gone/draco/"], refs
