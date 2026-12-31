"""fix71: named file loaders round 29.

Peaks mediaUrl, a-nft url, 8thwall imageTargetData
array, kepler addDataToMap data, dash addTextTrack,
shaka addTextTrackAsync, Pixi Spritesheet second
arg, Phaser load.textureAtlas second/third args,
Tesseract.recognize langPath/workerPath/corePath,
sherpa createOfflineRecognizer model, ml5.poseNet
second arg, workerize, toxicity.load array second
arg, OpenCV CascadeClassifier load, PlayCanvas
loadSceneHierarchy/loadSceneSettings and A-Frame
*-model component strings all used to pass silently.
Name-only forms, variable forms, directory forms,
tile templates, upload/API endpoints and fetch
relative targets stay unjudged.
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


def test_named_file_loaders_round29_are_collected():
    js = (
        "Peaks.init({mediaUrl:'gone/peaks.mp3'});"
        "const a=\"<a-nft url='gone/marker'>\";"
        "XR8.XrController.configure("
        "{imageTargetData:['gone/target.json']});"
        "keplerGl.addDataToMap("
        "{datasets:[{data:'gone/kepler.csv'}]});"
        "player.addTextTrack('gone/dash.vtt');"
        "player.addTextTrackAsync('gone/shaka.vtt','en');"
        "new PIXI.Spritesheet(texture,'gone/sheet.json');"
        "this.load.textureAtlas('k','gone/atlas.png',"
        "'gone/atlas.json');"
        "Tesseract.recognize(img,'eng',"
        "{langPath:'gone/lang-data',"
        "workerPath:'gone/tess-worker.js',"
        "corePath:'gone/tess-core.js'});"
        "createOfflineRecognizer({model:'gone/sherpa.onnx'});"
        "ml5.poseNet(video,'gone/posenet.json');"
        "workerize('gone/workerize.js');"
        "toxicity.load(0.9,['gone/toxicity.json']);"
        "new cv.CascadeClassifier().load('gone/cascade.xml');"
        "app.loadSceneHierarchy('gone/hierarchy.json');"
        "app.loadSceneSettings('gone/settings.json');"
        "const b=\"<a-entity gltf-model='gone/model.glb'>\";"
        "const c=\"<a-entity obj-model='obj: gone/model.obj;"
        " mtl: gone/model.mtl'>\";"
        "const d=\"<a-entity ply-model='src: gone/model.ply'>\";"
        "const e=\"<a-entity collada-model='gone/model.dae'>\";"
        "const f=\"<a-entity fbx-model='gone/model.fbx'>\";"
        "const g=\"<a-entity stl-model='gone/model.stl'>\";"
        "const h=\"<a-entity usdz-model='gone/model.usdz'>\";"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/peaks.mp3", "gone/marker",
            "gone/target.json", "gone/kepler.csv",
            "gone/dash.vtt", "gone/shaka.vtt",
            "gone/sheet.json", "gone/atlas.png",
            "gone/atlas.json", "gone/lang-data",
            "gone/tess-worker.js", "gone/tess-core.js",
            "gone/sherpa.onnx", "gone/posenet.json",
            "gone/workerize.js", "gone/toxicity.json",
            "gone/cascade.xml", "gone/hierarchy.json",
            "gone/settings.json", "gone/model.glb",
            "gone/model.obj", "gone/model.mtl",
            "gone/model.ply", "gone/model.dae",
            "gone/model.fbx", "gone/model.stl",
            "gone/model.usdz"):
        assert expected in refs, expected


def test_round29_exclusions_stay_unjudged():
    js = (
        "Peaks.init({mediaUrl:'song'});"
        "const a=\"<a-nft url='marker'>\";"
        "keplerGl.addDataToMap({datasets:[{data:'rows'}]});"
        "player.addTextTrack('captions');"
        "new PIXI.Spritesheet(texture,'sheet');"
        "this.load.textureAtlas('k','atlas','data');"
        "Tesseract.recognize(img,'eng',{langPath:'lang'});"
        "createOfflineRecognizer({model:'model'});"
        "ml5.poseNet(video,'model');"
        "workerize('worker');"
        "toxicity.load(0.9,['model']);"
        "app.loadSceneHierarchy('hierarchy');"
        "const b=\"<a-entity gltf-model='model'>\";"
        "new FeatureLayer({url:'gone/layer.json'});"
        "new Dropzone(el,{url:'gone/upload'});"
        "history.pushState({},'','gone/history.html');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
