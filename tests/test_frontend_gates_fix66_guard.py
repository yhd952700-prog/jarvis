"""fix66: named file loaders round 24.

Photo Sphere Viewer panorama, krpano loadpano,
CesiumTerrainProvider url, Mol* structure loaders,
IGV fastaURL/indexURL/track url, xeokit plugin load
src, IFC setWasmPath, Pyodide indexURL, Vosk
createModel, MediaPipe FilesetResolver wasm dir,
JASSUB/SubtitlesOctopus subtitle/worker/wasm/fonts,
v86 bios/disk url, transformers env paths,
wasm-bindgen module_or_path, JBrowse *Location uri,
GaussianSplats3D/Spark splat path/url, MIDI
soundfontUrl, ion.sound path, MediaElement setSrc,
Galleria.loadTheme, blueimp Gallery href,
nanogallery2 src/srct, Highcharts pattern image,
tesseract langPath, sherpa-onnx modelConfig, Piper
voice, DWV loadURLs, Viewer url, cropper.replace,
video.js addRemoteTextTrack src, three decoder/
transcoder paths, NiiVue loadVolumes url, loadModel/
loadDxf/loadIfc, cornerstone loadAndCacheImage,
PIXI Sprite/Texture.from, CheerpX HttpDevice.create
and joint xlink:href all used to pass silently.
Name-only forms (incl. slash survey/space/model ids),
variable forms, directory forms, upload/API endpoints
and fetch relative targets stay unjudged.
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


def test_named_file_loaders_round24_are_collected():
    js = (
        "new Viewer({container:el,"
        "panorama:'gone/pano.jpg'});"
        "viewer.setPanorama('gone/pano2.jpg');"
        "krpano.call(\"loadpano('gone/tour.xml')\");"
        "new Cesium.CesiumTerrainProvider("
        "{url:'gone/terrain'});"
        "viewer.loadStructureFromUrl('gone/a.pdb','pdb');"
        "viewer.loadPdb('gone/b.pdb');"
        "viewer.loadEmdb('gone/c.map');"
        "igv.createBrowser(el,{reference:"
        "{fastaURL:'gone/a.fa',"
        "indexURL:'gone/a.fa.fai'},"
        "tracks:[{url:'gone/a.bam'}]});"
        "browser.loadTrack({url:'gone/b.bam',"
        "indexURL:'gone/b.bam.bai'});"
        "new XKTLoaderPlugin(viewer).load("
        "{id:'m',src:'gone/a.xkt'});"
        "viewer.IFC.setWasmPath('gone/wasm/');"
        "loadPyodide({indexURL:'gone/pyodide/'});"
        "await createModel('gone/model.tar.gz');"
        "FilesetResolver.forVisionTasks('gone/wasm');"
        "new JASSUB({video:v,subUrl:'gone/a.ass',"
        "workerUrl:'gone/worker.js',"
        "wasmUrl:'gone/a.wasm',"
        "fonts:['gone/a.ttf'],"
        "availableFonts:{a:'gone/b.ttf'}});"
        "new SubtitlesOctopus({video:v,"
        "subUrl:'gone/b.ass',"
        "workerUrl:'gone/worker2.js'});"
        "new V86({bios:{url:'gone/bios.bin'},"
        "hda:{url:'gone/disk.img'}});"
        "env.localModelPath='gone/models/';"
        "env.cacheDir='gone/cache/';"
        "await init({module_or_path:'gone/a_bg.wasm'});"
        "const c={adapter:{fastaLocation:"
        "{uri:'gone/a.fa'}}};"
        "viewer.addSplatScenes("
        "[{path:'gone/a.ksplat'}]);"
        "new SplatMesh({url:'gone/a.spz'});"
        "MIDI.loadPlugin({soundfontUrl:'gone/sf/',"
        "instrument:'piano'});"
        "ion.sound({sounds:[{name:'a'}],"
        "path:'gone/sounds/'});"
        "player.setSrc('gone/a.mp4');"
        "Galleria.loadTheme('gone/theme.js');"
        "blueimp.Gallery([{href:'gone/a.jpg'}]);"
        "jQuery(el).nanogallery2({items:"
        "[{src:'gone/b.jpg',srct:'gone/t.jpg'}]});"
        "const o={pattern:{image:'gone/a.png'}};"
        "createWorker('eng',1,{langPath:'gone/lang'});"
        "const s={modelConfig:{transducer:"
        "{encoder:'gone/enc.onnx',"
        "decoder:'gone/dec.onnx',"
        "joiner:'gone/join.onnx'},"
        "tokens:'gone/tokens.txt'}};"
        "PiperWeb.create({voice:'gone/a.onnx'});"
        "app.loadURLs(['gone/a.dcm','gone/b.dcm']);"
        "new Viewer(img,{url:'gone/big.jpg'});"
        "cropper.replace('gone/crop.jpg');"
        "player.addRemoteTextTrack("
        "{src:'gone/a.vtt'});"
        "dracoLoader.setDecoderPath('gone/draco/');"
        "ktx2Loader.setTranscoderPath('gone/basis/');"
        "niivue.loadVolumes([{url:'gone/a.nii.gz'}]);"
        "viewer.loadModel('gone/a.ifc');"
        "viewer.loadDxf('gone/a.dxf');"
        "cornerstone.loadAndCacheImage("
        "'wadouri:gone/a.dcm');"
        "Sprite.from('gone/sprite.png');"
        "Texture.from('gone/texture.png');"
        "await HttpDevice.create('gone/disk.ext2');"
        "cell.attr('image/xlink:href','gone/a.png');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/pano.jpg", "gone/pano2.jpg",
            "gone/tour.xml", "gone/terrain",
            "gone/a.pdb", "gone/b.pdb", "gone/c.map",
            "gone/a.fa", "gone/a.fa.fai", "gone/a.bam",
            "gone/b.bam", "gone/b.bam.bai",
            "gone/a.xkt", "gone/wasm/",
            "gone/pyodide/", "gone/model.tar.gz",
            "gone/wasm", "gone/a.ass",
            "gone/worker.js", "gone/a.wasm",
            "gone/a.ttf", "gone/b.ttf", "gone/b.ass",
            "gone/worker2.js", "gone/bios.bin",
            "gone/disk.img", "gone/models/",
            "gone/cache/", "gone/a_bg.wasm",
            "gone/a.ksplat", "gone/a.spz", "gone/sf/",
            "gone/sounds/", "gone/a.mp4",
            "gone/theme.js", "gone/a.jpg",
            "gone/b.jpg", "gone/t.jpg", "gone/a.png",
            "gone/lang", "gone/enc.onnx",
            "gone/dec.onnx", "gone/join.onnx",
            "gone/tokens.txt", "gone/a.onnx",
            "gone/a.dcm", "gone/b.dcm",
            "gone/big.jpg", "gone/crop.jpg",
            "gone/a.vtt", "gone/draco/", "gone/basis/",
            "gone/a.nii.gz", "gone/a.ifc",
            "gone/a.dxf", "wadouri:gone/a.dcm",
            "gone/sprite.png", "gone/texture.png",
            "gone/disk.ext2"):
        assert expected in refs, expected


def test_round24_exclusions_stay_unjudged():
    js = (
        "viewer.setPanorama('hero');"
        "krpano.call(\"loadscene('scene1')\");"
        "viewer.loadPdb(pdb);"
        "await createModel('model');"
        "FilesetResolver.forVisionTasks(wasmDir);"
        "new JASSUB({video:v,subUrl:'subs',"
        "fonts:['font']});"
        "env.localModelPath='models';"
        "await init({module_or_path:'wasm'});"
        "const c={adapter:{fastaLocation:{uri:'fa'}}};"
        "MIDI.loadPlugin({soundfontUrl:'soundfont',"
        "instrument:'piano'});"
        "ion.sound({sounds:[{name:'a'}],"
        "path:'sounds'});"
        "player.setSrc(src);"
        "Galleria.loadTheme('theme');"
        "blueimp.Gallery([{href:'photo'}]);"
        "const o={pattern:{image:'hero'}};"
        "createWorker('eng',1,{langPath:'lang'});"
        "PiperWeb.create({voice:'en_US-amy'});"
        "app.loadURLs(['image']);"
        "cropper.replace('photo');"
        "player.addRemoteTextTrack({src:'subs'});"
        "dracoLoader.setDecoderPath('draco');"
        "viewer.loadModel('model');"
        "Sprite.from('hero');"
        "aladin.setImageSurvey('P/DSS2/color');"
        "faceapi.nets.ssdMobilenetv1.loadFromUri("
        "'gone/models');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
