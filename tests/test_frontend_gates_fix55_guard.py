"""fix55: named file loaders round 13.

Spine AssetManager loadTexture/Text/Binary/Json, MMD
loadWithAnimation pair, RPG Maker ImageManager load*
and loadBitmap folder+file, c3 data.url, Dygraph file
second arg, OpenFL Assets.getBitmapData/Text/Sound/
Bytes, videojs poster config, kaboom loadSpriteAtlas,
melon loader.preload array src, Impact ig.Image/
ig.Sound, Quintus loadTMX, Kiwi loader addAudio/JSON/
TextFile/BinaryFile/SpriteSheet/TextureAtlas name+file,
Away3D AssetLibrary.load URLRequest, Flare
loadFromFile, map marker icons (Google Marker/
GroundOverlay, HERE H.map.Icon, Bing Pushpin, Yandex
iconImageHref, AMap Marker/ImageLayer, Baidu BMap.Icon/
GroundOverlay imageURL, Tencent MarkerStyle src,
maptalks ImageLayer/markerFile), Cesium
BillboardGraphics image/ModelGraphics uri, deck.gl
IconLayer iconMapping and AnyChart geoData file form
all used to pass silently. Cesium terrain directory/
service forms, Paper importJSON strings, SVG.js svg
strings, Egret resource names, deck tile templates and
ECharts map names stay unjudged.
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


def test_named_file_loaders_round13_are_collected():
    js = (
        "am.loadTexture('gone/a.png');"
        "am.loadText('gone/a.atlas');"
        "am.loadBinary('gone/a.skel');"
        "am.loadJson('gone/a.json');"
        "new MMDLoader().loadWithAnimation("
        "'gone/m.pmx','gone/m.vmd');"
        "ImageManager.loadBitmap('img/','hero.png');"
        "ImageManager.loadPicture('gone/pic.png');"
        "c3.generate({data:{url:'gone/d.csv'}});"
        "new Dygraph(el,'gone/d.csv');"
        "Assets.getBitmapData('gone/a.png');"
        "Assets.getText('gone/a.txt');"
        "Assets.getSound('gone/a.ogg');"
        "Assets.getBytes('gone/a.bin');"
        "videojs('v',{poster:'gone/p.jpg'});"
        "loadSpriteAtlas('gone/a.png',data);"
        "me.loader.preload([{name:'a',type:'image',"
        "src:'gone/a.png'}]);"
        "new ig.Image('gone/a.png');"
        "new ig.Sound('gone/a.ogg');"
        "ig.Image('gone/b.png');"
        "Q.loadTMX('gone/m.tmx');"
        "this.game.loader.addAudio('b','gone/b.ogg');"
        "this.game.loader.addJSON('c','gone/c.json');"
        "AssetLibrary.load(new URLRequest('gone/a.awd'));"
        "FlareActor.loadFromFile('gone/a.flr');"
        "new google.maps.Marker({icon:'gone/i.png'});"
        "new google.maps.GroundOverlay('gone/a.png',b);"
        "new H.map.Icon('gone/i.png');"
        "new Microsoft.Maps.Pushpin(loc,"
        "{icon:'gone/i.png'});"
        "new ymaps.Placemark(c,{},{"
        "iconImageHref:'gone/i.png'});"
        "new AMap.Marker({icon:'gone/i.png'});"
        "new AMap.ImageLayer({url:'gone/a.png'});"
        "new BMap.Icon('gone/i.png',size);"
        "new BMap.GroundOverlay(b,"
        "{imageURL:'gone/a.png'});"
        "new TMap.MarkerStyle({src:'gone/i.png'});"
        "new maptalks.ImageLayer('a',"
        "[{url:'gone/a.png'}]);"
        "new maptalks.Marker(c,{symbol:{"
        "markerFile:'gone/i.png'}});"
        "new Cesium.BillboardGraphics("
        "{image:'gone/i.png'});"
        "new Cesium.ModelGraphics({uri:'gone/m.glb'});"
        "new IconLayer({iconAtlas:'gone/a.png',"
        "iconMapping:'gone/a.json'});"
        "anychart.map().geoData('gone/a.json');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.png", "gone/a.atlas", "gone/a.skel",
            "gone/a.json", "gone/m.pmx", "gone/m.vmd",
            "img/hero.png", "gone/pic.png", "gone/d.csv",
            "gone/a.txt", "gone/a.ogg", "gone/a.bin",
            "gone/p.jpg", "gone/b.png", "gone/m.tmx",
            "gone/b.ogg", "gone/c.json", "gone/a.awd",
            "gone/a.flr", "gone/i.png", "gone/m.glb"):
        assert expected in refs, expected
    # Directory/service, string, name and template forms
    # stay unjudged.
    assert GUARD._js_literal_refs(
        "new Cesium.CesiumTerrainProvider("
        "{url:'gone/terrain'});") == ["gone/terrain"]
    assert GUARD._js_literal_refs(
        "paper.project.importJSON('gone/a.json');") == []
    assert GUARD._js_literal_refs(
        "draw.svg('gone/a.svg');") == []
    assert GUARD._js_literal_refs(
        "RES.getResAsync('gone/a.png');") == []
    assert GUARD._js_literal_refs(
        "new TileLayer({data:"
        "'gone/{z}/{x}/{y}.png'});") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>am.loadTexture('gone/a.png');"
        "Q.loadTMX('gone/m.tmx');"
        "new google.maps.Marker({icon:'gone/i.png'});"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.png", "gone/m.tmx",
                     "gone/i.png"):
        assert expected in joined, expected
