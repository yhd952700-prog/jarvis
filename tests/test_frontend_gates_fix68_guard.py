"""fix68: named file loaders round 26.

TomTom tt.Map style, Cesium Resource url/fetch* and
buildModuleUrl, esriConfig.assetsPath, drei
useGLTF/useTexture, twgl.createTextures, View360
panorama, Pannellum multiRes basePath/fallbackPath,
Pano2VR readConfigUrl, SpriteSpin source array,
CI360Viewer folder, Spotlight.show, Juxtapose
JXSlider, Croppie bind, Kendo transport read,
Syncfusion DataManager, jqx dataAdapter, Webix ui
url, MooTools Asset.images, Prototype Ajax.Updater,
jQuery Mobile loadPage/changePage, Onsen pushPage,
quicklink urls, Framework7 views.create, Unpoly
up.render, alphaTab loadSoundFont, geotiff fromUrls
both args, JointJS attr xlinkHref, Monogatari
assetsPath root, Azure atlas.io.read, AmCharts
dataLoader, FlowPaper PDFFile, flipBook/FlipBook/
wowBook, ePub.Book, Podlove audio, Observable Plot
image and Cesium ImageMaterialProperty/Material
image all used to pass silently. Name-only forms,
variable forms, tile/path templates, directory
forms, upload/API endpoints and fetch relative
targets stay unjudged.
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


def test_named_file_loaders_round26_are_collected():
    js = (
        "new tt.Map({key:'k',container:'map',"
        "style:'gone/style.json'});"
        "new Cesium.Resource({url:'gone/r.json'});"
        "Cesium.Resource.fetchImage({url:'gone/x.png'});"
        "Cesium.buildModuleUrl('gone/Workers/');"
        "esriConfig.assetsPath='gone/assets';"
        "useGLTF('gone/model.glb');"
        "useTexture('gone/tex.png');"
        "useGLTF.preload('gone/model2.glb');"
        "twgl.createTextures(gl,{tex:{src:'gone/tw.png'}});"
        "new View360(el,{panorama:'gone/pano.jpg'});"
        "pannellum.viewer('id',{multiRes:{"
        "basePath:'gone/tiles/',"
        "fallbackPath:'gone/fallback.jpg'}});"
        "pano.readConfigUrl('gone/tour.xml');"
        "$('.spritespin').spritespin({source:"
        "['gone/frame1.jpg','gone/frame2.jpg']});"
        "new CI360Viewer({folder:'gone/frames/',"
        "filename:'frame-{index}.jpg'});"
        "Spotlight.show([{src:'gone/s.jpg'}]);"
        "new juxtapose.JXSlider('#id',"
        "[{src:'gone/before.jpg'},"
        "{src:'gone/after.jpg'}],{});"
        "croppie.bind({url:'gone/crop.jpg'});"
        "$('#grid').kendoGrid({dataSource:"
        "{transport:{read:'gone/data.json'}}});"
        "new ej.data.DataManager({url:'gone/data2.json'});"
        "new $.jqx.dataAdapter({url:'gone/data3.json',"
        "datatype:'json'});"
        "webix.ui({view:'datatable',"
        "url:'gone/data4.json'});"
        "Asset.images(['gone/a.png','gone/b.png']);"
        "new Ajax.Updater('id','gone/fragment.html');"
        "$.mobile.loadPage('gone/page.html');"
        "$.mobile.changePage('gone/page2.html');"
        "navigator.pushPage('gone/page3.html');"
        "quicklink.listen({urls:"
        "['gone/page4.html','gone/page5.html']});"
        "app.views.create('.view',"
        "{url:'gone/page6.html'});"
        "up.render({url:'gone/fragment2.html'});"
        "alphaTabApi.loadSoundFont('gone/soundfont.sf2');"
        "fromUrls('gone/image.tif','gone/image.ovr');"
        "image.attr('image/xlinkHref','gone/x2.png');"
        "const c={assetsPath:{root:'gone/assets2/'}};"
        "atlas.io.read('gone/data.geojson');"
        "AmCharts.makeChart('id',"
        "{dataLoader:{url:'gone/data5.json'}});"
        "FlowPaperViewer({PDFFile:'gone/doc.pdf'});"
        "$('#flipbook').flipBook('gone/doc2.pdf');"
        "$('#container').FlipBook({pdf:'gone/doc3.pdf'});"
        "$('#book').wowBook({pdf:'gone/doc4.pdf'});"
        "new ePub.Book('gone/book.epub');"
        "podlovePlayer('#id',"
        "{audio:[{url:'gone/a.mp3'}]});"
        "Plot.plot({marks:[Plot.image(data,"
        "{src:'gone/plot.png'})]});"
        "new Cesium.ImageMaterialProperty("
        "{image:'gone/tex2.png'});"
        "Cesium.Material.fromType('Image',"
        "{image:'gone/tex3.png'});"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/style.json", "gone/r.json",
            "gone/x.png", "gone/Workers/",
            "gone/assets", "gone/model.glb",
            "gone/tex.png", "gone/model2.glb",
            "gone/tw.png", "gone/pano.jpg",
            "gone/tiles/", "gone/fallback.jpg",
            "gone/tour.xml", "gone/frame1.jpg",
            "gone/frame2.jpg", "gone/frames/",
            "gone/s.jpg", "gone/before.jpg",
            "gone/after.jpg", "gone/crop.jpg",
            "gone/data.json", "gone/data2.json",
            "gone/data3.json", "gone/data4.json",
            "gone/a.png", "gone/b.png",
            "gone/fragment.html", "gone/page.html",
            "gone/page2.html", "gone/page3.html",
            "gone/page4.html", "gone/page5.html",
            "gone/page6.html", "gone/fragment2.html",
            "gone/soundfont.sf2", "gone/image.tif",
            "gone/image.ovr", "gone/x2.png",
            "gone/assets2/", "gone/data.geojson",
            "gone/data5.json", "gone/doc.pdf",
            "gone/doc2.pdf", "gone/doc3.pdf",
            "gone/doc4.pdf", "gone/book.epub",
            "gone/a.mp3", "gone/plot.png",
            "gone/tex2.png", "gone/tex3.png"):
        assert expected in refs, expected


def test_round26_exclusions_stay_unjudged():
    js = (
        "new tt.Map({key:'k',container:'map',"
        "style:'basic_main'});"
        "new Cesium.Resource({url:'resource'});"
        "Cesium.buildModuleUrl('Workers');"
        "esriConfig.assetsPath='assets';"
        "useGLTF('model');"
        "useTexture(texUrl);"
        "twgl.createTextures(gl,{tex:{src:'texture'}});"
        "new View360(el,{panorama:'pano'});"
        "pannellum.viewer('id',{multiRes:{"
        "basePath:'tiles',fallbackPath:'fallback'}});"
        "pano.readConfigUrl('tour');"
        "$('.spritespin').spritespin({source:['frame']});"
        "new CI360Viewer({folder:'frames',"
        "filename:'frame-{index}.jpg'});"
        "Spotlight.show([{src:'photo'}]);"
        "croppie.bind({url:'crop'});"
        "$('#grid').kendoGrid({dataSource:"
        "{transport:{read:'data'}}});"
        "webix.ui({view:'datatable',url:'data'});"
        "Asset.images(['hero']);"
        "new Ajax.Updater('id','fragment');"
        "$.mobile.loadPage('page');"
        "navigator.pushPage('page');"
        "quicklink.listen({urls:['page']});"
        "up.render({url:'fragment'});"
        "alphaTabApi.loadSoundFont('soundfont');"
        "fromUrls('image','overview');"
        "image.attr('image/xlinkHref','hero');"
        "atlas.io.read('data');"
        "FlowPaperViewer({PDFFile:'doc'});"
        "$('#flipbook').flipBook('doc');"
        "new ePub.Book('book');"
        "podlovePlayer('#id',{audio:[{url:'audio'}]});"
        "new Cesium.UrlTemplateImageryProvider("
        "{url:'gone/tiles/{z}/{x}/{y}.png'});"
        "CodeMirror.modeURL='gone/mode/%N/%N.js';"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
