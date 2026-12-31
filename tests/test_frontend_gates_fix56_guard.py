"""fix56: named file loaders round 14.

Phaser load.audio/audioSprite array forms, AnyChart
loadCsvFile, Effekseer loadEffect, enchant preload
array/single string, Speckle loadObject, TIC-80
loadCart, WasmBoy loadROM, DOSBox dosbox.run, Laya
Scene.open, Impact ig.Font, Crafty sprite/audio.add,
maptalks GeoJSONLayer data, krpano embedpano xml/swf,
Pannellum/PhotoSphereViewer panorama/preview,
OpenLayers ol.source.Vector url, GDevelop
playSound/playMusic and Construct getProjectFileUrl
all used to pass silently. Name-only forms, inline
object forms, Pannellum multiRes directory form, krpano
html5 mode strings and the DOSBox second-arg exe name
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


def test_named_file_loaders_round14_are_collected():
    js = (
        "this.load.audio('bgm',"
        "['gone/bgm.ogg','gone/bgm.mp3']);"
        "this.load.audioSprite('sfx','gone/sfx.json',"
        "['gone/sfx.ogg']);"
        "anychart.data.loadCsvFile('gone/d.csv');"
        "effekseer.loadEffect('gone/a.efk');"
        "game.preload(['gone/a.png','gone/b.ogg']);"
        "game.preload('gone/c.png');"
        "viewer.loadObject('gone/a.speckle');"
        "tic80.loadCart('gone/a.tic');"
        "WasmBoy.loadROM('gone/a.gb');"
        "dosbox.run('gone/a.zip','GAME.EXE');"
        "Laya.Scene.open('gone/a.scene');"
        "new ig.Font('gone/font.png');"
        "Crafty.sprite('gone/a.png',{hero:[0,0]});"
        "Crafty.audio.add('bgm',['gone/bgm.ogg']);"
        "Crafty.audio.add('sfx','gone/sfx.ogg');"
        "new maptalks.GeoJSONLayer('g',"
        "{data:'gone/d.geojson'});"
        "embedpano({swf:'gone/tour.swf',"
        "xml:'gone/tour.xml',html5:'auto'});"
        "pannellum.viewer('v',{panorama:'gone/a.jpg',"
        "preview:'gone/p.jpg'});"
        "new PhotoSphereViewer.Viewer("
        "{panorama:'gone/b.jpg'});"
        "new ol.source.Vector({url:'gone/e.geojson'});"
        "soundManager.playSound('gone/a.ogg');"
        "soundManager.playMusic('gone/b.ogg');"
        "runtime.assets.getProjectFileUrl("
        "'gone/data.json');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/bgm.ogg", "gone/bgm.mp3", "gone/sfx.ogg",
            "gone/d.csv", "gone/a.efk", "gone/a.png",
            "gone/b.ogg", "gone/c.png", "gone/a.speckle",
            "gone/a.tic", "gone/a.gb", "gone/a.zip",
            "gone/a.scene", "gone/font.png",
            "gone/d.geojson", "gone/tour.swf",
            "gone/tour.xml", "gone/a.jpg", "gone/p.jpg",
            "gone/b.jpg", "gone/e.geojson", "gone/a.ogg",
            "gone/data.json"):
        assert expected in refs, expected
    assert "GAME.EXE" not in refs
    # Name-only, inline-object, directory and mode-string
    # forms stay unjudged.
    assert GUARD._js_literal_refs(
        "tic80.loadCart('cart');") == []
    assert GUARD._js_literal_refs(
        "WasmBoy.loadROM('rom');") == []
    assert GUARD._js_literal_refs(
        "anychart.data.loadCsvFile('data');") == []
    assert GUARD._js_literal_refs(
        "new maptalks.GeoJSONLayer('g',"
        "{data:{type:'FeatureCollection'}});") == []
    assert GUARD._js_literal_refs(
        "new ol.source.Vector({features:[]});") == []
    assert GUARD._js_literal_refs(
        "pannellum.viewer('v',"
        "{multiRes:{basePath:'gone/tiles'}});") == ["gone/tiles"]
    assert GUARD._js_literal_refs(
        "embedpano({html5:'auto'});") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>effekseer.loadEffect('gone/a.efk');"
        "embedpano({xml:'gone/tour.xml'});"
        "pannellum.viewer('v',"
        "{panorama:'gone/a.jpg'});"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.efk", "gone/tour.xml",
                     "gone/a.jpg"):
        assert expected in joined, expected
