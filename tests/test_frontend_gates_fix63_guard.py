"""fix63: named file loaders round 21.

THEOplayer constructor sources, RadiantMP init src
hls/dash/mp4 forms, SVGA Parser.load, PAGFile.load,
Vap src/config, JSX brace attribute literals,
AngularJS/Vue/Alpine/Angular binding attribute
literals, React.createElement/h media-tag props,
Angular renderer.setAttribute three-arg form and Lit
property binding literals all used to pass silently.
Name-only forms, variable forms, interpolation forms,
non-media tag props and fetch relative targets stay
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


def test_named_file_loaders_round21_are_collected():
    js = (
        "new THEOplayer.Player(el,"
        "{sources:{src:'gone/theo.m3u8'}});"
        "new THEOplayer.Player(el,"
        "{sources:[{src:'gone/theo2.mpd'}]});"
        "new RadiantMP('p').init("
        "{src:{hls:'gone/radiant.m3u8',"
        "dash:'gone/radiant.mpd',"
        "mp4:['gone/radiant.mp4']}});"
        "new SVGA.Parser().load('gone/anim.svga',cb);"
        "PAGFile.load('gone/anim.pag');"
        "new Vap({src:'gone/vap.mp4',"
        "config:'gone/vap.json'});"
        "const a=<img src={'gone/jsx.png'}/>;"
        "const b=<video poster={'gone/poster.png'}"
        " src={'gone/clip.mp4'}/>;"
        "const c=<a href={'gone/page.html'}>x</a>;"
        "const d=<img src={`gone/tpl.png`}/>;"
        "const e=\"<img ng-src='gone/ng.png'>\";"
        "const f=`<img :src=\"'gone/vue.png'\">`;"
        "const g=`<img x-bind:src=\"'gone/alpine.png'\">`;"
        "const h=`<img [src]=\"'gone/ang.png'\">`;"
        "React.createElement('img',"
        "{src:'gone/react.png'});"
        "h('video',{poster:'gone/hposter.png',"
        "src:'gone/hclip.mp4'});"
        "renderer.setAttribute(img,'src',"
        "'gone/renderer.png');"
        "const i=html`<img .src=${'gone/lit.png'}>`;"
    )
    refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone/theo.m3u8", "gone/theo2.mpd",
            "gone/radiant.m3u8", "gone/radiant.mpd",
            "gone/radiant.mp4", "gone/anim.svga",
            "gone/anim.pag", "gone/vap.mp4",
            "gone/vap.json", "gone/jsx.png",
            "gone/poster.png", "gone/clip.mp4",
            "gone/page.html", "gone/tpl.png",
            "gone/ng.png", "gone/vue.png",
            "gone/alpine.png", "gone/ang.png",
            "gone/react.png", "gone/hposter.png",
            "gone/hclip.mp4", "gone/renderer.png",
            "gone/lit.png"):
        assert expected in refs, expected


def test_round21_exclusions_stay_unjudged():
    js = (
        "const a=<img src={url}/>;"
        "const b=\"<img ng-src='{{url}}'>\";"
        "React.createElement('div',"
        "{src:'gone/div.png'});"
        "h('span',{href:'gone/span.html'});"
        "renderer.setAttribute(img,'alt',"
        "'gone/alt.png');"
        "new THEOplayer.Player(el,"
        "{sources:{src:'stream'}});"
        "fetch('gone/api/data');"
    )
    refs = GUARD._js_literal_refs(js)
    assert refs == [], refs
