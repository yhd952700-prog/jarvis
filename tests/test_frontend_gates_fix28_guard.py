"""fix28: backtick literal names / definition-src, portal tags /
scheme-only literal completed at runtime / cache receiver suffix
/ literal URL array to forEach(fetch) / Response.redirect /
service-worker openWindow+navigate / location.host assignment /
param movie value / require of an absolute URL.

fix20-27 and cluster23-32 counted the quoted bracket, dotted
call and attribute forms, but el[`src`] = ..., window[`fetch`],
setAttribute(`src`, ...), <definition-src>/<portal> src,
fetch('https://'.concat('cdn/x')), fetch(`https://${host}/x`),
fetch('https://' + host), myCache.add(...),
Reflect.apply(window.fetch, window, [url]),
['https://...'].forEach(fetch), Response.redirect(...),
clients.openWindow(...), client.navigate(...),
location.hostname = 'cdn.example', a <param name=movie> value
and require('https://...') all measured 0 against the 0
external budget. Local forms, a bare scheme string built for
display (the shipped linkifier's `http://${e}`) and navigation
stay uncounted.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_backtick_literal_names_count():
    mod = _module()
    for text in (
            "el[`src`]='https://cdn.example/a.png'",
            "window[`fetch`]('https://cdn.example/x')",
            "el.setAttribute(`src`,'https://cdn.example/a.png')",
            "location[`assign`]('https://cdn.example/')",
            "navigator.serviceWorker[`register`]"
            "('https://cdn.example/sw.js')",
            "window[`open`]('https://cdn.example/')"):
        assert mod._external_load_count(text) == 1, text


def test_definition_src_and_portal_tags_count():
    mod = _module()
    for text in (
            "<definition-src src='https://cdn.example/font.svg'/>",
            "<portal src='https://cdn.example/'></portal>"):
        assert mod._external_load_count(text) == 1, text


def test_scheme_only_literal_completed_at_runtime_counts():
    mod = _module()
    for text in (
            "fetch('https://'.concat('cdn.example/x'))",
            "fetch(`https://${host}/x`)",
            "fetch('https://'+host+'/x')",
            "el.src=`https://${host}/a.png`",
            "el.src='https://'.concat(host)"):
        assert mod._external_load_count(text) == 1, text


def test_indirect_network_and_navigation_forms_count():
    mod = _module()
    for text in (
            "myCache.add('https://cdn.example/x')",
            "precache.add('https://cdn.example/x')",
            "Reflect.apply(window.fetch,window,"
            "['https://cdn.example/x'])",
            "['https://cdn.example/x'].forEach(fetch)",
            "Response.redirect('https://cdn.example/')",
            "clients.openWindow('https://cdn.example/')",
            "client.navigate('https://cdn.example/')",
            "location.host='cdn.example'",
            "location.hostname='cdn.example'",
            "<object><param name='movie' "
            "value='https://cdn.example/m.swf'></object>",
            "require('https://cdn.example/x.js')"):
        assert mod._external_load_count(text) == 1, text


def test_local_and_display_forms_stay_uncounted():
    mod = _module()
    for text in (
            "el[`src`]='/local/a.png'",
            "fetch('/v1/x')",
            "require('./heavy')",
            "location.host=location.host",
            "myMap.add('https://cdn.example/x')",
            "Reflect.apply(n,r,[i,s])",
            "cache.add(x,w)",
            "const u=`http://${e}`",
            "const b='https://'+host",
            "<param name='quality' value='https://cdn.example/x'>"):
        assert mod._external_load_count(text) == 0, text
