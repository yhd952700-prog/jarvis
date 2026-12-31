"""fix40 守卫：ping 列表逐项、data-url/bgset/zoom-image/
large 与 Stimulus url-value、MathML altimg/glyphRef/
definitionURL、embed qtsrc、DOCTYPE 外部 DTD、meta
thumbnail/image/url/pin:media/music:song/twitter:app:url、
按名资产加载器（Babylon SceneLoader/Tone/Clappr/Vimeo/
flv.js/mpegts/APlayer/WaveSurfer/map setStyle 与 Map
style/Leaflet icon 与 overlay/OpenLayers XYZ 与 Icon/
Cesium DataSource 与 Model/TensorFlow.js/ONNX Runtime/
vegaEmbed/jwplayer load/video.js sources/
backgroundFetch/addToCacheList/require 与 SystemJS
config）、JSON-LD thumbnail/icon/serviceUrl/isBasedOn/
relatedLink 等、manifest 扩展键与 tab_strip
new_tab_button 本地悬空。"""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_frontend_guardrails",
        ROOT / "scripts" / "check_frontend_guardrails.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tree(base: Path, html: str, files=None, manifest_extra=None) -> Path:
    ui2 = base / "ui2-workbench"
    (ui2 / "icons").mkdir(parents=True)
    (ui2 / "index.html").write_text(html, encoding="utf-8")
    (ui2 / "icons" / "icon-192.png").write_bytes(b"x")
    manifest = {"start_url": "/ui2/", "scope": "/ui2/",
                "icons": [{"src": "icons/icon-192.png"}]}
    if manifest_extra:
        manifest.update(manifest_extra)
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name, data in (files or {}).items():
        path = ui2 / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ui2


BASE = '<link rel="manifest" href="manifest.webmanifest">'
GOOD_FILES = {"page.html": b"x", "pic.png": b"x", "mod.js": b"x",
              "style.css": b"x", "movie.mp4": b"x",
              "sound.mp3": b"x", "scene.glb": b"x",
              "assets/scene.glb": b"x", "data.geojson": b"x",
              "model/model.json": b"x", "model.onnx": b"x",
              "spec.json": b"x", "bundle.zip": b"x",
              "doc.dtd": b"x", "movie.mov": b"x",
              "sw.js": b"x", "bg.js": b"x", "cs.js": b"x",
              "cs.css": b"x", "war.png": b"x",
              "popup.html": b"x", "options.html": b"x",
              "devtools.html": b"x", "sandbox.html": b"x",
              "newtab.html": b"x", "rules.json": b"x",
              "schema.json": b"x", "mod.nmf": b"x",
              "plugin.dll": b"x", "app.html": b"x"}


