"""fix47: named file loaders round 5 + precache strings.

Streaming manifest suffixes (.m3u8/.mpd/.kml/.gpx/.geojson/
.topojson via generic .load/.open), Leaflet omnivore and
KML/GPX data, player switchUrl/switchVideo, Phaser
load.html/css/animation/sceneFile/scenePlugin, map
loadStyle/setStyle JSON form, globe.gl texture, Cesium
model uri suffix form, Rive src, Laya loader.create,
Cocos loadAny file form, and workbox precache string
entries / addToCacheList all used to pass silently.
Service/directory/name forms (esri featureLayer endpoint,
setStyle style name, decoder directories, RES keys,
precache revision values) stay unjudged.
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


def test_named_file_loaders_round5_are_collected():
    js = (
        "player.load('gone/live.m3u8');"
        "player.load('gone/live.mpd');"
        "viewer.open('gone/track.gpx');"
        "layer.load('gone/area.geojson');"
        "omnivore.csv('gone/omni.csv');"
        "omnivore.kml('gone/omni.kml');"
        "omnivore.gpx('gone/omni.gpx');"
        "omnivore.topojson('gone/omni.topojson');"
        "omnivore.wkt('gone/omni.wkt');"
        "omnivore.geojson('gone/omni.geojson');"
        "new L.KML('gone/leaf.kml');"
        "new L.GPX('gone/leaf.gpx');"
        "art.switchUrl('gone/art.mp4');"
        "dp.switchVideo({url:'gone/dp.mp4'});"
        "this.load.html('page','gone/page.html');"
        "this.load.css('sheet','gone/sheet.css');"
        "this.load.animation('anim','gone/anim.json');"
        "this.load.sceneFile('scene','gone/scene.js');"
        "this.load.scenePlugin('plug','gone/plug.js');"
        "map.loadStyle('gone/style.json');"
        "map.setStyle('gone/style2.json');"
        "globe.globeImageUrl('gone/earth.jpg');"
        "viewer.entities.add({model:{uri:'gone/m.glb'}});"
        "tileset={uri:'gone/tiles.b3dm'};"
        "new Rive({src:'gone/anim.riv'});"
        "rive.Rive({src:'gone/anim2.riv'});"
        "Laya.loader.create('gone/laya.json');"
        "assetManager.loadAny('gone/cocos.png');"
        "precacheAndRoute(['gone/pre-a.js','gone/pre-b.css']);"
        "precacheAndRoute([{url:'gone/pre-c.js',"
        "revision:'abc123'}]);"
        "addToCacheList(['gone/cache-a.js']);"
        "addToCacheList([{url:'gone/cache-b.js'}]);"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/live.m3u8", "gone/live.mpd", "gone/track.gpx",
            "gone/area.geojson", "gone/omni.csv", "gone/omni.kml",
            "gone/omni.gpx", "gone/omni.topojson",
            "gone/omni.wkt", "gone/omni.geojson",
            "gone/leaf.kml", "gone/leaf.gpx", "gone/art.mp4",
            "gone/dp.mp4", "gone/page.html", "gone/sheet.css",
            "gone/anim.json", "gone/scene.js", "gone/plug.js",
            "gone/style.json", "gone/style2.json",
            "gone/earth.jpg", "gone/m.glb", "gone/tiles.b3dm",
            "gone/anim.riv", "gone/anim2.riv", "gone/laya.json",
            "gone/cocos.png", "gone/pre-a.js", "gone/pre-b.css",
            "gone/pre-c.js", "gone/cache-a.js",
            "gone/cache-b.js"):
        assert expected in refs, expected
    # Names / service / directory forms stay unjudged.
    for name in ("page", "sheet", "anim", "scene", "plug",
                 "abc123"):
        assert name not in refs, name
    assert GUARD._js_literal_refs(
        "esri.featureLayer({url:'gone/layer'});") == []
    assert GUARD._js_literal_refs(
        "DRACOLoader.setDecoderPath('gone/draco/');") == ["gone/draco/"]
    assert GUARD._js_literal_refs(
        "assetManager.loadAny('hero');") == []
    assert GUARD._js_literal_refs(
        "precacheAndRoute([{url:'gone/x.js',"
        "revision:'r1'}]);") == ["gone/x.js"]


def test_streaming_load_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>player.load('gone/live.m3u8');"
        "omnivore.kml('gone/omni.kml');"
        "precacheAndRoute(['gone/pre-a.js']);</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/live.m3u8", "gone/omni.kml",
                     "gone/pre-a.js"):
        assert expected in joined, expected
