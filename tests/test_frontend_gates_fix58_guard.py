"""fix58: named file loaders round 16.

Babylon HDRCubeTexture/EquiRectangularCubeTexture/
SpriteManager/NodeMaterial.ParseFromFileAsync, Pixi
Assets.init manifest, Cesium SingleTileImageryProvider/
MapboxStyleImageryProvider style file form/SkyBox
sources, deck.gl SimpleMeshLayer mesh/texture, ECharts
symbol image://, Highcharts backgroundImage and marker
symbol url(), Chart.js choropleth outline, d3-graphviz
dot, maplibre addSprite, Wad source, Amplitude songs,
Plyr.setup poster, xgplayer/Clappr/Bitmovin/OGVPlayer
config forms, peaks.init mediaUrl, LABjs.script,
Modernizr.load, Workbox constructor and registerSW url
all used to pass silently. Name-only forms, tile
templates, service-layer urls and fetch relative
targets stay unjudged.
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


def test_named_file_loaders_round16_are_collected():
    js = (
        "new HDRCubeTexture('gone/a.hdr',scene,128);"
        "new EquiRectangularCubeTexture(scene,"
        "'gone/b.jpg',512);"
        "new BABYLON.SpriteManager('s','gone/atlas.png',"
        "10,64,scene);"
        "BABYLON.NodeMaterial.ParseFromFileAsync('n',"
        "'gone/mat.json',scene);"
        "Assets.init({manifest:'gone/manifest.json'});"
        "new SingleTileImageryProvider("
        "{url:'gone/tile.png'});"
        "new MapboxStyleImageryProvider("
        "{style:'gone/style.json'});"
        "new SkyBox({sources:{positiveX:'gone/px.png',"
        "negativeZ:'gone/nz.png'}});"
        "new SimpleMeshLayer({mesh:'gone/m.obj',"
        "texture:'gone/t.png'});"
        "chart.setOption({series:[{symbol:"
        "'image://gone/s.png'}]});"
        "new Highcharts.Chart({chart:"
        "{backgroundImage:'gone/bg.png'}});"
        "series.marker.symbol='url(gone/m.png)';"
        "new Chart(ctx,{type:'choropleth',data:"
        "{datasets:[{outline:'gone/world.json'}]}});"
        "graphviz.dot('gone/a.dot');"
        "map.addSprite('s','gone/sprite.json');"
        "Wad({source:'gone/a.ogg'});"
        "new Amplitude({songs:[{url:'gone/b.ogg',"
        "cover_art_url:'gone/c.jpg'}]});"
        "Plyr.setup('#p',{poster:'gone/p.jpg'});"
        "xgplayer({url:'gone/v.mp4',"
        "poster:'gone/q.jpg'});"
        "Clappr.Player({source:'gone/w.mp4',"
        "poster:'gone/r.jpg'});"
        "Bitmovin.Player({source:{dash:'gone/m.mpd',"
        "poster:'gone/s.jpg'}});"
        "new OGVPlayer({src:'gone/v.ogv',"
        "poster:'gone/t.jpg'});"
        "peaks.init({mediaUrl:'gone/d.ogg'});"
        "LABjs.script('gone/a.js');"
        "Modernizr.load({load:'gone/b.js'});"
        "new Workbox('gone/sw.js');"
        "registerSW({url:'gone/sw2.js'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.hdr", "gone/b.jpg", "gone/atlas.png",
            "gone/mat.json", "gone/manifest.json",
            "gone/tile.png", "gone/style.json",
            "gone/px.png", "gone/nz.png", "gone/m.obj",
            "gone/t.png", "gone/s.png", "gone/bg.png",
            "gone/m.png", "gone/world.json", "gone/a.dot",
            "gone/sprite.json", "gone/a.ogg", "gone/b.ogg",
            "gone/c.jpg", "gone/p.jpg", "gone/v.mp4",
            "gone/q.jpg", "gone/w.mp4", "gone/r.jpg",
            "gone/m.mpd", "gone/s.jpg", "gone/v.ogv",
            "gone/t.jpg", "gone/d.ogg", "gone/a.js",
            "gone/b.js", "gone/sw.js", "gone/sw2.js"):
        assert expected in refs, expected
    # Name-only, template, service and API forms stay
    # unjudged.
    assert GUARD._js_literal_refs(
        "new MapboxStyleImageryProvider("
        "{style:'streets'});") == []
    assert GUARD._js_literal_refs(
        "new Workbox('sw');") == []
    assert GUARD._js_literal_refs(
        "graphviz.dot('graph');") == []
    assert GUARD._js_literal_refs(
        "new Cesium.UrlTemplateImageryProvider("
        "{url:'gone/{z}/{x}/{y}.png'});") == []
    assert GUARD._js_literal_refs(
        "fetch('gone/data.json');") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>new Workbox('gone/sw.js');"
        "LABjs.script('gone/a.js');"
        "new HDRCubeTexture('gone/a.hdr',scene,128);"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/sw.js", "gone/a.js",
                     "gone/a.hdr"):
        assert expected in joined, expected
