"""cluster33: bound URL / qualified Reflect / require string /
client-by-name / config-object URL / loader-by-name forms.

fix20-27 and cluster23-32 counted attribute, assignment,
setAttribute, bracket, constructor, network-API, indirect
assignment, Reflect.apply/construct (bare callee) and
loader-by-name forms, but fetch.bind(null, url) binds the URL
for a later call (only bind(...)(url) counted);
Reflect.apply(window.fetch, ...) / Reflect.construct(
window.Worker, [...]) qualify the callee; requirejs with a single external string loads that module
(only the AMD array form counted; fix28 covered require()); got / superagent / needle
are HTTP clients by name like axios/ky, needle(method, url),
undici.request and http.get / https.get fetch by name too; an
axios/got config object ({url: ...}) carries the URL with no
string first argument (bare url: props stay uncounted, shipped
index uses url: for a download link); loadjs / $script are
script loaders by name like getScript -- all measured 0
against the 0 external budget. Local forms stay uncounted.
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


def test_bound_url_and_qualified_reflect_count():
    mod = _module()
    for text in (
            "fetch.bind(null,'https://cdn.example/x')()",
            "const f=fetch.bind(window,'https://cdn.example/x');f()",
            "sendBeacon.bind(navigator,'https://cdn.example/x')()",
            "Reflect.apply(navigator.fetchLater,navigator,"
            "['https://cdn.example/x'])",
            "Reflect.apply(navigator.sendBeacon,navigator,"
            "['https://cdn.example/x'])",
            "Reflect.construct(window.Worker,"
            "['https://cdn.example/x.js'])",
            "Reflect.construct(globalThis.WebSocket,"
            "['wss://cdn.example/x'])"):
        assert mod._external_load_count(text) == 1, text


def test_require_string_and_clients_by_name_count():
    mod = _module()
    for text in (
            "requirejs('https://cdn.example/x.js')",
            "got('https://cdn.example/x')",
            "got.get('https://cdn.example/x')",
            "superagent.get('https://cdn.example/x')",
            "needle.get('https://cdn.example/x')",
            "needle('get','https://cdn.example/x')",
            "undici.request('https://cdn.example/x')",
            "https.get('https://cdn.example/x')",
            "http.get('https://cdn.example/x')"):
        assert mod._external_load_count(text) == 1, text


def test_config_object_and_loaders_by_name_count():
    mod = _module()
    for text in (
            "axios({url:'https://cdn.example/x'})",
            "axios.request({url:'https://cdn.example/x'})",
            "got({url:'https://cdn.example/x'})",
            "loadjs('https://cdn.example/x.js')",
            "loadjs(['https://cdn.example/x.js'])",
            "$script('https://cdn.example/x.js')"):
        assert mod._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    mod = _module()
    for text in (
            "fetch.bind(null,'/v1/x')()",
            "Reflect.apply(navigator.fetchLater,navigator,['/v1/x'])",
            "Reflect.construct(window.Worker,['/x.js'])",
            "require('./local.js')",
            "got('/v1/x')",
            "superagent.get('/v1/x')",
            "needle('get','/v1/x')",
            "undici.request('/v1/x')",
            "https.get('/v1/x')",
            "axios({url:'/v1/x'})",
            "loadjs('/x.js')",
            # Bare url: prop is a download link in shipped index.
            "const o={url:'https://example.com/download'}"):
        assert mod._external_load_count(text) == 0, text
