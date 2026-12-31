"""fix57: named file loaders round 15.

Phaser load.video array/config forms, CreateJS
loadManifest single-object src, OpenFL
Assets.loadBitmapData/Sound/Music/Bytes/Font async
forms, AssetLibrary.loadFromFile/Manifest, gbajs
loadRomFromFile/loadSavedataFromFile, DOSBox
dosboxUrl/wasmUrl config, Crafty.image, maptalks
VectorLayer data, FairyGUI UIPackage.addPackage,
Cocos assetManager.loadAny url object/loadRemote
array, videojs src array form, jPlayer setMedia
media keys, APlayer lrc, ArcGIS MediaLayer and
VectorTileLayer style file forms, deck.gl TextLayer
fontUrl, pptxToHtml pptxFileUrl,
PDFViewerApplication.open and xgplayer Player poster
all used to pass silently. Name-only forms, ArcGIS
service-layer urls, tile templates and directory
forms stay unjudged.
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


def test_named_file_loaders_round15_are_collected():
    js = (
        "this.load.video('v',"
        "['gone/v.mp4','gone/v.webm']);"
        "this.load.video({key:'w',url:'gone/w.mp4'});"
        "queue.loadManifest({src:'gone/m.json'});"
        "Assets.loadBitmapData('gone/a.png');"
        "Assets.loadSound('gone/a.ogg');"
        "Assets.loadMusic('gone/b.ogg');"
        "Assets.loadBytes('gone/a.bin');"
        "Assets.loadFont('gone/f.ttf');"
        "AssetLibrary.loadFromFile('gone/a.zip');"
        "AssetLibrary.loadFromManifest("
        "'gone/manifest.json');"
        "gba.loadRomFromFile('gone/a.gb');"
        "gba.loadSavedataFromFile('gone/a.sav');"
        "new Dosbox({dosboxUrl:'gone/dosbox.js',"
        "wasmUrl:'gone/dosbox.wasm'});"
        "Crafty.image('gone/c.png','repeat');"
        "new maptalks.VectorLayer('v',"
        "{data:'gone/d.geojson'});"
        "fgui.UIPackage.addPackage('gone/ui.fui');"
        "cc.assetManager.loadAny({url:'gone/a.png'});"
        "cc.assetManager.loadRemote(['gone/b.png']);"
        "player.src([{src:'gone/v.mp4'}]);"
        "$('#j').jPlayer('setMedia',"
        "{mp3:'gone/a.ogg',poster:'gone/p.jpg'});"
        "new APlayer({audio:[{url:'gone/a.ogg',"
        "lrc:'gone/a.lrc'}]});"
        "new MediaLayer({source:{type:'image',"
        "url:'gone/m.png'}});"
        "new VectorTileLayer({style:'gone/style.json'});"
        "new TextLayer({fontSettings:"
        "{fontUrl:'gone/f.woff2'}});"
        "$('#p').pptxToHtml({pptxFileUrl:'gone/a.pptx'});"
        "PDFViewerApplication.open('gone/a.pdf');"
        "PDFViewerApplication.open({url:'gone/b.pdf'});"
        "new Player({url:'gone/v.mp4',"
        "poster:'gone/p.jpg'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/v.mp4", "gone/v.webm", "gone/w.mp4",
            "gone/m.json", "gone/a.png", "gone/a.ogg",
            "gone/b.ogg", "gone/a.bin", "gone/f.ttf",
            "gone/a.zip", "gone/manifest.json",
            "gone/a.gb", "gone/a.sav", "gone/dosbox.js",
            "gone/dosbox.wasm", "gone/c.png",
            "gone/d.geojson", "gone/ui.fui",
            "gone/b.png", "gone/p.jpg", "gone/a.lrc",
            "gone/m.png", "gone/style.json",
            "gone/f.woff2", "gone/a.pptx", "gone/a.pdf",
            "gone/b.pdf"):
        assert expected in refs, expected
    # Name-only, service, inline-object and style-name
    # forms stay unjudged.
    assert GUARD._js_literal_refs(
        "gba.loadRomFromFile('rom');") == []
    assert GUARD._js_literal_refs(
        "fgui.UIPackage.addPackage('ui');") == []
    assert GUARD._js_literal_refs(
        "Assets.loadSound('sfx');") == []
    assert GUARD._js_literal_refs(
        "new TileLayer({url:'gone/tiles'});") == []
    assert GUARD._js_literal_refs(
        "new VectorTileLayer({style:'streets'});") == []
    assert GUARD._js_literal_refs(
        "new maptalks.VectorLayer('v',"
        "{data:{type:'FeatureCollection'}});") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>gba.loadRomFromFile('gone/a.gb');"
        "new Dosbox({dosboxUrl:'gone/dosbox.js'});"
        "PDFViewerApplication.open('gone/a.pdf');"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.gb", "gone/dosbox.js",
                     "gone/a.pdf"):
        assert expected in joined, expected
