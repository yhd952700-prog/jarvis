"""fix52: named file loaders round 10.

Google KmlLayer and ArcGIS PictureMarkerSymbol url,
xeokit loadXKT/loadIFC/loadGLTF/loadLAS src, AntV
ImageLayer/RasterLayer source, MapLibre addSource video
urls array, deck.gl GeoJson/Bitmap/Scenegraph/Terrain
Layer data and texture, WebTorrent add .torrent file
form, LazyLoad.js/css, Laya3D Sprite3D/Mesh/Shader3D/
Material/AnimationClip/Avatar load, Babylon
addTextFileTask/addSoundTask and Phaser load.shader
dual-arg, kaboom-prefixed load* dual/triple-arg,
CreateJS loadManifest and Bitmap, buzz.sound/Tone.Player/
Tone.Sampler, dash.js initialize manifest second arg,
bitmovin/Clappr/Vimeo/APlayer/DPlayer/Artplayer/
xgplayer/Aliplayer config forms, verovio loadData and
JZZ MIDI SMF file forms all used to pass silently.
Tile templates, magnet links, soundfont directories and
name/service forms stay unjudged.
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


def test_named_file_loaders_round10_are_collected():
    js = (
        "new google.maps.KmlLayer({url:'gone/x.kml'});"
        "new PictureMarkerSymbol({url:'gone/pin.png'});"
        "viewer.loadXKT({id:'x',src:'gone/x.xkt'});"
        "viewer.loadIFC({id:'x',src:'gone/x.ifc'});"
        "viewer.loadGLTF({id:'x',src:'gone/x.gltf'});"
        "viewer.loadLAS({id:'x',src:'gone/x.las'});"
        "new ImageLayer({source:'gone/img.png'});"
        "new RasterLayer({source:'gone/raster.tif'});"
        "map.addSource('s',{type:'video',"
        "urls:['gone/v.mp4','gone/v.webm'],"
        "coordinates:[]});"
        "new deck.GeoJsonLayer({data:'gone/x.geojson'});"
        "new BitmapLayer({image:'gone/x.png',bounds:[]});"
        "new ScenegraphLayer({scenegraph:'gone/x.glb'});"
        "new TerrainLayer({elevationData:'gone/dem.png',"
        "texture:'gone/tex.png'});"
        "client.add('gone/file.torrent');"
        "LazyLoad.js('gone/x.js');"
        "LazyLoad.css('gone/x.css');"
        "Laya.Sprite3D.load('gone/scene.lh');"
        "Mesh.load('gone/mesh.lm',cb);"
        "Shader3D.load('gone/shader.shader',cb);"
        "Material.load('gone/mat.lmat',cb);"
        "AnimationClip.load('gone/anim.lani',cb);"
        "Avatar.load('gone/avatar.lav',cb);"
        "assetsManager.addTextFileTask('t','gone/data.txt');"
        "assetsManager.addSoundTask('s','gone/s.mp3');"
        "this.load.shader('k','gone/x.frag');"
        "kaboom.loadSprite('k','gone/sprite.png');"
        "kaboom.loadSound('k','gone/sound.mp3');"
        "kaboom.loadFont('k','gone/font.ttf');"
        "kaboom.loadJSON('k','gone/data.json');"
        "kaboom.loadBitmapFont('k','gone/bfont.png',8,8);"
        "kaboom.loadMusic('k','gone/music.mp3');"
        "kaboom.loadBean('k','gone/bean.png');"
        "kaboom.loadAseprite('k','gone/ase.png',"
        "'gone/ase.json');"
        "kaboom.loadSpriteAtlas('k','gone/atlas.png',"
        "'gone/atlas.json');"
        "kaboom.loadShader('k','gone/vert.glsl',"
        "'gone/frag.glsl');"
        "queue.loadManifest('gone/manifest.json');"
        "queue.loadManifest([{src:'gone/queued.png',"
        "id:'q'}]);"
        "new createjs.Bitmap('gone/bitmap.png');"
        "buzz.sound('gone/buzz.mp3');"
        "new Tone.Player('gone/tone.mp3');"
        "new Tone.Sampler({urls:{C4:'gone/c4.mp3'}});"
        "new Tone.Sampler({D4:'gone/d4.wav'});"
        "dashjs.MediaPlayer().create().initialize("
        "v,'gone/v.mpd',true);"
        "bitmovin.player.Player.load({dash:'gone/b.mpd',"
        "hls:'gone/b.m3u8',poster:'gone/b.jpg'});"
        "clappr.Player({source:'gone/c.mp4',"
        "poster:'gone/c.jpg'});"
        "new Vimeo.Player('v',{url:'gone/vimeo.mp4'});"
        "new APlayer({audio:[{url:'gone/a.mp3',"
        "cover:'gone/a.jpg'}]});"
        "new DPlayer({video:{url:'gone/d.mp4',"
        "pic:'gone/d.jpg'}});"
        "new Artplayer({url:'gone/art.mp4',"
        "poster:'gone/art.jpg'});"
        "xgplayer.Player({url:'gone/xg.mp4',"
        "poster:'gone/xg.jpg'});"
        "new Aliplayer({source:'gone/ali.m3u8',"
        "cover:'gone/ali.jpg'});"
        "verovio.toolkit.loadData('gone/score.mei');"
        "JZZ.MIDI.SMF('gone/song.mid');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/x.kml", "gone/pin.png", "gone/x.xkt",
            "gone/x.ifc", "gone/x.gltf", "gone/x.las",
            "gone/img.png", "gone/raster.tif", "gone/v.mp4",
            "gone/v.webm", "gone/x.geojson", "gone/x.png",
            "gone/x.glb", "gone/dem.png", "gone/tex.png",
            "gone/file.torrent", "gone/x.js", "gone/x.css",
            "gone/scene.lh", "gone/mesh.lm",
            "gone/shader.shader", "gone/mat.lmat",
            "gone/anim.lani", "gone/avatar.lav",
            "gone/data.txt", "gone/s.mp3", "gone/x.frag",
            "gone/sprite.png", "gone/sound.mp3",
            "gone/font.ttf", "gone/data.json",
            "gone/bfont.png", "gone/music.mp3",
            "gone/bean.png", "gone/ase.png",
            "gone/ase.json", "gone/atlas.png",
            "gone/atlas.json", "gone/vert.glsl",
            "gone/frag.glsl", "gone/manifest.json",
            "gone/queued.png", "gone/bitmap.png",
            "gone/buzz.mp3", "gone/tone.mp3", "gone/c4.mp3",
            "gone/d4.wav", "gone/v.mpd", "gone/b.mpd",
            "gone/b.m3u8", "gone/b.jpg", "gone/c.mp4",
            "gone/c.jpg", "gone/vimeo.mp4", "gone/a.mp3",
            "gone/a.jpg", "gone/d.mp4", "gone/d.jpg",
            "gone/art.mp4", "gone/art.jpg", "gone/xg.mp4",
            "gone/xg.jpg", "gone/ali.m3u8", "gone/ali.jpg",
            "gone/score.mei", "gone/song.mid"):
        assert expected in refs, expected
    # Tile templates / magnet / directory / name forms
    # stay unjudged.
    assert GUARD._js_literal_refs(
        "map.addSource('s',{type:'raster',"
        "tiles:['gone/{z}/{x}/{y}.png']});") == []
    assert GUARD._js_literal_refs(
        "new TileLayer({data:'gone/{z}/{x}/{y}.png'});"
    ) == []
    assert GUARD._js_literal_refs(
        "client.add('magnet:?xt=urn:btih:abc');") == []
    assert GUARD._js_literal_refs(
        "MIDI.loadPlugin({soundfontUrl:'gone/soundfont/',"
        "instrument:'piano'});") == ["gone/soundfont/"]
    assert GUARD._js_literal_refs(
        "cc.resources.load('gone/tex',Texture2D,cb);"
    ) == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>new google.maps.KmlLayer("
        "{url:'gone/x.kml'});"
        "kaboom.loadSprite('k','gone/sprite.png');"
        "LazyLoad.js('gone/x.js');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/x.kml", "gone/sprite.png",
                     "gone/x.js"):
        assert expected in joined, expected
