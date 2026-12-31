"""fix53: named file loaders round 11.

Babylon addEquiRectangularCubeTextureTask dual-arg,
Tools.LoadFile/LoadImage and Async forms,
CubeTexture.CreateFromPrefilteredData,
SceneLoader.LoadAssetContainer/ImportAnimations
root+file forms, Excalibur ex.ImageSource/ex.Sound
prefixed forms, AntV L7 layer .source file forms,
OpenLayers GeoTIFF sources/overviews url, CreateJS
loadFiles array src, MediaElementPlayer/OGVPlayer
src/poster config, gifler/APNG.parseURL, peaks
setSource mediaUrl, Highcharts.getJSON, p5 loadTable
first-arg file and vegaEmbed spec data.url all used
to pass silently. Service urls, directory forms,
generic .source, tile templates and blob/object
forms stay unjudged.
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


def test_named_file_loaders_round11_are_collected():
    js = (
        "am.addEquiRectangularCubeTextureTask("
        "'t','gone/eq.jpg',512);"
        "BABYLON.Tools.LoadFile('gone/data.json',cb);"
        "BABYLON.Tools.LoadImage('gone/img.png',cb);"
        "BABYLON.Tools.LoadFileAsync('gone/data2.json');"
        "BABYLON.Tools.LoadImageAsync('gone/img2.png');"
        "BABYLON.CubeTexture.CreateFromPrefilteredData("
        "'gone/cube.env',scene);"
        "BABYLON.SceneLoader.LoadAssetContainer("
        "'gone/','model.glb',scene);"
        "BABYLON.SceneLoader.LoadAssetContainerAsync("
        "'gone/','model2.glb',scene);"
        "BABYLON.SceneLoader.ImportAnimations("
        "'gone/','anim.gltf',scene);"
        "BABYLON.SceneLoader.ImportAnimationsAsync("
        "'gone/','anim2.gltf',scene);"
        "new ex.ImageSource('gone/ex.png');"
        "new ex.Sound('gone/ex.mp3');"
        "new PointLayer().source('gone/pts.json');"
        "new LineLayer().source('gone/line.geojson');"
        "new PolygonLayer().source('gone/poly.geojson');"
        "new HeatmapLayer().source('gone/heat.csv');"
        "new WindLayer().source('gone/wind.json');"
        "new CityBuildingLayer().source("
        "'gone/buildings.geojson');"
        "new GeoTIFF({sources:[{url:'gone/dem.tif',"
        "overviews:[{url:'gone/dem-ov.tif'}]}]});"
        "queue.loadFiles([{src:'gone/a.png',id:'a'},"
        "{src:'gone/b.mp3',id:'b'}]);"
        "new MediaElementPlayer('p',"
        "{src:'gone/me.mp4',poster:'gone/me.jpg'});"
        "new OGVPlayer({src:'gone/ogv.ogv',"
        "poster:'gone/ogv.jpg'});"
        "gifler('gone/anim.gif').animate(el);"
        "APNG.parseURL('gone/anim.png').then(cb);"
        "peaks.setSource({mediaUrl:'gone/peaks.mp3'});"
        "Highcharts.getJSON('gone/chart.json',cb);"
        "loadTable('gone/table.csv','csv','header');"
        "loadTable('gone/table.tsv','tsv');"
        "vegaEmbed('#c',{data:{url:'gone/vega.csv'}});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/eq.jpg", "gone/data.json", "gone/img.png",
            "gone/data2.json", "gone/img2.png",
            "gone/cube.env", "gone/model.glb",
            "gone/model2.glb", "gone/anim.gltf",
            "gone/anim2.gltf", "gone/ex.png", "gone/ex.mp3",
            "gone/pts.json", "gone/line.geojson",
            "gone/poly.geojson", "gone/heat.csv",
            "gone/wind.json", "gone/buildings.geojson",
            "gone/dem.tif", "gone/dem-ov.tif", "gone/a.png",
            "gone/b.mp3", "gone/me.mp4", "gone/me.jpg",
            "gone/ogv.ogv", "gone/ogv.jpg", "gone/anim.gif",
            "gone/anim.png", "gone/peaks.mp3",
            "gone/chart.json", "gone/table.csv",
            "gone/table.tsv", "gone/vega.csv"):
        assert expected in refs, expected
    # Service / directory / generic / template / blob
    # forms stay unjudged.
    assert GUARD._js_literal_refs(
        "new SceneLayer({url:'gone/scene'});") == []
    assert GUARD._js_literal_refs(
        "ion.sound({sounds:[{name:'bell'}],"
        "path:'gone/sounds/'});") == ["gone/sounds/"]
    assert GUARD._js_literal_refs(
        "thing.source('gone/data.json');") == []
    assert GUARD._js_literal_refs(
        "new TileLayer().source("
        "'gone/{z}/{x}/{y}.png');") == []
    assert GUARD._js_literal_refs(
        "ws.loadBlob(blob);") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>BABYLON.Tools.LoadFile("
        "'gone/data.json',cb);"
        "new ex.ImageSource('gone/ex.png');"
        "gifler('gone/anim.gif');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/data.json", "gone/ex.png",
                     "gone/anim.gif"):
        assert expected in joined, expected
