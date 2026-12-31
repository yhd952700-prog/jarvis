"""fix62: named file loaders round 20.

FullCalendar eventSources array, dhtmlx vault.data.load,
jqGrid/flexigrid/bootstrapTable url, Perspective
worker.table, amCharts geodataSource.url assignment,
XlsxPopulate.fromFileAsync, PDFKit doc.font/image,
PptxGenJS addImage/addMedia/background/bkgd path,
Tone.Buffers values, Cesium SkyBox sources values,
TinyMCE content_css array and PluginManager.load second
arg, CKEditor contentsCss array, nicEditor iconsPath,
elRTE cssfiles array, wysihtml5 stylesheets array,
jHtmlArea css and KerasJS filepath all used to pass
silently. Name-only forms, directory forms, upload/API
endpoints and fetch relative targets stay unjudged.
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


def test_named_file_loaders_round20_are_collected():
    js = (
        "new FullCalendar.Calendar(el,{"
        "eventSources:['gone/a.json','gone/b.json']});"
        "vault.data.load('gone/files.json');"
        "$('#g').jqGrid({url:'gone/grid.json'});"
        "$('#f').flexigrid({url:'gone/flex.json'});"
        "$('#t').bootstrapTable({url:'gone/table.json'});"
        "worker.table('gone/data.arrow');"
        "chart.geodataSource.url='gone/map.json';"
        "XlsxPopulate.fromFileAsync('gone/book.xlsx');"
        "doc.font('gone/font.ttf');"
        "doc.image('gone/img.png');"
        "slide.addImage({path:'gone/slide.png'});"
        "slide.addMedia({type:'video',"
        "path:'gone/clip.mp4'});"
        "slide.background={path:'gone/bg.png'};"
        "pptx.defineSlideMaster({"
        "bkgd:{path:'gone/master.png'}});"
        "new Tone.Buffers({a:'gone/a.mp3',"
        "b:'gone/b.mp3'});"
        "new Cesium.SkyBox({sources:{"
        "positiveX:'gone/px.png',"
        "negativeX:'gone/nx.png'}});"
        "tinymce.init({content_css:"
        "['gone/a.css','gone/b.css']});"
        "tinymce.PluginManager.load('myplugin',"
        "'gone/plugin.js');"
        "CKEDITOR.replace('e',{contentsCss:"
        "['gone/c.css','gone/d.css']});"
        "new nicEditor({iconsPath:'gone/icons.gif'});"
        "$('#e').elrte({cssfiles:"
        "['gone/e.css','gone/f.css']});"
        "$('#w').wysihtml5({stylesheets:"
        "['gone/g.css','gone/h.css']});"
        "$('#j').htmlarea({css:'gone/j.css'});"
        "new KerasJS.Model({filepath:'gone/model.bin'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/a.json", "gone/b.json",
            "gone/files.json", "gone/grid.json",
            "gone/flex.json", "gone/table.json",
            "gone/data.arrow", "gone/map.json",
            "gone/book.xlsx", "gone/font.ttf",
            "gone/img.png", "gone/slide.png",
            "gone/clip.mp4", "gone/bg.png",
            "gone/master.png", "gone/a.mp3",
            "gone/b.mp3", "gone/px.png",
            "gone/nx.png", "gone/a.css",
            "gone/b.css", "gone/plugin.js",
            "gone/c.css", "gone/d.css",
            "gone/icons.gif", "gone/e.css",
            "gone/f.css", "gone/g.css",
            "gone/h.css", "gone/j.css",
            "gone/model.bin"):
        assert expected in refs, expected


def test_round20_exclusions_stay_unjudged():
    js = (
        "new FroalaEditor('#e',"
        "{imageUploadURL:'gone/up.php'});"
        "faceapi.nets.ssdMobilenetv1.loadFromUri("
        "'gone/models/');"
        "fetch('gone/api/data');"
        "new Quill('#e',{theme:'snow'});"
        "editor.setTheme('ace/theme/monokai');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
