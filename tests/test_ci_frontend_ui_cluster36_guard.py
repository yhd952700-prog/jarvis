"""cluster36: attributionsrc, Protected Audience logic URLs,
sharedStorage.selectURL, script loaders by name ($LAB,
Modernizr.load, head.load, yepnope, Basket.require,
requirejs.config paths), media/3D loaders by name
(*Loader().load, SceneLoader, Tone, dash.js, Clappr, Vimeo,
jwplayer load, .src(url) call), data loaders by name (gapi
discoveryDocs/client.load, visualization.Query, Papa.parse
download, csvURL, any-receiver .getJSON/.getScript, omnivore,
deck.gl Layer data:), realtime/DB by name (PouchDB, Phoenix
.Socket, createConsumer, Primus, Faye.Client, Reconnecting
WebSocket/EventSource, MozWebSocket, Gun peers), legacy
<layer>/<ilayer>/<xml src>, Sentry dsn:, mapbox/maplibre
style:, FederatedCredential provider:, workbox
addToCacheList entries.

fix20-29 and cluster23-35 counted attribute, assignment,
setAttribute, bracket, constructor, network-API, indirect
assignment, Reflect and loader/client-by-name forms -- but an
attributionsrc registration URL on <a> (on <img> it only
counted by accident via the src substring), Protected
Audience logic URLs, selectURL candidates, the script/data/
media/realtime loaders above, legacy layer/xml tags, a
Sentry dsn, a map style URL and addToCacheList entries all
measured 0 against the 0 external budget. Local forms stay
uncounted; bare player.load and $.ajax/$.get stay uncounted
(generic verbs).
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


def test_attributionsrc_and_protected_audience_count():
    mod = _module()
    for text in (
            '<a href="/p" attributionsrc="https://cdn.example/x">y</a>',
            '<img src="/a.png" attributionsrc="https://cdn.example/x">',
            "el.setAttribute('attributionsrc','https://cdn.example/x')",
            "el.attributionsrc='https://cdn.example/x'",
            "navigator.joinAdInterestGroup("
            "{biddingLogicURL:'https://cdn.example/x'})",
            "navigator.runAdAuction("
            "{decisionLogicURL:'https://cdn.example/x'})",
            "navigator.runAdAuction("
            "{trustedBiddingSignalsURL:'https://cdn.example/x'})",
            "sharedStorage.selectURL('op',"
            "[{url:'https://cdn.example/x'}])"):
        assert mod._external_load_count(text) == 1, text


def test_script_loaders_by_name_count():
    mod = _module()
    for text in (
            "$LAB.script('https://cdn.example/x.js')",
            "Modernizr.load('https://cdn.example/x.js')",
            "head.load('https://cdn.example/x.js')",
            "yepnope({load:'https://cdn.example/x.js'})",
            "Basket.require({url:'https://cdn.example/x.js'})",
            "requirejs.config({paths:{x:'https://cdn.example/x'}})"):
        assert mod._external_load_count(text) == 1, text


def test_media_and_data_loaders_by_name_count():
    mod = _module()
    for text in (
            "new THREE.TextureLoader().load('https://cdn.example/x.png')",
            "new GLTFLoader().load('https://cdn.example/x.glb')",
            "BABYLON.SceneLoader.ImportMesh("
            "'','https://cdn.example/','f.glb')",
            "new Tone.Player('https://cdn.example/x.mp3')",
            "dashjs.MediaPlayer().create()"
            ".initialize(el,'https://cdn.example/x.mpd')",
            "new Clappr.Player({source:'https://cdn.example/x.m3u8'})",
            "new Vimeo.Player('id',{url:'https://cdn.example/x'})",
            "jwplayer('p').load({file:'https://cdn.example/x.mp4'})",
            "player.src('https://cdn.example/x.mp4')",
            "gapi.client.init({discoveryDocs:['https://cdn.example/x']})",
            "gapi.client.load('https://cdn.example/x')",
            "new google.visualization.Query('https://cdn.example/x')",
            "Papa.parse('https://cdn.example/x.csv',{download:true})",
            "Highcharts.chart('id',{data:{csvURL:'https://cdn.example/x'}})",
            "foo.getJSON('https://cdn.example/x')",
            "foo.getScript('https://cdn.example/x.js')",
            "omnivore.csv('https://cdn.example/x.csv')",
            "new GeoJsonLayer({data:'https://cdn.example/x.json'})"):
        assert mod._external_load_count(text) == 1, text


def test_realtime_db_and_legacy_forms_count():
    mod = _module()
    for text in (
            "new PouchDB('https://cdn.example/db')",
            "new Phoenix.Socket('wss://cdn.example/socket')",
            "ActionCable.createConsumer('wss://cdn.example/cable')",
            "new Primus('https://cdn.example/primus')",
            "new Faye.Client('https://cdn.example/faye')",
            "new ReconnectingWebSocket('wss://cdn.example/ws')",
            "new ReconnectingEventSource('https://cdn.example/es')",
            "new MozWebSocket('wss://cdn.example/ws')",
            "Gun({peers:['https://cdn.example/gun']})",
            '<layer src="https://cdn.example/x"></layer>',
            '<ilayer src="https://cdn.example/x"></ilayer>',
            '<xml src="https://cdn.example/x"></xml>',
            "Sentry.init({dsn:'https://cdn.example/1'})",
            "new mapboxgl.Map({style:'https://cdn.example/style.json'})",
            "new maplibregl.Map({style:'https://cdn.example/style.json'})",
            "new FederatedCredential({provider:'https://cdn.example'})",
            "addToCacheList([{url:'https://cdn.example/x'}])"):
        assert mod._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    mod = _module()
    for text in (
            '<a href="/p" attributionsrc="/local">y</a>',
            "sharedStorage.selectURL('op',[{url:'/local'}])",
            "requirejs.config({paths:{x:'/local'}})",
            "Papa.parse('a,b\\n1,2')",
            "Papa.parse('/local.csv',{download:true})",
            "new PouchDB('localdb')",
            "Gun({peers:['/local']})",
            "new mapboxgl.Map({style:'/local.json'})",
            "player.load('https://cdn.example/x')",
            "$.ajax({url:'https://cdn.example/x'})",
            "$.getJSON('https://cdn.example/x')",
            '<a href="https://cdn.example/x">y</a>'):
        expected = 1 if text.startswith("$.getJSON") else 0
        assert mod._external_load_count(text) == expected, text
