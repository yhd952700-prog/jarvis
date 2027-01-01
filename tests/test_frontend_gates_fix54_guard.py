"""fix54: named file loaders round 12.

Bare Cesium DataSource.load and Model.fromGltf url,
Phaser multiatlas second file and spine/dragonbone
plugin loaders, Paper.js Raster/importSVG, Raphael/
Two/SVG.js image, lightGallery dynamicEl and GLightbox
elements, zip.js HttpReader, MIDIjs.play, A-Frame
gltf-model/obj-model/material url() forms, academic
citation/eprints/bepress/prism meta urls and
yandex-tableau-widget logo all used to pass silently.
abcjs score strings, sigma/graphology objects,
soundfont instrument names
and BlobReader objects stay unjudged.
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


def test_named_file_loaders_round12_are_collected():
    js = (
        "CzmlDataSource.load('gone/a.czml');"
        "GeoJsonDataSource.load('gone/a.geojson');"
        "KmlDataSource.load('gone/a.kml');"
        "GpxDataSource.load('gone/a.gpx');"
        "Model.fromGltfAsync({url:'gone/m.glb'});"
        "this.load.multiatlas('a','gone/a.png',"
        "'gone/a.json');"
        "this.load.spine('s','gone/s.json','gone/s.atlas');"
        "this.load.dragonbone('d','gone/d.png',"
        "'gone/d.json','gone/d_ske.json');"
        "new Raster({source:'gone/raster.png'});"
        "new Raster('gone/raster2.png');"
        "paper.project.importSVG('gone/a.svg');"
        "paper.image('gone/raphael.png',0,0,10,10);"
        "new Two.Texture('gone/two.png');"
        "draw.image('gone/svg.png');"
        "lightGallery(el,{dynamic:true,dynamicEl:["
        "{src:'gone/a.jpg',thumb:'gone/t.jpg'}]});"
        "GLightbox({elements:[{href:'gone/b.jpg'}]});"
        "new zip.ZipReader(new zip.HttpReader("
        "'gone/a.zip'));"
        "MIDIjs.play('gone/a.mid');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.czml", "gone/a.geojson", "gone/a.kml",
            "gone/a.gpx", "gone/m.glb", "gone/a.png",
            "gone/a.json", "gone/s.json", "gone/s.atlas",
            "gone/d.png", "gone/d.json", "gone/d_ske.json",
            "gone/raster.png", "gone/raster2.png",
            "gone/a.svg", "gone/raphael.png",
            "gone/two.png", "gone/svg.png", "gone/a.jpg",
            "gone/t.jpg", "gone/b.jpg", "gone/a.zip",
            "gone/a.mid"):
        assert expected in refs, expected
    html = (
        "<a-entity gltf-model='url(gone/m.glb)'></a-entity>"
        "<a-entity obj-model='obj: url(gone/m.obj); "
        "mtl: url(gone/m.mtl)'></a-entity>"
        "<a-entity material='src: url(gone/tex.jpg)'>"
        "</a-entity>"
        "<meta name='citation_pdf_url' "
        "content='gone/paper.pdf'>"
        "<meta name='citation_fulltext_html_url' "
        "content='gone/paper.html'>"
        "<meta name='eprints.document_url' "
        "content='gone/eprints.pdf'>"
        "<meta name='bepress_citation_pdf_url' "
        "content='gone/bepress.pdf'>"
        "<meta name='prism.url' content='gone/prism.html'>"
        "<meta name='yandex-tableau-widget' "
        "content='logo=gone/logo.png, color=#fff'>"
    )
    hrefs = [r[0] for r in GUARD._collect_html_refs(html)]
    for expected in (
            "gone/m.glb", "gone/m.obj", "gone/m.mtl",
            "gone/tex.jpg", "gone/paper.pdf",
            "gone/paper.html", "gone/eprints.pdf",
            "gone/bepress.pdf", "gone/prism.html",
            "gone/logo.png"):
        assert expected in hrefs, expected
    # Score strings / objects / names / directory forms
    # stay unjudged.
    assert GUARD._js_literal_refs(
        "ABCJS.renderAbc('p','gone/tune.abc');") == []
    assert GUARD._js_literal_refs(
        "graph.import('gone/g.gexf');") == []
    assert GUARD._js_literal_refs(
        "Soundfont.instrument(ctx,"
        "'acoustic_grand_piano');") == []
    # fix66 collects the ion.sound directory path (it must
    # exist); fix53/fix66 already pin this, fix54 was stale.
    assert GUARD._js_literal_refs(
        "ion.sound({sounds:[{name:'bell'}],"
        "path:'gone/sounds/'});") == ["gone/sounds/"]
    assert GUARD._js_literal_refs(
        "new zip.BlobReader(blob);") == []
    assert GUARD._js_literal_refs(
        "api.load('gone/data.json');") == []


def test_named_loader_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>CzmlDataSource.load('gone/a.czml');"
        "MIDIjs.play('gone/a.mid');</script>"
        "<a-entity gltf-model='url(gone/m.glb)'>"
        "</a-entity>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/a.czml", "gone/a.mid",
                     "gone/m.glb"):
        assert expected in joined, expected
