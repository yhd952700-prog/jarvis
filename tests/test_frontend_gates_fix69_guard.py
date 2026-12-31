"""fix69: named file loaders round 27.

drei useLoader second arg/array, useFBX/useOBJ/
useSTL, useEnvironment files, Environment/Stage/
Image/Text JSX props, TroikaText font, SpinePlayer
skeletonUrl/atlasUrl, SoundManager createSound,
PhotoSwipe msrc, Fancybox thumb, Annotorious
image, createImageAnnotator, JointJS Image.define
xlinkHref, Flickity bgLazyLoad, Babylon SceneLoader
Append/AppendAsync single arg, loader.add second
arg/object, assets.add, htmx setAttribute hx-get/
hx-post, next/font localFont src/path, FontFace
bare url(), swup.navigate, Turbolinks.visit,
JSMpeg Player/VideoElement, MuiPlayer/NPlayer/
TcPlayer/ckplayer/XGPlayer poster, Gifffer,
setTrackByUrl, ASS, loadScore, data-* lazy attrs
and formAction/cite/longdesc/applet.code/
spline.url assignments all used to pass silently.
Name-only forms, variable forms, service-layer
urls, upload/API endpoints, SPA routes and fetch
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


def test_named_file_loaders_round27_are_collected():
    js = (
        "useLoader(GLTFLoader,'gone/model.glb');"
        "useLoader(TextureLoader,"
        "['gone/a.png','gone/b.png']);"
        "useFBX('gone/model.fbx');"
        "useOBJ('gone/model.obj');"
        "useSTL('gone/model.stl');"
        "useEnvironment({files:'gone/env.hdr'});"
        "const a=<Environment files='gone/env2.hdr' />;"
        "const b=<Stage environment='gone/stage.hdr' />;"
        "const c=<Image url='gone/drei.png' />;"
        "const d=<Text font='gone/font.woff'>hi</Text>;"
        "new TroikaText({font:'gone/troika.woff'});"
        "new SpinePlayer('id',"
        "{skeletonUrl:'gone/skel.json',"
        "atlasUrl:'gone/atlas.atlas'});"
        "SoundManager.createSound({url:'gone/song.mp3'});"
        "new PhotoSwipe({dataSource:"
        "[{src:'gone/p1.jpg',msrc:'gone/thumb1.jpg'}]});"
        "Fancybox.show([{src:'gone/p2.jpg',"
        "thumb:'gone/thumb2.jpg'}]);"
        "Annotorious.init({image:'gone/anno.jpg'});"
        "createImageAnnotator('gone/anno2.jpg');"
        "joint.shapes.standard.Image.define('x',"
        "{attrs:{image:{xlinkHref:'gone/joint.png'}}});"
        "new Flickity(el,{bgLazyLoad:'gone/flick.jpg'});"
        "flickity.bgLazyLoad='gone/flick2.jpg';"
        "BABYLON.SceneLoader.Append('gone/scene.babylon',"
        "scene);"
        "BABYLON.SceneLoader.AppendAsync("
        "'gone/scene2.babylon',scene);"
        "loader.add('sprite','gone/sprite.png');"
        "loader.add({name:'s',url:'gone/sprite2.png'});"
        "assets.add({alias:'s',src:'gone/sprite3.png'});"
        "el.setAttribute('hx-get','gone/fragment.html');"
        "el.setAttribute('hx-post','gone/fragment2.html');"
        "el.setAttribute('data-src','gone/lazy.jpg');"
        "el.setAttribute('data-background',"
        "'gone/attr-bg.jpg');"
        "el.setAttribute('environment-image',"
        "'gone/attr-env.hdr');"
        "const f=localFont({src:'gone/font2.woff2'});"
        "const g=localFont({src:"
        "[{path:'gone/font3.woff2'}]});"
        "new FontFace('x','url(gone/font4.woff2)');"
        "swup.navigate('gone/page.html');"
        "Turbolinks.visit('gone/page2.html');"
        "new JSMpeg.Player('gone/video.ts',{canvas:el});"
        "new JSMpeg.VideoElement(el,'gone/video2.ts');"
        "new MuiPlayer({src:'gone/mui.mp4',"
        "poster:'gone/mui.jpg'});"
        "new NPlayer({src:'gone/nplayer.mp4',"
        "poster:'gone/nplayer.jpg'});"
        "new TcPlayer('id',{m3u8:'gone/tc.m3u8',"
        "poster:'gone/tc.jpg'});"
        "new ckplayer({video:'gone/ck.mp4',"
        "poster:'gone/ck.jpg'});"
        "new XGPlayer({url:'gone/xg.mp4',"
        "poster:'gone/xg.jpg'});"
        "new Gifffer({dataGifffer:'gone/anim.gif'});"
        "octopus.setTrackByUrl('gone/track.ass');"
        "new ASS('gone/ass.ass',video);"
        "api.loadScore('gone/score.gp');"
        "const e='<img data-srcset=\"gone/lazy2.jpg 1x\" "
        "data-background=\"gone/bg.jpg\" "
        "data-bg=\"gone/bg2.jpg\" "
        "data-background-image=\"gone/bg3.jpg\" "
        "data-thumb=\"gone/thumb3.jpg\" "
        "data-full=\"gone/full.jpg\" "
        "data-flickity-lazyload=\"gone/flick3.jpg\" "
        "data-background-image-set=\"gone/bg4.jpg\" "
        "data-gifffer=\"gone/anim2.gif\">';"
        "button.formAction='gone/submit.html';"
        "blockquote.cite='gone/quote.html';"
        "img.longdesc='gone/desc.html';"
        "applet.code='gone/Applet.class';"
        "spline.url='gone/scene.splinecode';"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/model.glb", "gone/a.png",
            "gone/b.png", "gone/model.fbx",
            "gone/model.obj", "gone/model.stl",
            "gone/env.hdr", "gone/env2.hdr",
            "gone/stage.hdr", "gone/drei.png",
            "gone/font.woff", "gone/troika.woff",
            "gone/skel.json", "gone/atlas.atlas",
            "gone/song.mp3", "gone/p1.jpg",
            "gone/thumb1.jpg", "gone/p2.jpg",
            "gone/thumb2.jpg", "gone/anno.jpg",
            "gone/anno2.jpg", "gone/joint.png",
            "gone/flick.jpg", "gone/flick2.jpg",
            "gone/scene.babylon", "gone/scene2.babylon",
            "gone/sprite.png", "gone/sprite2.png",
            "gone/sprite3.png", "gone/fragment.html",
            "gone/fragment2.html", "gone/lazy.jpg",
            "gone/attr-bg.jpg", "gone/attr-env.hdr",
            "gone/font2.woff2", "gone/font3.woff2",
            "gone/font4.woff2", "gone/page.html",
            "gone/page2.html", "gone/video.ts",
            "gone/video2.ts", "gone/mui.mp4",
            "gone/mui.jpg", "gone/nplayer.mp4",
            "gone/nplayer.jpg", "gone/tc.m3u8",
            "gone/tc.jpg", "gone/ck.mp4",
            "gone/ck.jpg", "gone/xg.mp4",
            "gone/xg.jpg", "gone/anim.gif",
            "gone/track.ass", "gone/ass.ass",
            "gone/score.gp", "gone/lazy2.jpg",
            "gone/bg.jpg", "gone/bg2.jpg",
            "gone/bg3.jpg", "gone/thumb3.jpg",
            "gone/full.jpg", "gone/flick3.jpg",
            "gone/bg4.jpg", "gone/anim2.gif",
            "gone/submit.html", "gone/quote.html",
            "gone/desc.html", "gone/Applet.class",
            "gone/scene.splinecode"):
        assert expected in refs, expected


def test_round27_exclusions_stay_unjudged():
    js = (
        "useLoader(GLTFLoader,'model');"
        "useFBX(modelUrl);"
        "useEnvironment({preset:'sunset'});"
        "const a=<Environment preset='sunset' />;"
        "new SpinePlayer('id',"
        "{skeletonUrl:'skeleton',atlasUrl:'atlas'});"
        "SoundManager.createSound({url:'song'});"
        "new PhotoSwipe({dataSource:"
        "[{msrc:'thumb'}]});"
        "Annotorious.init({image:'photo'});"
        "createImageAnnotator('photo');"
        "new Flickity(el,{bgLazyLoad:'photo'});"
        "loader.add('sprite','sprite');"
        "el.setAttribute('hx-get','fragment');"
        "const f=localFont({src:'font'});"
        "swup.navigate('page');"
        "Turbolinks.visit('page');"
        "new JSMpeg.Player('video',{canvas:el});"
        "new MuiPlayer({src:'video',poster:'poster'});"
        "new Gifffer({dataGifffer:'anim'});"
        "const e='<div data-background=\"bg\" "
        "data-thumb=\"thumb\"></div>';"
        "button.formAction='submit';"
        "blockquote.cite='quote';"
        "new FeatureLayer({url:'gone/layer.json'});"
        "new Dropzone(el,{url:'gone/upload'});"
        "history.pushState({},'','gone/history.html');"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
