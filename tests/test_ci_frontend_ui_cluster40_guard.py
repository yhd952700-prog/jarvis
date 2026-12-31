"""cluster40: external-load counting missed whole spelling
families -- ws/wss schemes outside the WebSocket constructor
(turbo-stream-source src, link/img/setAttribute), namespace-
prefixed tags (svg:image, xhtml:img, math:mglyph), esi/xi
include, the xml-stylesheet processing instruction, and
webpack public-path assignment, all measured 0 against the
0 budget.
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


def test_ws_wss_scheme_counts_in_load_contexts():
    f = _module()._external_load_count
    for text in (
            '<turbo-stream-source src="wss://cdn.example/s">'
            '</turbo-stream-source>',
            '<link href="wss://cdn.example/x">',
            '<img src="ws://cdn.example/x">',
            "el.setAttribute('src','wss://cdn.example/s')",
            'new WebSocket("wss://socket.example/ws")'):
        assert f(text) == 1, text
    # navigation stays uncounted whatever the scheme
    assert f('<a href="wss://cdn.example/">nav</a>') == 0
    assert f('<a href="https://cdn.example/">nav</a>') == 0


def test_prefixed_tags_and_include_forms_count():
    f = _module()._external_load_count
    for text in (
            '<svg:image xlink:href="https://cdn.example/x.png"/>',
            '<svg:script href="https://cdn.example/x.js"/>',
            '<svg:use href="//cdn.example/s.svg#i"/>',
            '<xhtml:img src="https://cdn.example/x.png"/>',
            '<html:script src="//cdn.example/x.js"></html:script>',
            '<math:mglyph src="https://cdn.example/g.png"/>',
            '<esi:include src="https://cdn.example/a"/>',
            '<esi:include alt="//cdn.example/b"/>',
            '<xi:include href="https://cdn.example/a.xml"/>',
            '<?xml-stylesheet type="text/xsl" '
            'href="//cdn.example/x.xsl"?>',
            "__webpack_public_path__='https://cdn.example/chunks/'",
            "__webpack_require__.p='https://cdn.example/chunks/'"):
        assert f(text) == 1, text


def test_local_forms_stay_uncounted():
    f = _module()._external_load_count
    for text in (
            '<img src="/local.png">',
            '<svg:image xlink:href="#frag"/>',
            '<esi:include src="/local"/>',
            '<?xml-stylesheet href="local.css"?>',
            "__webpack_public_path__='/chunks/'",
            'fetch("/v1/local")'):
        assert f(text) == 0, text
