"""fix43: named file loaders + manifest dict icons in guardrails.

ML/player/deck.gl/Babylon/Notification/content-index loaders,
jQuery .load fragments and Papa download parsing load local
files without src/href, so they used to pass silently; the
extension-manifest icons dict form, background.page and dict
default_icon forms were likewise unjudged.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_frontend_guardrails",
    ROOT / "scripts" / "check_frontend_guardrails.py")
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


def test_named_file_loaders_are_collected():
    js = (
        "JSZipUtils.getBinaryContent('gone.zip',cb);"
        "nsfwjs.load('gone/model.json');"
        "SC.Widget(el).load('gone/track');"
        "tmImage.load('gone/model.json','gone/metadata.json');"
        "$('#x').load('gone.html');"
        "jQuery('#x').load('gone.html #frag');"
        "Papa.parse('gone.csv',{download:true});"
        "speechCommands.create('BROWSER_FFT',undefined,"
        "'gone/model.json','gone/metadata.json');"
        "flowplayer(el,{clip:{src:'gone.mp4'}});"
        "new DPlayer({video:{url:'gone.mp4',pic:'gone.jpg'}});"
        "new Artplayer({url:'gone.mp4',poster:'gone.jpg'});"
        "new Plyr(el,{source:{sources:[{src:'gone.mp4'}],"
        "poster:'gone.jpg'}});"
        "new GeoJsonLayer({data:'gone.geojson'});"
        "new IconLayer({data:'gone.json',"
        "iconAtlas:'gone.png'});"
        "new BABYLON.Texture('gone.png',scene);"
        "new BABYLON.CubeTexture('gone.env',scene);"
        "new BABYLON.Sound('music','gone.mp3',scene);"
        "new BABYLON.VideoTexture('vid','gone.mp4',scene);"
        "new BABYLON.PhotoDome('dome','gone.jpg',{},scene);"
        "new Notification('t',{icon:'gone.png',"
        "badge:'gone2.png',image:'gone3.png'});"
        "registration.showNotification('t',{icon:'gone.png',"
        "badge:'gone2.png'});"
        "registration.index.add({id:'1',"
        "icons:[{src:'gone.png'}]});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone.zip", "gone/model.json", "gone/track",
            "gone/metadata.json", "gone.html", "gone.csv",
            "gone.mp4", "gone.jpg", "gone.geojson", "gone.json",
            "gone.png", "gone.env", "gone.mp3", "gone2.png",
            "gone3.png"):
        assert expected in refs, expected
    # Names are not files; bare .load words, non-download Papa
    # input, tile templates and directory loaders stay unjudged.
    assert "music" not in refs and "vid" not in refs
    assert "dome" not in refs and "BROWSER_FFT" not in refs
    assert GUARD._js_literal_refs("$('#x').load('gone');") == []
    assert GUARD._js_literal_refs(
        "Papa.parse('a,b');") == []
    assert GUARD._js_literal_refs(
        "new TileLayer({data:'tiles/{z}/{x}/{y}.png'});") == []
    assert GUARD._js_literal_refs(
        "faceapi.nets.x.loadFromUri('models');") == []
    assert GUARD._js_literal_refs(
        "const cfg={workerCount:4};") == []


def test_manifest_dict_forms_dangle(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    manifest = {
        "name": "x",
        "icons": {"16": "gone16.png", "48": "gone48.png"},
        "background": {"page": "gone-bg.html"},
        "sidebar_action": {
            "default_panel": "gone-panel.html",
            "default_icon": {"16": "gone-side.png"}},
        "file_browser_handlers": [{
            "default_icon": {"16": "gone-fb.png"}}],
        "shortcuts": [{
            "url": "gone-short.html",
            "icons": {"16": "gone-short.png"}}],
    }
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    (ui2 / "index.html").write_text(
        '<link rel="manifest" href="manifest.webmanifest">',
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone16.png", "gone48.png", "gone-bg.html",
                     "gone-side.png", "gone-fb.png",
                     "gone-short.png"):
        assert expected in joined, expected
    assert "无 icons" not in joined
