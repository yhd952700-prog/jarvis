"""fix65: named file loaders round 23.

Paper Raster, Tone Convolver string form, Babylon
Tools.LoadScript and Async loaders, MMD loadAnimation,
Electron loadURL, Cloudinary videoPlayer source,
Pizzicato path, elevateZoom/Magnifier zoom images,
Matter sprite texture, Cesium ParticleSystem image,
Peaks dataUri, Expo createAsync uri, Tauri
WebviewWindow url, FusionCharts jsonurl data,
Filerobot source, FontFace src object form, vis
DataSet image, i18next static loadPath, MapLibre
sprite base path, Godot executable path, Cytoscape
background-image, spline/rive/dotlottie/lottie player
markup and Sirv div data-src all used to pass
silently. Name-only forms, variable forms, template
forms, inline data objects, upload/API endpoints and
fetch relative targets stay unjudged.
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


def test_named_file_loaders_round23_are_collected():
    js = (
        "new paper.Raster('gone/raster.png');"
        "new paper.Raster({source:'gone/raster2.png'});"
        "new Tone.Convolver('gone/impulse.wav');"
        "BABYLON.Tools.LoadScript('gone/plugin.js',cb);"
        "await BABYLON.ImportMeshAsync('gone/model.glb',"
        "scene);"
        "await BABYLON.AppendAsync('gone/scene.babylon',"
        "scene);"
        "await BABYLON.LoadAsync('gone/scene2.babylon',"
        "engine);"
        "await BABYLON.LoadAssetContainerAsync("
        "'gone/container.glb',scene);"
        "await BABYLON.ImportAnimationsAsync("
        "'gone/anim.glb',scene);"
        "loader.loadAnimation('gone/anim.vmd',mesh,cb);"
        "win.loadURL('gone/page.html');"
        "cloudinary.videoPlayer(el).source("
        "'gone/video.mp4');"
        "new Pizzicato.Sound({source:'file',"
        "options:{path:'gone/pizza.mp3'}});"
        "$('#z').elevateZoom({zoomImage:'gone/zoom.png'});"
        "magnifier.attach({thumb:'gone/thumb.png',"
        "large:'gone/large.png'});"
        "Bodies.rectangle(0,0,10,10,{render:{sprite:"
        "{texture:'gone/sprite.png'}}});"
        "new Cesium.ParticleSystem("
        "{image:'gone/particle.png'});"
        "Peaks.init({dataUri:{arraybuffer:'gone/wave.dat',"
        "json:'gone/wave.json'}});"
        "await Audio.Sound.createAsync("
        "{uri:'gone/song.mp3'});"
        "new WebviewWindow('main',{url:'gone/tauri.html'});"
        "new FusionCharts({dataSource:{dataFormat:"
        "'jsonurl',data:'gone/chart.json'}});"
        "new FilerobotImageEditor(el,"
        "{source:'gone/photo.png'});"
        "new FontFace('MyFont',{src:'gone/font.woff2'});"
        "new vis.DataSet([{id:1,shape:'image',"
        "image:'gone/node.png'}]);"
        "i18next.init({backend:{loadPath:'gone/en.json'}});"
        "const style={sprite:'gone/sprite'};"
        "new Engine({executable:'gone/game',"
        "mainPack:'gone/game.pck'});"
        "cytoscape({style:[{selector:'node',style:"
        "{'background-image':'gone/cyto.png'}}]});"
        "const a=`<spline-viewer url='gone/scene.splinecode'>"
        "</spline-viewer>`;"
        "const b=`<rive-player src='gone/anim.riv'>"
        "</rive-player>`;"
        "const c=`<dotlottie-player src='gone/anim.lottie'>"
        "</dotlottie-player>`;"
        "const d=`<lottie-player src='gone/anim.json'>"
        "</lottie-player>`;"
        "const e=`<div class='Sirv' data-src='gone/spin.spin'>"
        "</div>`;"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/raster.png", "gone/raster2.png",
            "gone/impulse.wav", "gone/plugin.js",
            "gone/model.glb", "gone/scene.babylon",
            "gone/scene2.babylon", "gone/container.glb",
            "gone/anim.glb", "gone/anim.vmd",
            "gone/page.html", "gone/video.mp4",
            "gone/pizza.mp3", "gone/zoom.png",
            "gone/thumb.png", "gone/large.png",
            "gone/sprite.png", "gone/particle.png",
            "gone/wave.dat", "gone/wave.json",
            "gone/song.mp3", "gone/tauri.html",
            "gone/chart.json", "gone/photo.png",
            "gone/font.woff2", "gone/node.png",
            "gone/en.json", "gone/sprite", "gone/game",
            "gone/game.pck", "gone/cyto.png",
            "gone/scene.splinecode", "gone/anim.riv",
            "gone/anim.lottie", "gone/anim.json",
            "gone/spin.spin"):
        assert expected in refs, expected


def test_round23_exclusions_stay_unjudged():
    js = (
        "new paper.Raster('hero');"
        "new Tone.Convolver('impulse');"
        "win.loadURL(page);"
        "cloudinary.videoPlayer(el).source("
        "{publicId:'gone/video'});"
        "new Pizzicato.Sound({source:'file',"
        "options:{path:'song'}});"
        "$('#z').elevateZoom({zoomImage:'zoom'});"
        "magnifier.attach({thumb:'thumb',large:'large'});"
        "Bodies.rectangle(0,0,1,1,{render:{sprite:"
        "{texture:'hero'}}});"
        "Peaks.init({dataUri:{arraybuffer:'wave',"
        "json:'wave'}});"
        "await Audio.Sound.createAsync("
        "require('gone/song.mp3'));"
        "new FusionCharts({dataSource:{dataFormat:'json',"
        "data:{chart:{}}}});"
        "new FilerobotImageEditor(el,{source:'photo'});"
        "new vis.DataSet([{id:1,shape:'image',"
        "image:'hero'}]);"
        "i18next.init({backend:{loadPath:"
        "'gone/{{lng}}.json'}});"
        "const style={sprite:'sprite'};"
        "new Engine({executable:'game'});"
        "cytoscape({style:[{selector:'node',style:"
        "{'background-image':'hero'}}]});"
        "const a=`<spline-viewer url=${url}>"
        "</spline-viewer>`;"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
