"""fix67: named file loaders round 25.

Angular templateUrl/styleUrl/styleUrls, Leaflet
Icon.Default.imagePath, OpenLayers bare Icon src,
MapLibre setRTLTextPlugin, loaders.gl
load/loadInBatches/fetchFile, deck
fillPatternAtlas/patternAtlas, AntV Source first arg
and registerImage, Ace config.set *Path, Ext
Loader.setPath/setConfig paths, js-dos Dos
url/wdosboxUrl and emulators.dosbox*, Electron
loadExtension, Spine loadSkeletonData/loadSkeleton,
Live2D jsonPath/Live2DModel/fromSettings,
Phaser/three setBaseURL/setPath/setResourcePath/
setLibraryPath, SVG.js SVG().image/use and draw.use,
pattern/marker.image, fabric Pattern source and
setBackgroundImage/setOverlayImage, backgroundImage
assignment, KnightLab TL.Timeline/StoryMap second
arg, itowns Fetcher.* and OGC3DTilesLayer/Giro3D
Tiles3D source url, GoJS Picture source, onnxruntime
wasmPaths string/object forms, Flutter
canvasKitBaseUrl, Tauri convertFileSrc and Unity
streamingAssetsUrl in the full config all used to
pass silently. Name-only forms, variable forms, AMD
module specifiers, directory forms, upload/API
endpoints and fetch relative targets stay unjudged.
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


def test_named_file_loaders_round25_are_collected():
    js = (
        "@Component({templateUrl:'gone/app.html',"
        "styleUrls:['gone/app.css','gone/theme.css']})"
        "const c={styleUrl:'gone/one.css'};"
        "L.Icon.Default.imagePath='gone/images/';"
        "const icon=new Icon({src:'gone/marker.png'});"
        "maplibregl.setRTLTextPlugin('gone/rtl.js');"
        "setRTLTextPlugin('gone/rtl2.js',null,true);"
        "load('gone/a.glb',GLTFLoader);"
        "loadInBatches('gone/a.csv',CSVLoader);"
        "fetchFile('gone/b.glb');"
        "new PolygonLayer({fillPatternAtlas:"
        "'gone/atlas.png'});"
        "new FillStyleExtension({patternAtlas:"
        "'gone/atlas2.png'});"
        "new Source('gone/a.geojson',"
        "{parser:{type:'geojson'}});"
        "scene.registerImage('marker',"
        "'gone/marker2.png');"
        "ace.config.set('basePath','gone/ace/');"
        "ace.config.set('workerPath','gone/workers/');"
        "Ext.Loader.setPath('MyApp','gone/app');"
        "Ext.Loader.setConfig({paths:"
        "{MyApp:'gone/app2',Ext:'gone/ext'}});"
        "Dos(el,{url:'gone/game.jsdos',"
        "wdosboxUrl:'gone/wdosbox.js'});"
        "emulators.dosboxWorker('gone/bundle.jsdos');"
        "emulators.dosboxDirect('gone/bundle2.jsdos');"
        "session.loadExtension('gone/ext2');"
        "assetManager.loadSkeletonData('gone/a.json');"
        "spinePlayer.loadSkeleton('gone/b.json');"
        "L2Dwidget.init({model:"
        "{jsonPath:'gone/model.json'}});"
        "new Live2DModel('gone/model2.json');"
        "live2dModel.from('gone/model3.json');"
        "CubismModel.fromSettings('gone/model4.json');"
        "this.load.setBaseURL('gone/assets/');"
        "gltfLoader.setPath('gone/models/');"
        "loader.setResourcePath('gone/res/');"
        "rhinoLoader.setLibraryPath('gone/rhino/');"
        "SVG().image('gone/a.png');"
        "SVG().use('gone/sprite.svg#icon');"
        "draw.use('gone/sprite2.svg#icon');"
        "pattern.image('gone/pattern.png');"
        "marker.image('gone/marker3.png');"
        "new fabric.Pattern({source:'gone/pat.png'});"
        "canvas.setBackgroundImage('gone/bg.png',cb);"
        "canvas.setOverlayImage('gone/overlay.png',cb);"
        "stage.backgroundImage='gone/bg2.png';"
        "new TL.Timeline(el,'gone/data.json');"
        "new TL.StoryMap(el,'gone/data2.json');"
        "itowns.Fetcher.json('gone/a.json');"
        "itowns.Fetcher.texture('gone/tex.png');"
        "new itowns.OGC3DTilesLayer('tiles',"
        "{source:{url:'gone/tileset.json'}});"
        "new Giro3D.Tiles3D({source:"
        "{url:'gone/tileset2.json'}});"
        "go.GraphObject.make(go.Picture,"
        "{source:'gone/pic.png'});"
        "new go.Picture({source:'gone/pic2.png'});"
        "ort.env.wasm.wasmPaths='gone/ort/';"
        "ort.env.wasm.wasmPaths="
        "{wasm:'gone/ort.wasm',mjs:'gone/ort.mjs'};"
        "_flutter.loader.load({config:"
        "{canvasKitBaseUrl:'gone/canvaskit/'}});"
        "convertFileSrc('gone/file.png');"
        "createUnityInstance(canvas,"
        "{dataUrl:'gone/a.data',"
        "frameworkUrl:'gone/a.framework.js',"
        "codeUrl:'gone/a.wasm',"
        "streamingAssetsUrl:'gone/StreamingAssets'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/app.html", "gone/app.css",
            "gone/theme.css", "gone/one.css",
            "gone/images/", "gone/marker.png",
            "gone/rtl.js", "gone/rtl2.js",
            "gone/a.glb", "gone/a.csv", "gone/b.glb",
            "gone/atlas.png", "gone/atlas2.png",
            "gone/a.geojson", "gone/marker2.png",
            "gone/ace/", "gone/workers/", "gone/app",
            "gone/app2", "gone/ext", "gone/game.jsdos",
            "gone/wdosbox.js", "gone/bundle.jsdos",
            "gone/bundle2.jsdos", "gone/ext2",
            "gone/a.json", "gone/b.json",
            "gone/model.json", "gone/model2.json",
            "gone/model3.json", "gone/model4.json",
            "gone/assets/", "gone/models/", "gone/res/",
            "gone/rhino/", "gone/a.png",
            "gone/sprite.svg#icon",
            "gone/sprite2.svg#icon",
            "gone/pattern.png", "gone/marker3.png",
            "gone/pat.png", "gone/bg.png",
            "gone/overlay.png", "gone/bg2.png",
            "gone/data.json", "gone/data2.json",
            "gone/tex.png", "gone/tileset.json",
            "gone/tileset2.json", "gone/pic.png",
            "gone/pic2.png", "gone/ort/",
            "gone/ort.wasm", "gone/ort.mjs",
            "gone/canvaskit/", "gone/file.png",
            "gone/a.data", "gone/a.framework.js",
            "gone/a.wasm", "gone/StreamingAssets"):
        assert expected in refs, expected


def test_round25_exclusions_stay_unjudged():
    js = (
        "@Component({templateUrl:'view',"
        "styleUrls:['app']})"
        "L.Icon.Default.imagePath='images';"
        "const icon=new Icon({src:'marker'});"
        "setRTLTextPlugin('rtl');"
        "load('model',GLTFLoader);"
        "fetchFile(file);"
        "new PolygonLayer({fillPatternAtlas:'atlas'});"
        "new Source('data',{parser:{type:'geojson'}});"
        "scene.registerImage('marker','marker');"
        "ace.config.set('basePath','ace');"
        "Ext.Loader.setPath('MyApp','app');"
        "Dos(el,{url:'game'});"
        "emulators.dosboxWorker('bundle');"
        "session.loadExtension('ext');"
        "assetManager.loadSkeletonData('skeleton');"
        "L2Dwidget.init({model:{jsonPath:'model'}});"
        "new Live2DModel('model');"
        "this.load.setBaseURL('assets');"
        "gltfLoader.setPath('models');"
        "SVG().image('hero');"
        "draw.use('icon');"
        "new fabric.Pattern({source:'pattern'});"
        "canvas.setBackgroundImage('bg',cb);"
        "stage.backgroundImage='bg';"
        "new TL.Timeline(el,'data');"
        "itowns.Fetcher.json('data');"
        "new Giro3D.Tiles3D({source:{url:'tileset'}});"
        "new go.Picture({source:'hero'});"
        "ort.env.wasm.wasmPaths='ort';"
        "_flutter.loader.load({config:"
        "{canvasKitBaseUrl:'canvaskit'}});"
        "convertFileSrc('photo');"
        "require(['gone/module'],mod=>{});"
        "faceapi.nets.ssdMobilenetv1.loadFromUri("
        "'gone/models');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
