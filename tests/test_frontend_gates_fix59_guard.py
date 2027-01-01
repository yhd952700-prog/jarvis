"""fix59: named file loaders round 17.

Pixi Assets.backgroundLoad/backgroundLoadBundle single
and array forms, yepnope single and array forms,
lowercase basket.require url objects, steal single
string, maplibre setSprite base path, video.js poster
method, SQLocal constructor and databasePath,
MathJax.loader.load assignment array, Plotly react/
newPlot image source, DotLottiePlayer src, model-viewer
environmentImage/skyboxImage property assignments,
Babylon CreateGroundFromHeightMap second argument,
Cesium billboard.image assignment, DataTables ajax
object url, Bloodhound remote object url, Impact
ig.music.add and xeokit loadBCF all used to pass
silently. Name-only forms, tile/glyph templates,
decoder/skin/theme/languages directory forms and fetch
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


def test_named_file_loaders_round17_are_collected():
    js = (
        "Assets.backgroundLoad('gone/a.png');"
        "Assets.backgroundLoadBundle('gone/bundle.json');"
        "Assets.backgroundLoad(['gone/b.png','gone/c.png']);"
        "yepnope('gone/a.js');"
        "yepnope(['gone/b.js','gone/b.css']);"
        "basket.require({url:'gone/c.js'});"
        "steal('gone/d.js');"
        "map.setSprite('gone/sprite');"
        "player.poster('gone/p.jpg');"
        "new SQLocal('gone/a.sqlite');"
        "new SQLocal({databasePath:'gone/b.sqlite'});"
        "MathJax.loader.load=['gone/math.js'];"
        "Plotly.react('d',[{type:'image',"
        "source:'gone/i.png'}]);"
        "new DotLottiePlayer({src:'gone/a.lottie'});"
        "mv.environmentImage='gone/e.hdr';"
        "mv.skyboxImage='gone/s.hdr';"
        "BABYLON.MeshBuilder.CreateGroundFromHeightMap("
        "'g','gone/h.png',{});"
        "billboard.image='gone/b.png';"
        "$('#t').DataTable({ajax:{url:'gone/d.json'}});"
        "new Bloodhound({remote:{url:'gone/r.json'}});"
        "ig.music.add('gone/a.ogg');"
        "viewer.loadBCF('gone/a.bcf');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.png", "gone/bundle.json", "gone/b.png",
            "gone/c.png", "gone/a.js", "gone/b.js",
            "gone/b.css", "gone/c.js", "gone/d.js",
            "gone/sprite", "gone/p.jpg", "gone/a.sqlite",
            "gone/b.sqlite", "gone/math.js", "gone/i.png",
            "gone/a.lottie", "gone/e.hdr", "gone/s.hdr",
            "gone/h.png", "gone/b.png", "gone/d.json",
            "gone/r.json", "gone/a.ogg", "gone/a.bcf"):
        assert expected in refs, expected
    # Name-only, template, directory and API forms stay
    # unjudged.
    assert GUARD._js_literal_refs(
        "yepnope('script');") == []
    assert GUARD._js_literal_refs(
        "new SQLocal('db');") == []
    assert GUARD._js_literal_refs(
        "map.setGlyphs('gone/{fontstack}/{range}.pbf');"
        ) == []
    # Decoder directory paths are collected since fix60/61/66
    # (three-style setDecoderPath); the fix59 unjudged spelling
    # contradicted those later rounds on the identical input.
    assert GUARD._js_literal_refs(
        "draco.setDecoderPath('gone/draco/');") == ["gone/draco/"]
    assert GUARD._js_literal_refs(
        "tinymce.init({skin_url:'gone/skins'});") == []
    assert GUARD._js_literal_refs(
        "fetch('gone/data.json');") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>Assets.backgroundLoad('gone/a.png');"
        "yepnope('gone/a.js');"
        "player.poster('gone/p.jpg');"
        "</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.png", "gone/a.js",
                     "gone/p.jpg"):
        assert expected in joined, expected
