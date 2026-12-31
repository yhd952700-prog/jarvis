"""fix45: named file loaders round 3 + scene attrs.

wavesurfer/fabric/Konva/Pixi Texture.from/d3/Vosk/ZXing/TUI/
Snap/Jimp/cocos/Laya/RES/buzz/AV/Tone Buffer/MathJax/Impact/
map loadImage+addSource/three Loader.load/kaboom name+file/
OpenSeadragon/Unity config/soundManager/melon/xgplayer/
Aliplayer/jwplayer image load local files without src/href,
and mindar/arjs scene attributes name files in markup; all
used to pass silently. Kaboom's first literal is a resource
name, not a file (p5 two-literal form likewise).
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


def test_named_file_loaders_round3_are_collected():
    js = (
        "wavesurfer.load('gone/w.mp3');"
        "fabric.Image.fromURL('gone/f.png',cb);"
        "fabric.loadSVGFromURL('gone/s.svg',cb);"
        "Konva.Image.fromURL('gone/k.png',cb);"
        "PIXI.Texture.from('gone/t.png');"
        "PIXI.Sprite.from('gone/sp.png');"
        "d3.json('gone/d.json');d3.csv('gone/d.csv');"
        "d3.text('gone/d.txt');d3.xml('gone/d.xml');"
        "d3.image('gone/d.png');"
        "Vosk.createModel('gone/model.tar.gz');"
        "reader.decodeFromImageUrl('gone/bar.png');"
        "editor.loadImageFromURL('gone/tui.png','x');"
        "Snap.load('gone/snap.svg',cb);"
        "Jimp.read('gone/j.png');"
        "cc.assetManager.loadBundle('gone/bundle',cb);"
        "Laya.loader.load('gone/laya.json');"
        "RES.loadConfig('gone/default.res.json','gone/');"
        "new buzz.sound('gone/buzz.mp3');"
        "AV.Player.fromURL('gone/av.mp3');"
        "Tone.Buffer.fromUrl('gone/b.mp3');"
        "MathJax.loader.load('gone/mathjax.js');"
        "new ig.Image('gone/impact.png');"
        "map.loadImage('gone/marker.png',cb);"
        "map.addSource('s',{type:'geojson',"
        "data:'gone/data.geojson'});"
        "gltfLoader.load('gone/model.glb',cb);"
        "loadSprite('hero','gone/kab.png');"
        "loadSound('beep','gone/kab.mp3');"
        "loadFont('main','gone/font.ttf');"
        "loadJSON('lvl','gone/level.json');"
        "OpenSeadragon({tileSources:'gone/image.dzi'});"
        "OpenSeadragon({tileSources:['gone/a.dzi',"
        "'gone/b.dzi']});"
        "viewer.open('gone/two.dzi');"
        "createUnityInstance(c,{dataUrl:'gone/game.data',"
        "frameworkUrl:'gone/fw.js',codeUrl:'gone/code.wasm'});"
        "new Engine({executable:'gone/game',"
        "mainPack:'gone/game.pck'});"
        "soundManager.createSound({url:'gone/sm.mp3'});"
        "me.loader.load({name:'x',type:'image',"
        "src:'gone/melon.png'});"
        "new Player({url:'gone/xg.mp4'});"
        "new Aliplayer({source:'gone/ali.mp4'});"
        "jwplayer('x').setup({file:'gone/jw.mp4',"
        "image:'gone/jw.jpg'});"
        "Mirador.viewer({windows:["
        "{manifestId:'gone/manifest.json'}]});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/w.mp3", "gone/f.png", "gone/s.svg",
            "gone/k.png", "gone/t.png", "gone/sp.png",
            "gone/d.json", "gone/d.csv", "gone/d.txt",
            "gone/d.xml", "gone/d.png", "gone/model.tar.gz",
            "gone/bar.png", "gone/tui.png", "gone/snap.svg",
            "gone/j.png", "gone/bundle", "gone/laya.json",
            "gone/default.res.json", "gone/buzz.mp3",
            "gone/av.mp3", "gone/b.mp3", "gone/mathjax.js",
            "gone/impact.png", "gone/marker.png",
            "gone/data.geojson", "gone/model.glb",
            "gone/kab.png", "gone/kab.mp3", "gone/font.ttf",
            "gone/level.json", "gone/image.dzi", "gone/a.dzi",
            "gone/b.dzi", "gone/two.dzi", "gone/game.data",
            "gone/fw.js", "gone/code.wasm", "gone/game.pck",
            "gone/sm.mp3", "gone/melon.png", "gone/xg.mp4",
            "gone/ali.mp4", "gone/jw.mp4", "gone/jw.jpg",
            "gone/manifest.json"):
        assert expected in refs, expected
    # Resource names / directory forms stay unjudged.
    for name in ("hero", "beep", "main", "lvl"):
        assert name not in refs, name
    assert "gone/game" in refs  # fix65 executable collected
    assert GUARD._js_literal_refs(
        "viewer.open('gone/page.html');") == []
    assert GUARD._js_literal_refs(
        "loadSound('gone/p5.mp3',cb);") == ["gone/p5.mp3"]


def test_scene_file_attrs_dangle(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<a-scene mindar-image='imageTargetSrc: "
        "gone/targets.mind' arjs='sourceType: video; "
        "sourceUrl: gone/cam.mp4; cameraParametersUrl: "
        "gone/camera.dat'></a-scene>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/targets.mind", "gone/cam.mp4",
                     "gone/camera.dat"):
        assert expected in joined, expected
