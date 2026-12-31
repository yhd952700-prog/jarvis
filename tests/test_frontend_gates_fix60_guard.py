"""fix60: named file loaders round 18.

HeadJS head.js single/array/multi-arg, jsPDF addFont,
Plotly topojsonURL config, Phaser load.scripts single and
array, Babylon GUI parseFromURLAsync, PlayCanvas
loadScene, Yandex geoXml.load xml form, PMTiles
constructor, ECharts globe/map3D baseTexture and
heightTexture, JW Player playlist string, Cesium3DTileset
url object, maptalks GLTFMarkerLayer symbol url, AlaSQL
CSV/JSON/XLSX string forms, yepnope/Modernizr.load
yep/nope/both, curl.js array, Ext.Loader.loadScript url
object, YUI Y.Get.script/css, MooTools
Asset.javascript/css/image and Polymer importHref all
used to pass silently. Name-only forms, snippet ids, Ion
assetIds, decoder directory forms and fetch relative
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


def test_named_file_loaders_round18_are_collected():
    js = (
        "head.js('gone/a.js','gone/b.js');"
        "head.js(['gone/c.js']);"
        "doc.addFont('gone/font.ttf','f','normal');"
        "Plotly.newPlot('d',[],{},{topojsonURL:"
        "'gone/topo.json'});"
        "this.load.scripts('k',['gone/d.js','gone/e.js']);"
        "this.load.scripts('k2','gone/f.js');"
        "gui.parseFromURLAsync('gone/gui.json');"
        "app.scenes.loadScene('gone/scene.json');"
        "ymaps.geoXml.load('gone/a.xml');"
        "new PMTiles('gone/a.pmtiles');"
        "chart.setOption({globe:{baseTexture:"
        "'gone/earth.jpg',heightTexture:'gone/h.jpg'}});"
        "jwplayer('d').setup({playlist:'gone/list.json'});"
        "new Cesium.Cesium3DTileset({url:"
        "'gone/tileset.json'});"
        "new GLTFMarkerLayer('g',{symbol:{url:"
        "'gone/a.glb'}});"
        "alasql('SELECT * FROM CSV(\"gone/a.csv\")');"
        "alasql('SELECT * FROM JSON(\"gone/a.json\")');"
        "yepnope({test:true,yep:'gone/y.js',"
        "nope:['gone/n.js'],both:'gone/both.js'});"
        "curl(['gone/curl.js'],cb);"
        "Ext.Loader.loadScript({url:'gone/ext.js'});"
        "Y.Get.script('gone/yui.js');"
        "Y.Get.css('gone/yui.css');"
        "Asset.javascript('gone/moo.js');"
        "Asset.css('gone/moo.css');"
        "Asset.image('gone/moo.png');"
        "Polymer.Base.importHref('gone/a.html');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.js", "gone/b.js", "gone/c.js",
            "gone/font.ttf", "gone/topo.json", "gone/d.js",
            "gone/e.js", "gone/f.js", "gone/gui.json",
            "gone/scene.json", "gone/a.xml",
            "gone/a.pmtiles", "gone/earth.jpg", "gone/h.jpg",
            "gone/list.json", "gone/tileset.json",
            "gone/a.glb", "gone/a.csv", "gone/a.json",
            "gone/y.js", "gone/n.js", "gone/both.js",
            "gone/curl.js", "gone/ext.js", "gone/yui.js",
            "gone/yui.css", "gone/moo.js", "gone/moo.css",
            "gone/moo.png", "gone/a.html"):
        assert expected in refs, expected
    # Name-only, snippet, assetId, directory and API forms
    # stay unjudged.
    assert GUARD._js_literal_refs(
        "curl(['jquery'],cb);") == []
    assert GUARD._js_literal_refs(
        "gui.parseFromSnippetAsync('ABC123');") == []
    assert GUARD._js_literal_refs(
        "new Cesium.Cesium3DTileset({url:"
        "Cesium.IonResource.fromAssetId(123)});") == []
    assert GUARD._js_literal_refs(
        "app.scenes.loadSceneHierarchy('Main',cb);") == []
    assert GUARD._js_literal_refs(
        "draco.setDecoderPath('gone/draco/');") == ["gone/draco/"]
    assert GUARD._js_literal_refs(
        "fetch('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>head.js('gone/a.js');"
        "new PMTiles('gone/a.pmtiles');"
        "Asset.image('gone/a.png');"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.js", "gone/a.pmtiles",
                     "gone/a.png"):
        assert expected in joined, expected
