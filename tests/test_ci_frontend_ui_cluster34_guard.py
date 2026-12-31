"""cluster34: unquoted importmap/speculationrules, bracket XHR
open / this['fetch'], navigation.navigate, socket clients by
name, importShim.

fix20-28 and cluster23-33 counted attribute, assignment,
setAttribute, bracket, constructor, network-API, indirect
assignment, Reflect and loader/client-by-name forms, and quoted
type="importmap"/"speculationrules" blocks -- but the unquoted
attribute spelling (type=importmap, valid HTML) mapped and
prerendered off-origin at a measured 0; bracket XHR open
(x['open']('GET', url)) and this['fetch'] loaded like the
dotted forms; navigation.navigate moves the page off-origin
like location.assign; socket.io io()/io.connect, SockJS,
mqtt.connect and Stomp.client connect by name like WebSocket;
importShim loads a module like import() -- all measured 0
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


def test_unquoted_importmap_and_speculation_count():
    mod = _module()
    for text in (
            '<script type=importmap>{"imports":'
            '{"x":"https://cdn.example/x.js"}}</script>',
            '<script type = speculationrules>{"prerender":'
            '[{"urls":["https://cdn.example/x"]}]}</script>',
            '<script type="importmap">{"imports":'
            '{"x":"https://cdn.example/x.js"}}</script>'):
        assert mod._external_load_count(text) == 1, text


def test_bracket_open_this_fetch_and_navigate_count():
    mod = _module()
    for text in (
            "x['open']('GET','https://cdn.example/x')",
            'x["open"]("POST","https://cdn.example/x")',
            "this['fetch']('https://cdn.example/x')",
            "navigation.navigate('https://cdn.example/x')",
            "window.navigation.navigate('https://cdn.example/x')",
            "navigation['navigate']('https://cdn.example/x')"):
        assert mod._external_load_count(text) == 1, text


def test_socket_clients_and_import_shim_count():
    mod = _module()
    for text in (
            "io('https://cdn.example/x')",
            "io.connect('https://cdn.example/x')",
            "new SockJS('https://cdn.example/x')",
            "mqtt.connect('wss://cdn.example/x')",
            "mqtt.connect('https://cdn.example/x')",
            "Stomp.client('wss://cdn.example/x')",
            "importShim('https://cdn.example/x.js')"):
        assert mod._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    mod = _module()
    for text in (
            '<script type=importmap>{"imports":'
            '{"x":"/local.js"}}</script>',
            "x['open']('GET','/local')",
            "this['fetch']('/v1/x')",
            "navigation.navigate('/local')",
            "io('/local')",
            "io.connect('/local')",
            "new SockJS('/local')",
            "mqtt.connect('/local')",
            "importShim('/local.js')",
            '<a href="https://cdn.example/x">nav</a>'):
        assert mod._external_load_count(text) == 0, text
