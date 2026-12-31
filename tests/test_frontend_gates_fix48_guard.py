"""fix48: named file loaders round 6.

TFLite models, dash.js attachSource manifests, shp shape
archives, Observable FileAttachment, MiniSearch indexes,
Tone Midi fromUrl, map addImage second argument, player
src media-suffix form, ffmpeg classWorkerURL, Highcharts
plotBackgroundImage, DataTables ajax string / Tabulator
ajaxURL, Bloodhound prefetch string, Plotly images
source, ECharts graphic style image, PhotoSwipe
dataSource / Fancybox show src, Cesium billboard image,
Quagga inputStream src, and score/model suffixes via
generic .load/.open all used to pass silently. Generic
.import, SignaturePad fromDataURL data-url form and
transformer model names stay unjudged.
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


def test_named_file_loaders_round6_are_collected():
    js = (
        "tflite.loadTFLiteModel('gone/model.tflite');"
        "dashPlayer.attachSource('gone/manifest.mpd');"
        "shp('gone/shape.zip');"
        "FileAttachment('gone/obs.csv');"
        "MiniSearch.loadJSON('gone/index.json');"
        "Tone.Midi.fromUrl('gone/song.mid');"
        "map.addImage('pin','gone/pin.png');"
        "player.src('gone/movie.mp4');"
        "ffmpeg.load({classWorkerURL:'gone/worker.js'});"
        "Highcharts.chart('c',{chart:{"
        "plotBackgroundImage:'gone/plotbg.png'}});"
        "$('#t').DataTable({ajax:'gone/table.json'});"
        "new Tabulator('#t',{ajaxURL:'gone/tab.json'});"
        "new Bloodhound({prefetch:'gone/data.json'});"
        "Plotly.newPlot('d',[],{images:[{"
        "source:'gone/logo.png'}]});"
        "chart.setOption({graphic:{elements:[{style:{"
        "image:'gone/bg.png'}}]}});"
        "PhotoSwipeLightbox({dataSource:[{"
        "src:'gone/photo.jpg'}]});"
        "Fancybox.show([{src:'gone/fancy.jpg',"
        "caption:'cap'}]);"
        "viewer.entities.add({billboard:{"
        "image:'gone/billboard.png'}});"
        "Quagga.init({inputStream:{"
        "src:'gone/barcode.jpg'}});"
        "osmd.load('gone/score.musicxml');"
        "api.load('gone/score.gp');"
        "loader.load('gone/model.onnx');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/model.tflite", "gone/manifest.mpd",
            "gone/shape.zip", "gone/obs.csv",
            "gone/index.json", "gone/song.mid",
            "gone/pin.png", "gone/movie.mp4",
            "gone/worker.js", "gone/plotbg.png",
            "gone/table.json", "gone/tab.json",
            "gone/data.json", "gone/logo.png",
            "gone/bg.png", "gone/photo.jpg",
            "gone/fancy.jpg", "gone/billboard.png",
            "gone/barcode.jpg", "gone/score.musicxml",
            "gone/score.gp", "gone/model.onnx"):
        assert expected in refs, expected
    # Names / data-url forms stay unjudged.
    for name in ("pin", "cap"):
        assert name not in refs, name
    assert GUARD._js_literal_refs(
        "flexIndex.import('gone/flex.json');") == []
    assert GUARD._js_literal_refs(
        "pad.fromDataURL('data:image/png;base64,AAA');"
    ) == []
    assert GUARD._js_literal_refs(
        "player.src('route-name');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>dashPlayer.attachSource('gone/m.mpd');"
        "map.addImage('pin','gone/pin.png');"
        "osmd.load('gone/score.musicxml');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/m.mpd", "gone/pin.png",
                     "gone/score.musicxml"):
        assert expected in joined, expected
