"""fix70: named file loaders round 28.

drei useVideoTexture/useFont/useKTX2/
useNormalTexture/useMatcapTexture/useCubeTexture
array, Svg/PositionalAudio/IKImage/IKVideo JSX,
a-marker url, A-Frame sound/material component
strings, Syncfusion Maps shapeDataPath/imageUrl and
Diagram source, Kendo MediaPlayer media source/
poster, DevExtreme dxMap iconSrc, G6 img, AMap.Icon
image, go Picture source assignment, Pixi Sound.from
and sound.add second arg, NutrientViewer document,
UV.init manifest, Tify manifestUrl, GIF workerScript,
Peaks dataUri, FusionCharts bgImage, exifr.parse,
Webcam set_swf_url, loadVideoByUrl/loadVideo, Needle
AssetReference.getOrCreate, Laya3D.load, ZXing
decodeFromVideoUrl, WebAudioFont loadInstrument,
Quill insertEmbed third arg, Summernote insertImage
second arg, uploadcare fileFrom second arg, d3.queue
defer second arg, Blazor loadBootResource return,
Babylon createDefaultEnvironment environmentTexture,
Excalibur FontSource, Foxit PDFUI file, ONLYOFFICE
logo image, Plotly geojson, Cesium billboard image,
Azure ImageLayer url, AG Charts background image and
FullCalendar resources all used to pass silently.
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


def test_named_file_loaders_round28_are_collected():
    js = (
        "useVideoTexture('gone/video.mp4');"
        "useFont('gone/font.json');"
        "useKTX2('gone/tex.ktx2');"
        "useNormalTexture('gone/normal.png');"
        "useMatcapTexture('gone/matcap.png');"
        "useCubeTexture(['gone/px.png','gone/nx.png']);"
        "const a=<Svg src='gone/icon.svg' />;"
        "const b=<PositionalAudio url='gone/sound.mp3' />;"
        "const c=<IKImage path='gone/ik.jpg' />;"
        "const d=<IKVideo path='gone/ik.mp4' />;"
        "const e=\"<a-marker url='gone/marker.patt'>"
        "</a-marker>\";"
        "const f=\"<a-entity sound='src: "
        "url(gone/aframe.mp3)'></a-entity>\";"
        "const g=\"<a-box material='src: gone/tex.png'>"
        "</a-box>\";"
        "new Maps({layers:[{shapeDataPath:'gone/map.json',"
        "markerSettings:{imageUrl:'gone/marker.png'}}]});"
        "new Diagram({nodes:[{shape:{type:'Image',"
        "source:'gone/diagram.png'}}]});"
        "$('#m').kendoMediaPlayer({media:"
        "{source:'gone/movie.mp4',"
        "poster:'gone/poster.jpg'}});"
        "$('#m').dxMap({markers:[{iconSrc:'gone/pin.png'}]});"
        "graph.node({img:'gone/g6.png'});"
        "new AMap.Icon({image:'gone/amap.png'});"
        "pic.source='gone/go.png';"
        "Sound.from('gone/pixi.mp3');"
        "sound.add('bgm','gone/bgm.mp3');"
        "NutrientViewer.load({document:'gone/doc.pdf',"
        "container:'#c'});"
        "UV.init('uv',{manifest:'gone/uv.json'});"
        "new Tify({manifestUrl:'gone/tify.json'});"
        "new GIF({workerScript:'gone/gif.worker.js'});"
        "Peaks.init({waveformData:"
        "{dataUri:'gone/wave.dat'}});"
        "new FusionCharts({dataSource:"
        "{chart:{bgImage:'gone/fusion.png'}}});"
        "exifr.parse('gone/photo.jpg');"
        "Webcam.set_swf_url('gone/webcam.swf');"
        "player.loadVideoByUrl('gone/yt.mp4');"
        "player.loadVideo('gone/vimeo.mp4');"
        "AssetReference.getOrCreate('gone/needle.glb');"
        "Laya3D.load('gone/scene.ls');"
        "reader.decodeFromVideoUrl('gone/barcode.mp4');"
        "player.loader.loadInstrument('gone/inst.js');"
        "quill.insertEmbed(0,'image','gone/quill.png');"
        "$('#s').summernote('insertImage',"
        "'gone/summer.jpg');"
        "uploadcare.fileFrom('url','gone/up.jpg');"
        "d3.queue().defer(d3.json,'gone/queue.json');"
        "Blazor.start({loadBootResource:"
        "()=>'gone/boot.wasm'});"
        "scene.createDefaultEnvironment("
        "{environmentTexture:'gone/env.env'});"
        "new ex.FontSource('gone/font.ttf','F');"
        "new PDFUI({file:'gone/fox.pdf'});"
        "new DocsAPI.DocEditor('e',{editorConfig:"
        "{customization:{logo:{image:'gone/logo.png'}}}});"
        "Plotly.newPlot('d',[{geojson:'gone/plot.geojson'}]);"
        "entity.billboard={image:'gone/billboard.png'};"
        "new atlas.layer.ImageLayer("
        "{url:'gone/azure-layer.png'});"
        "AgCharts.create({background:"
        "{image:{url:'gone/ag.png'}}});"
        "new FullCalendar.Calendar(el,"
        "{resources:'gone/resources.json'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/video.mp4", "gone/font.json",
            "gone/tex.ktx2", "gone/normal.png",
            "gone/matcap.png", "gone/px.png",
            "gone/nx.png", "gone/icon.svg",
            "gone/sound.mp3", "gone/ik.jpg",
            "gone/ik.mp4", "gone/marker.patt",
            "gone/aframe.mp3", "gone/tex.png",
            "gone/map.json", "gone/marker.png",
            "gone/diagram.png", "gone/movie.mp4",
            "gone/poster.jpg", "gone/pin.png",
            "gone/g6.png", "gone/amap.png",
            "gone/go.png", "gone/pixi.mp3",
            "gone/bgm.mp3", "gone/doc.pdf",
            "gone/uv.json", "gone/tify.json",
            "gone/gif.worker.js", "gone/wave.dat",
            "gone/fusion.png", "gone/photo.jpg",
            "gone/webcam.swf", "gone/yt.mp4",
            "gone/vimeo.mp4", "gone/needle.glb",
            "gone/scene.ls", "gone/barcode.mp4",
            "gone/inst.js", "gone/quill.png",
            "gone/summer.jpg", "gone/up.jpg",
            "gone/queue.json", "gone/boot.wasm",
            "gone/env.env", "gone/font.ttf",
            "gone/fox.pdf", "gone/logo.png",
            "gone/plot.geojson", "gone/billboard.png",
            "gone/azure-layer.png", "gone/ag.png",
            "gone/resources.json"):
        assert expected in refs, expected


def test_round28_exclusions_stay_unjudged():
    js = (
        "useVideoTexture(video);"
        "useFont('font');"
        "useCubeTexture(['px','nx']);"
        "const a=<Svg src='icon' />;"
        "const b=<PositionalAudio url='sound' />;"
        "new Maps({layers:[{shapeDataPath:'map'}]});"
        "graph.node({img:'photo'});"
        "pic.source='photo';"
        "Sound.from('song');"
        "sound.add('bgm','song');"
        "NutrientViewer.load({document:'doc'});"
        "new Tify({manifestUrl:'manifest'});"
        "new GIF({workerScript:'worker'});"
        "exifr.parse('photo');"
        "player.loadVideo('video');"
        "quill.insertEmbed(0,'image','photo');"
        "d3.queue().defer(d3.json,'queue');"
        "entity.billboard={image:'photo'};"
        "new FeatureLayer({url:'gone/layer.json'});"
        "new Dropzone(el,{url:'gone/upload'});"
        "history.pushState({},'','gone/history.html');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
