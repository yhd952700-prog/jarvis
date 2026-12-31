"""cluster35: bare open, FontFace source, dynsrc/lowsrc
assignment, msapplication tile/notification/starturl metas,
PresentationRequest, FedCM configURL, loader/client-by-name
forms (d3, $http, pdf.js, Leaflet tileLayer, Hls loadSource,
loadScript, Reflect.get fetch, vegaEmbed, jwplayer file:),
workbox precacheAndRoute entries.

fix20-29 and cluster23-34 counted attribute, assignment,
setAttribute, bracket, constructor, network-API, indirect
assignment, Reflect and loader/client-by-name forms -- but
bare open(url) is window.open with the receiver implicit, a
FontFace url(woff2) source fell through the CSS url() font
exclusion, .dynsrc/.lowsrc assignment loaded like .src, the
msapplication tile-logo/notification/starturl metas loaded
their content URL (only TileImage/config counted),
PresentationRequest loads the receiver page, a FedCM
configURL fetches the IdP config, and d3/$http/pdf.js/
tileLayer/loadSource/loadScript/Reflect.get/vegaEmbed/
jwplayer/precacheAndRoute fetch by name like axios/getScript
-- all measured 0 against the 0 external budget. Local forms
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


def test_bare_open_fontface_and_dynsrc_count():
    mod = _module()
    for text in (
            "open('https://cdn.example/x')",
            'open("https://cdn.example/x")',
            "new FontFace('F','url(https://cdn.example/x.woff2)')",
            "new FontFace('F', 'https://cdn.example/x.woff2')",
            "img.dynsrc='https://cdn.example/x.mp4'",
            "img.lowsrc = 'https://cdn.example/x.png'"):
        assert mod._external_load_count(text) == 1, text


def test_msapplication_presentation_and_fedcm_count():
    mod = _module()
    for text in (
            '<meta name="msapplication-square150x150logo"'
            ' content="https://cdn.example/x.png">',
            '<meta name="msapplication-notification"'
            ' content="frequency=30;'
            'polling-uri=https://cdn.example/x">',
            '<meta name="msapplication-starturl"'
            ' content="https://cdn.example/x">',
            "new PresentationRequest('https://cdn.example/x')",
            "providers:[{configURL:'https://cdn.example/x'}]"):
        assert mod._external_load_count(text) == 1, text


def test_loader_and_client_by_name_count():
    mod = _module()
    for text in (
            "d3.json('https://cdn.example/x')",
            "d3.csv('https://cdn.example/x')",
            "$http({url:'https://cdn.example/x'})",
            "$http.post('https://cdn.example/x')",
            "pdfjsLib.getDocument('https://cdn.example/x')",
            "pdfjsLib.getDocument({url:'https://cdn.example/x'})",
            "L.tileLayer('https://cdn.example/{z}/{x}/{y}.png')",
            "hls.loadSource('https://cdn.example/x.m3u8')",
            "loadScript('https://cdn.example/x.js')",
            "Reflect.get(window,'fetch')('https://cdn.example/x')",
            "vegaEmbed('#vis','https://cdn.example/x.json')",
            "jwplayer('p').setup({file:'https://cdn.example/x.mp4'})",
            "precacheAndRoute([{url:'https://cdn.example/x',"
            "revision:'1'}])"):
        assert mod._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    mod = _module()
    for text in (
            "open('/local')",
            "d3.select('#x')",
            "$http.get('/v1/x')",
            "loadScript('/local.js')",
            "precacheAndRoute([{url:'/index.html',revision:'1'}])",
            "const f = {file: 'notes.txt'}",
            '<meta name="theme-color" content="#123456">'):
        assert mod._external_load_count(text) == 0, text