def test_good_tree_passes(tmp_path):
    guard = _load()
    html = (
        '<!DOCTYPE html SYSTEM "doc.dtd">' + BASE
        + '<a ping="page.html page.html">x</a>'
        '<div data-url="pic.png" data-bgset="pic.png 1x" '
        'data-zoom-image="pic.png" data-large="pic.png" '
        'data-gallery-url-value="pic.png"></div>'
        '<math altimg="pic.png"></math>'
        '<altGlyph glyphRef="pic.png#x"></altGlyph>'
        '<annotation definitionURL="page.html"></annotation>'
        '<embed qtsrc="movie.mov">'
        '<meta name="thumbnail" content="pic.png">'
        '<meta name="image" content="pic.png">'
        '<meta name="url" content="page.html">'
        '<meta name="pin:media" content="pic.png">'
        '<meta property="music:song" content="page.html">'
        '<meta name="twitter:app:url:iphone" content="page.html">'
        "<script>"
        "BABYLON.SceneLoader.ImportMesh('','assets/','scene.glb',s);"
        "BABYLON.SceneLoader.Append('assets/','scene.glb',s);"
        "new Tone.Player('sound.mp3');"
        "new Tone.Player({url:'sound.mp3'});"
        "new Tone.Sampler({urls:{C4:'sound.mp3'}});"
        "new Clappr.Player({source:'movie.mp4'});"
        "new Vimeo.Player(el,{url:'movie.mp4'});"
        "flvjs.createPlayer({url:'movie.mp4'});"
        "mpegts.createPlayer({url:'movie.mp4'});"
        "new APlayer({audio:[{url:'sound.mp3',cover:'pic.png'}]});"
        "WaveSurfer.create({url:'sound.mp3'});"
        "map.setStyle('spec.json');"
        "new maplibregl.Map({style:'spec.json'});"
        "L.tileLayer('tiles/{z}/{x}/{y}.png');"
        "L.icon({iconUrl:'pic.png',shadowUrl:'pic.png'});"
        "L.imageOverlay('pic.png',bounds);"
        "L.videoOverlay('movie.mp4',bounds);"
        "new ol.source.XYZ({url:'tiles/{z}/{x}/{y}.png'});"
        "new ol.style.Icon({src:'pic.png'});"
        "Cesium.GeoJsonDataSource.load('data.geojson');"
        "Cesium.Model.fromGltf({url:'scene.glb'});"
        "new Cesium.UrlTemplateImageryProvider("
        "{url:'tiles/{z}/{x}/{y}.png'});"
        "tf.loadLayersModel('model/model.json');"
        "tf.loadGraphModel('model/model.json');"
        "ort.InferenceSession.create('model.onnx');"
        "vegaEmbed('#vis','spec.json');"
        "jwplayer('p').load({file:'movie.mp4'});"
        "videojs('p',{sources:[{src:'movie.mp4'}]});"
        "reg.backgroundFetch.fetch('id',['bundle.zip']);"
        "workbox.precaching.addToCacheList([{url:'mod.js'},'mod.js']);"
        "require.config({paths:{app:'mod'}});"
        "SystemJS.config({map:{app:'mod.js'}});"
        'fetch("./api/items");</script>'
        '<script type="application/ld+json">'
        '{"@type":"Article","thumbnail":"pic.png",'
        '"icon":"pic.png","serviceUrl":"page.html",'
        '"isBasedOn":"page.html","relatedLink":"page.html",'
        '"archivedAt":"page.html",'
        '"merchantReturnLink":"page.html",'
        '"prescribingInfo":"page.html"}</script>')
    manifest_extra = {
        "background": {"service_worker": "sw.js",
                       "scripts": ["bg.js"]},
        "content_scripts": [{"js": ["cs.js"], "css": ["cs.css"]}],
        "web_accessible_resources": [{"resources": ["war.png"]}],
        "action": {"default_popup": "popup.html",
                   "default_icon": "pic.png"},
        "options_page": "options.html",
        "options_ui": {"page": "options.html"},
        "devtools_page": "devtools.html",
        "sandbox": {"pages": ["sandbox.html"]},
        "chrome_url_overrides": {"newtab": "newtab.html"},
        "declarative_net_request": {
            "rule_resources": [{"path": "rules.json"}]},
        "storage": {"managed_schema": "schema.json"},
        "nacl_modules": [{"path": "mod.nmf"}],
        "plugins": [{"path": "plugin.dll"}],
        "app": {"launch": {"local_path": "app.html"}},
        "tab_strip": {"new_tab_button": {"url": "newtab.html"}},
    }
    ui2 = _tree(tmp_path, html, GOOD_FILES, manifest_extra)
    assert guard.check_ui2(ui2) == []


