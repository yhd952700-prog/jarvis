"""fix46: named file loaders round 4 + suffix-gated load/open.

SheetJS/ExcelJS readFile, danfo/arquero table reads,
mammoth path, pdf.js getDocument, ml5/MediaPipe models,
TinyMCE/CKEditor config files, ffmpeg corePath, peaks
dataUri, hyparquet file, PGlite/sqlocal/AsyncDuckDB,
pyodide loadPackage, FairyGUI UIPackage, Pizzicato/Wad,
Excalibur ImageSource/Sound, kaboom remaining load*
name+file forms, and generic .load/.open of splinecode/
riv/lottie/glb/gltf/fbx/usdz/epub/pdf files all used to
pass silently. Directory/name forms (UIPackage base path,
ml5 model name, loadPackage package name, TinyMCE
skin_url) stay unjudged; kaboom loadShader three-literal
form's first literal is a name, not a file.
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


def test_named_file_loaders_round4_are_collected():
    js = (
        "XLSX.readFile('gone/book.xlsx');"
        "workbook.xlsx.readFile('gone/excel.xlsx');"
        "dfd.readExcel('gone/danfo.xlsx');"
        "dfd.readCSV('gone/danfo.csv');"
        "arquero.loadCSV('gone/aq.csv');"
        "aq.loadJSON('gone/aq.json');"
        "aq.loadParquet('gone/aq.parquet');"
        "reader.readParquet('gone/r.parquet');"
        "arrow.tableFromIPC('gone/data.arrow');"
        "duckdb.instantiate('gone/duck.wasm');"
        "new Pizzicato.Sound('gone/pizz.mp3');"
        "new ImageSource('gone/hero.png');"
        "loadBitmapFont('f','gone/font.fnt');"
        "loadAseprite('a','gone/a.png','gone/a.json');"
        "loadSpriteAtlas('s','gone/s.png','gone/s.json');"
        "loadPedit('p','gone/p.pedit');"
        "loadMusic('m','gone/music.mp3');"
        "loadBean('b','gone/bean.png');"
        "loadShader('sh','gone/sh.vert','gone/sh.frag');"
        "posenet.load({modelUrl:'gone/pose/model.json'});"
        "FaceLandmarker.createFromOptions(v,"
        "{baseOptions:{modelAssetPath:'gone/face.task'}});"
        "tinymce.init({content_css:'gone/editor.css',"
        "language_url:'gone/zh.js',icons_url:'gone/icons.js'});"
        "CKEDITOR.replace('x',{customConfig:'gone/ck.js',"
        "contentsCss:'gone/ck.css'});"
        "createFFmpeg({corePath:'gone/core.js'});"
        "app.load('gone/scene.splinecode');"
        "player.load('gone/anim.riv');"
        "player.load('gone/anim.lottie');"
        "app.load('gone/model.glb');"
        "app.load('gone/model.gltf');"
        "app.load('gone/model.fbx');"
        "app.load('gone/model.usdz');"
        "foliate.open('gone/book.epub');"
        "viewer.open('gone/doc.pdf');"
        "mammoth.convertToHtml({path:'gone/doc.docx'});"
        "new Wad({source:'gone/wad.mp3'});"
        "peaks.init({dataUri:{arraybuffer:'gone/wave.dat',"
        "json:'gone/wave.json'}});"
        "parquetRead({file:'gone/hy.parquet'});"
        "getDocument({url:'gone/pdfjs.pdf'});"
        "getDocument('gone/bare.pdf');"
        "new PGlite('gone/db.tar.gz');"
        "sqlocal('gone/db.sqlite3');"
        "new Sound('gone/jump.wav');"
        "UIPackage.loadPackage('gone/ui.fui');"
        "ml5.imageClassifier('gone/model/model.json',cb);"
        "pyodide.loadPackage('gone/pkg.whl');"
        "new AsyncDuckDB(worker,'gone/async.wasm');"
        "env.wasm.wasmPaths={mjs:'gone/ort.mjs',"
        "wasm:'gone/ort.wasm'};"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/book.xlsx", "gone/excel.xlsx",
            "gone/danfo.xlsx", "gone/danfo.csv", "gone/aq.csv",
            "gone/aq.json", "gone/aq.parquet", "gone/r.parquet",
            "gone/data.arrow", "gone/duck.wasm",
            "gone/pizz.mp3", "gone/hero.png", "gone/font.fnt",
            "gone/a.png", "gone/a.json", "gone/s.png",
            "gone/s.json", "gone/p.pedit", "gone/music.mp3",
            "gone/bean.png", "gone/sh.vert", "gone/sh.frag",
            "gone/pose/model.json", "gone/face.task",
            "gone/editor.css", "gone/zh.js", "gone/icons.js",
            "gone/ck.js", "gone/ck.css", "gone/core.js",
            "gone/scene.splinecode", "gone/anim.riv",
            "gone/anim.lottie", "gone/model.glb",
            "gone/model.gltf", "gone/model.fbx",
            "gone/model.usdz", "gone/book.epub",
            "gone/doc.pdf", "gone/doc.docx", "gone/wad.mp3",
            "gone/wave.dat", "gone/wave.json",
            "gone/hy.parquet", "gone/pdfjs.pdf",
            "gone/bare.pdf", "gone/db.tar.gz",
            "gone/db.sqlite3", "gone/jump.wav", "gone/ui.fui",
            "gone/model/model.json", "gone/pkg.whl",
            "gone/async.wasm", "gone/ort.mjs",
            "gone/ort.wasm"):
        assert expected in refs, expected
    # Resource names / directory forms stay unjudged.
    for name in ("f", "a", "s", "p", "m", "b", "sh"):
        assert name not in refs, name
    assert GUARD._js_literal_refs(
        "ml5.imageClassifier('MobileNet',cb);") == []
    assert GUARD._js_literal_refs(
        "pyodide.loadPackage('numpy');") == []
    assert GUARD._js_literal_refs(
        "UIPackage.loadPackage('gone/ui');") == []
    assert GUARD._js_literal_refs(
        "tinymce.init({skin_url:'gone/skin'});") == []
    assert GUARD._js_literal_refs(
        "app.load('gone/page.html');") == []
    assert GUARD._js_literal_refs(
        "new Sound('click');") == []
    assert GUARD._js_literal_refs(
        "loadShader('gone/p5.vert','gone/p5.frag');") == [
        "gone/p5.vert", "gone/p5.frag"]


def test_suffix_load_dangles(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<script>app.load('gone/scene.splinecode');"
        "XLSX.readFile('gone/book.xlsx');</script>",
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in ("gone/scene.splinecode",
                     "gone/book.xlsx"):
        assert expected in joined, expected
