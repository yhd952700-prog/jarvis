"""fix44: named file loaders round 2 + custom element attrs.

Tesseract/ePub/Ruffle/p5/three loadAsync/Babylon asset tasks/
Pixi Assets/CreateJS Sound/Spine/PlayCanvas/js-dos/CheerpJ/
micropip/DuckDB/locateFile/Reveal/DotLottie/Webamp/Bitmovin/
Amplitude load local files without src/href, and model-viewer
environment-image/skybox-image plus spline-viewer url are file
attributes; all used to pass silently.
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


def test_named_file_loaders_round2_are_collected():
    js = (
        "Tesseract.recognize('gone.png','eng');"
        "Tesseract.createWorker('eng',1,"
        "{workerPath:'gone/worker.js'});"
        "ePub('gone/novel.epub');"
        "new Book('gone/other.epub');"
        "player.load('gone/game.swf');"
        "player.load({url:'gone/two.swf'});"
        "loadImage('gone/cat.png');"
        "loadSound('gone/beep.mp3');"
        "loadShader('gone/a.vert','gone/b.frag');"
        "new GLTFLoader().loadAsync('gone/ship.glb');"
        "texLoader.loadAsync('gone/wood.png');"
        "am.addTextureTask('t','gone/tex.png');"
        "am.addBinaryFileTask('t','gone/blob.bin');"
        "am.addMeshTask('t','','gone/scenes/','level.babylon');"
        "Assets.add({alias:'hero',src:'gone/hero.png'});"
        "Assets.addBundle('b',{villain:'gone/villain.png'});"
        "createjs.Sound.registerSound('gone/beep2.mp3','beep');"
        "createjs.Sound.registerSounds("
        "[{src:'gone/a.mp3',id:'a'}]);"
        "new spine.SpinePlayer(el,{skeleton:'gone/hero.json',"
        "atlas:'gone/hero.atlas'});"
        "app.assets.loadFromUrl('gone/car.glb','container');"
        "Dos(el).run('gone/doom.jsdos');"
        "cheerpjRunJar('/gone/tool.jar');"
        "cheerpjRunMain('Main','/gone/other.jar');"
        "micropip.install('gone/pkg-1.0-py3-none-any.whl');"
        "duckdb.selectBundle({mvp:{mainModule:'gone/db.wasm',"
        "mainWorker:'gone/worker.js',"
        "pthreadWorker:'gone/pthread.js'}});"
        "ffmpeg.load({coreURL:'gone/core.js',"
        "wasmURL:'gone/core.wasm',workerURL:'gone/ff.js'});"
        "initSqlJs({locateFile:()=>'gone/sql-wasm.wasm'});"
        "Reveal.initialize({dependencies:["
        "{src:'gone/notes.js'}]});"
        "new DotLottie({canvas:c,src:'gone/intro.lottie'});"
        "new Webamp({initialTracks:[{url:'gone/song.mp3'}]});"
        "player.load({source:{dash:'gone/manifest.mpd',"
        "hls:'gone/playlist.m3u8',poster:'gone/poster.jpg'}});"
        "Amplitude.init({songs:[{url:'gone/track.mp3',"
        "cover_art_url:'gone/cover.jpg'}]});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone.png", "gone/worker.js", "gone/novel.epub",
            "gone/other.epub", "gone/game.swf", "gone/two.swf",
            "gone/cat.png", "gone/beep.mp3", "gone/a.vert",
            "gone/b.frag", "gone/ship.glb", "gone/wood.png",
            "gone/tex.png", "gone/blob.bin",
            "gone/scenes/level.babylon", "gone/hero.png",
            "gone/villain.png", "gone/beep2.mp3", "gone/a.mp3",
            "gone/hero.json", "gone/hero.atlas", "gone/car.glb",
            "gone/doom.jsdos", "/gone/tool.jar",
            "/gone/other.jar", "gone/pkg-1.0-py3-none-any.whl",
            "gone/db.wasm", "gone/worker.js", "gone/pthread.js",
            "gone/core.js", "gone/core.wasm", "gone/ff.js",
            "gone/sql-wasm.wasm", "gone/notes.js",
            "gone/intro.lottie", "gone/song.mp3",
            "gone/manifest.mpd", "gone/playlist.m3u8",
            "gone/poster.jpg", "gone/track.mp3",
            "gone/cover.jpg"):
        assert expected in refs, expected
    # Names/packages/directory forms stay unjudged.
    assert "Main" not in refs and "hero" not in refs
    assert GUARD._js_literal_refs(
        "micropip.install('numpy');") == []
    assert GUARD._js_literal_refs(
        "new Book('gone/title');") == []
    assert GUARD._js_literal_refs(
        "player.load('gone/movie.mp4');") == ["gone/movie.mp4"]
    assert GUARD._js_literal_refs(
        "MIDI.loadPlugin({soundfontUrl:'soundfonts/'});") == ["soundfonts/"]
    assert GUARD._js_literal_refs(
        "pipeline('sentiment-analysis','models/local');") == []


def test_custom_element_file_attrs_dangle(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<model-viewer src='ok.glb' "
        "environment-image='gone/studio.hdr' "
        "skybox-image='gone/sky.jpg'></model-viewer>"
        "<spline-viewer url='gone/scene.splinecode'>"
        "</spline-viewer>",
        encoding="utf-8")
    (ui2 / "ok.glb").write_bytes(b"x")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/studio.hdr", "gone/sky.jpg",
                     "gone/scene.splinecode"):
        assert expected in joined, expected