def test_dangling_forms_caught(tmp_path):
    guard = _load()
    html = (
        '<!DOCTYPE html SYSTEM "gone.dtd">' + BASE
        + '<a ping="page.html gone.html">x</a>'
        '<div data-url="gone.png" data-bgset="gone.png 1x" '
        'data-zoom-image="gone.png" data-large="gone.png" '
        'data-gallery-url-value="gone.png"></div>'
        '<math altimg="gone.png"></math>'
        '<altGlyph glyphRef="gone.svg#x"></altGlyph>'
        '<annotation definitionURL="gone.html"></annotation>'
        '<embed qtsrc="gone.mov">'
        '<meta name="thumbnail" content="gone.jpg">'
        '<meta name="image" content="gone.jpg">'
        '<meta name="url" content="gone.html">'
        '<meta name="pin:media" content="gone.jpg">'
        '<meta property="music:song" content="gone.html">'
        '<meta name="twitter:app:url:iphone" content="gone.html">'
        "<script>"
        "BABYLON.SceneLoader.ImportMesh('','assets/','gone.glb',s);"
        "new Tone.Player('gone.mp3');"
        "new Tone.Sampler({urls:{C4:'gone.mp3'}});"
        "new Clappr.Player({source:'gone.mp4'});"
        "new Vimeo.Player(el,{url:'gone.mp4'});"
        "flvjs.createPlayer({url:'gone.flv'});"
        "new APlayer({audio:[{url:'gone.mp3',cover:'gone.jpg'}]});"
        "WaveSurfer.create({url:'gone.mp3'});"
        "map.setStyle('gone.json');"
        "new maplibregl.Map({style:'gone.json'});"
        "L.icon({iconUrl:'gone.png'});"
        "L.imageOverlay('gone.png',bounds);"
        "new ol.style.Icon({src:'gone.png'});"
        "Cesium.GeoJsonDataSource.load('gone.geojson');"
        "Cesium.Model.fromGltf({url:'gone.glb'});"
        "tf.loadLayersModel('gone/model.json');"
        "ort.InferenceSession.create('gone.onnx');"
        "vegaEmbed('#vis','gone.json');"
        "jwplayer('p').load({file:'gone.mp4'});"
        "videojs('p',{sources:[{src:'gone.mp4'}]});"
        "reg.backgroundFetch.fetch('id',['gone.zip']);"
        "workbox.precaching.addToCacheList([{url:'gone.js'}]);"
        "require.config({paths:{app:'gone/app'}});"
        "SystemJS.config({map:{app:'gone/app.js'}});"
        "</script>"
        '<script type="application/ld+json">'
        '{"@type":"Article","thumbnail":"gone.jpg",'
        '"serviceUrl":"gone.html"}</script>')
    manifest_extra = {
        "background": {"service_worker": "gone-sw.js"},
        "content_scripts": [{"js": ["gone-cs.js"]}],
        "action": {"default_popup": "gone-popup.html"},
        "options_page": "gone-options.html",
        "devtools_page": "gone-devtools.html",
        "sandbox": {"pages": ["gone-sandbox.html"]},
        "chrome_url_overrides": {"newtab": "gone-newtab.html"},
        "declarative_net_request": {
            "rule_resources": [{"path": "gone-rules.json"}]},
        "storage": {"managed_schema": "gone-schema.json"},
        "nacl_modules": [{"path": "gone.nmf"}],
        "plugins": [{"path": "gone.dll"}],
        "app": {"launch": {"local_path": "gone-app.html"}},
        "tab_strip": {"new_tab_button": {"url": "gone-newtab.html"}},
    }
    ui2 = _tree(tmp_path, html, GOOD_FILES, manifest_extra)
    problems = guard.check_ui2(ui2)
    joined = "\n".join(problems)
    for needle in ("gone.dtd", "gone.html", "gone.png",
                   "gone.svg", "gone.mov", "gone.jpg",
                   "assets/gone.glb", "gone.mp3", "gone.mp4",
                   "gone.flv", "gone.json", "gone.geojson",
                   "gone.glb", "gone/model.json", "gone.onnx",
                   "gone.zip", "gone.js", "gone/app.js",
                   "gone-sw.js", "gone-cs.js", "gone-popup.html",
                   "gone-options.html", "gone-devtools.html",
                   "gone-sandbox.html", "gone-newtab.html",
                   "gone-rules.json", "gone-schema.json",
                   "gone.nmf", "gone.dll", "gone-app.html"):
        assert needle in joined, needle
