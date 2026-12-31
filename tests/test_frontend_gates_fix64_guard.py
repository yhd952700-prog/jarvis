"""fix64: named file loaders round 22.

Lit plain attribute bindings, React Native source uri,
JSX/framework component and template markup string
attributes, Tailwind/styled/Chakra CSS url forms, DOM
creation props (jQuery/MooTools/Prototype/Dojo/Ext),
MagnificPopup/Colorbox/FilePond, legacy Plupload/
SWFUpload/Uploadify SWF forms, Fluid Player and
Bitmovin, Magenta/Soundfont/AsyncAPI/TUI ImageEditor/
Shiki/Trumbowyg/Rive wasm/ApexCharts/am5 Picture/
Pintura/Babylon CubeTexture.CreateFromImages/MathJax
loader.load assignment arrays, createVNode/m media
props and Angular renderer.setProperty all used to
pass silently. Name-only forms, variable forms,
non-media tags, upload/API endpoints and fetch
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


def test_named_file_loaders_round22_are_collected():
    js = (
        "const a=html`<img src=${'gone/lit.png'}>`;"
        "const b=html`<video poster=${'gone/poster.png'}"
        " src=${'gone/clip.mp4'}></video>`;"
        "const c=<Image source={{uri:'gone/rn.png'}}/>;"
        "const d=<FastImage source={{uri:'gone/fast.png'}}/>;"
        "const e=<Image src='gone/next.png' width={1}/>;"
        "const f=<StaticImage src='gone/gatsby.png'/>;"
        "const g=<CardMedia image='gone/card.png'/>;"
        "const h=<Avatar src='gone/avatar.png'/>;"
        "const i=`<v-img src='gone/vuetify.png'></v-img>`;"
        "const j=`<el-image src='gone/el.png'></el-image>`;"
        "const k=`<ion-img src='gone/ion.png'></ion-img>`;"
        "const l=`<img data-lazy='gone/slick.png'>`;"
        "const m=`<turbo-frame src='gone/frame.html'>"
        "</turbo-frame>`;"
        "const n=`<model-viewer src='gone/model.glb'"
        " poster='gone/mv.png'></model-viewer>`;"
        "const o=`<div class=\"bg-[url('gone/tw.png')]\">"
        "</div>`;"
        "const p=css`background:url('gone/styled.png');`;"
        "const q=<Box bgImage=\"url('gone/chakra.png')\"/>;"
        "$('<img/>',{src:'gone/jq.png'});"
        "new Element('img',{src:'gone/moo.png'});"
        "Builder.node('img',{src:'gone/proto.png'});"
        "domConstruct.create('img',{src:'gone/dojo.png'},"
        "parent);"
        "Ext.create('Ext.Img',{src:'gone/ext.png'});"
        "Ext.create({xtype:'image',src:'gone/ext2.png'});"
        "createVNode('img',{src:'gone/vnode.png'});"
        "m('img',{src:'gone/mithril.png'});"
        "$.magnificPopup.open({items:{src:'gone/mag.png'}});"
        "$('.x').colorbox({href:'gone/color.png'});"
        "FilePond.create(el,{files:[{source:'gone/pond.png'}]});"
        "new plupload.Uploader({flash_swf_url:'gone/Moxie.swf',"
        "silverlight_xap_url:'gone/Moxie.xap'});"
        "new SWFUpload({flash_url:'gone/swfupload.swf',"
        "button_image_url:'gone/btn.png'});"
        "$('#f').uploadify({swf:'gone/uploadify.swf'});"
        "fluidPlayer('v',{layoutControls:"
        "{posterImage:'gone/fluid.png'}});"
        "player.load({dash:'gone/bm.mpd',"
        "hls:'gone/bm.m3u8',poster:'gone/bm.png'});"
        "new bitmovin.player.Player(el,{source:"
        "{dash:'gone/bm2.mpd',poster:'gone/bm2.png'}});"
        "new mm.MusicVAE('gone/checkpoint.json');"
        "new mm.MusicRNN('gone/rnn.json');"
        "Soundfont.instrument(ac,'gone/soundfont.js');"
        "AsyncApiStandalone.render({schema:"
        "{url:'gone/async.yaml'}},el);"
        "new tui.ImageEditor(el,{loadImage:"
        "{path:'gone/tui.png'}});"
        "loadWasm('gone/onig.wasm');"
        "$('#e').trumbowyg({svgPath:'gone/icons.svg'});"
        "rive.RuntimeLoader.setWasmUrl('gone/rive.wasm');"
        "new ApexCharts(el,{annotations:{images:"
        "[{path:'gone/apex.png'}]}});"
        "am5.Picture.new(root,{src:'gone/am.png'});"
        "appendEditor({src:'gone/pintura.png'});"
        "BABYLON.CubeTexture.CreateFromImages("
        "['gone/px.png','gone/nx.png'],scene);"
        "MathJax.config.loader.load=['gone/ext.js'];"
        "renderer.setProperty(img,'src','gone/setprop.png');"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/lit.png", "gone/poster.png",
            "gone/clip.mp4", "gone/rn.png", "gone/fast.png",
            "gone/next.png", "gone/gatsby.png",
            "gone/card.png", "gone/avatar.png",
            "gone/vuetify.png", "gone/el.png",
            "gone/ion.png", "gone/slick.png",
            "gone/frame.html", "gone/model.glb",
            "gone/mv.png", "gone/tw.png", "gone/styled.png",
            "gone/chakra.png", "gone/jq.png", "gone/moo.png",
            "gone/proto.png", "gone/dojo.png", "gone/ext.png",
            "gone/ext2.png", "gone/vnode.png",
            "gone/mithril.png", "gone/mag.png",
            "gone/color.png", "gone/pond.png",
            "gone/Moxie.swf", "gone/Moxie.xap",
            "gone/swfupload.swf", "gone/btn.png",
            "gone/uploadify.swf", "gone/fluid.png",
            "gone/bm.mpd", "gone/bm.m3u8", "gone/bm.png",
            "gone/bm2.mpd", "gone/bm2.png",
            "gone/checkpoint.json", "gone/rnn.json",
            "gone/soundfont.js", "gone/async.yaml",
            "gone/tui.png", "gone/onig.wasm",
            "gone/icons.svg", "gone/rive.wasm",
            "gone/apex.png", "gone/am.png",
            "gone/pintura.png", "gone/px.png",
            "gone/nx.png", "gone/ext.js",
            "gone/setprop.png"):
        assert expected in refs, expected


def test_round22_exclusions_stay_unjudged():
    js = (
        "const a=html`<img src=${url}>`;"
        "const b=<Image source={require('gone/rn.png')}/>"
        ";"
        "const c=<Image src={url}/>;"
        "const d=`<div src='gone/div.png'></div>`;"
        "const e=`<div class='bg-red-500'></div>`;"
        "const f=css`color:red;`;"
        "$('<div/>',{src:'gone/div2.png'});"
        "new Element('div',{src:'gone/div3.png'});"
        "createVNode('div',{src:'gone/div4.png'});"
        "m('span',{src:'gone/span.png'});"
        "new mm.MusicVAE('checkpoint');"
        "Soundfont.instrument(ac,'acoustic_grand_piano');"
        "loadWasm('onig');"
        "$('#e').trumbowyg({svgPath:'icons'});"
        "player.load({dash:'stream'});"
        "FilePond.create(el,{files:[{source:'file-id'}]});"
        "renderer.setProperty(img,'alt','gone/alt.png');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
