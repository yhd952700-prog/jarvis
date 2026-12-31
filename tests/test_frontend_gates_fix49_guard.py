"""fix49: named file loaders round 7.

GaussianSplats3D addSplatScene, Potree loadPointCloud,
TilesRenderer ctor, Redoc.init specs, am5.net.load,
AnyChart load/from JsonFile/XmlFile, sigma parsers,
dhtmlx scheduler/gantt.load, FusionCharts dataSource
string, FullCalendar events string, TcPlayer m3u8/flv,
ckplayer video, alphaTab file, WebFont custom urls
array, generic load/open array form and office-doc
suffixes, EmulatorJS EJS_gameUrl/EJS_biosUrl assignment,
rapi-doc spec-url / elements-api apiDescriptionUrl all
used to pass silently. Generic .load bare .json suffix
stays unjudged (backend API indistinguishable), ICE
urls arrays and EJS_pathtodata directory form stay
unjudged.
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


def test_named_file_loaders_round7_are_collected():
    js = (
        "viewer.addSplatScene('gone/scene.ksplat');"
        "Potree.loadPointCloud('gone/metadata.json','n',cb);"
        "new TilesRenderer('gone/tileset.json');"
        "Redoc.init('gone/openapi.json');"
        "am5.net.load('gone/data.json');"
        "anychart.data.loadJsonFile('gone/chart.json');"
        "anychart.fromXmlFile('gone/chart.xml');"
        "sigma.parsers.gexf('gone/graph.gexf');"
        "scheduler.load('gone/events.json');"
        "gantt.load('gone/tasks.json');"
        "new FusionCharts({dataSource:'gone/fusion.json'});"
        "new FullCalendar.Calendar(el,"
        "{events:'gone/cal.json'});"
        "new TcPlayer('id',{m3u8:'gone/live.m3u8'});"
        "new ckplayer({video:'gone/movie.mp4'});"
        "new alphaTab.AlphaTabApi(el,{file:'gone/score.gp'});"
        "WebFont.load({custom:{families:['F'],"
        "urls:['gone/fonts.css']}});"
        "cubeLoader.load(['gone/px.png','gone/nx.png']);"
        "loadjs.load(['gone/a.js','gone/b.css']);"
        "api.open('gone/doc.docx');"
        "api.load('gone/model.ifc');"
        "EJS_gameUrl='gone/game.nes';"
        "window.EJS_biosUrl='gone/bios.bin';"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/scene.ksplat", "gone/metadata.json",
            "gone/tileset.json", "gone/openapi.json",
            "gone/data.json", "gone/chart.json",
            "gone/chart.xml", "gone/graph.gexf",
            "gone/events.json", "gone/tasks.json",
            "gone/fusion.json", "gone/cal.json",
            "gone/live.m3u8", "gone/movie.mp4",
            "gone/score.gp", "gone/fonts.css",
            "gone/px.png", "gone/nx.png", "gone/a.js",
            "gone/b.css", "gone/doc.docx", "gone/model.ifc",
            "gone/game.nes", "gone/bios.bin"):
        assert expected in refs, expected
    # Names / API / directory forms stay unjudged.
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []
    assert GUARD._js_literal_refs(
        "new RTCPeerConnection({iceServers:"
        "[{urls:['stun:stun.example.com']}]});") == []
    assert GUARD._js_literal_refs(
        "EJS_pathtodata='gone/data/';") == []
    assert GUARD._js_literal_refs(
        "new FullCalendar.Calendar(el,"
        "{events:'route-name'});") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<rapi-doc spec-url='gone/openapi.json'></rapi-doc>"
        "<script>Redoc.init('gone/spec.json');"
        "scheduler.load('gone/events.json');"
        "EJS_gameUrl='gone/game.nes';</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/openapi.json", "gone/spec.json",
                     "gone/events.json", "gone/game.nes"):
        assert expected in joined, expected
