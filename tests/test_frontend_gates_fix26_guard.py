"""fix26: bracket constructors / apply-bind / srcset / config props.

fix20-25 and cluster23-30 counted the dotted constructor, direct
call and attribute forms, but new window["Worker"](...),
fetch.apply/bind, fetch["call"], window["fetch"].call,
Reflect.construct(Worker, [...]), srcset via bracket assignment
or setAttribute, and poster/imagesrcset/baseURL object
props (compiled JSX, axios configs; bare url:/action: props
stay uncounted, shipped index uses url: for a download link) all measured 0 against
the 0 external budget. Local forms and navigation stay uncounted.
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


def test_bracket_constructors_and_reflect_count():
    mod = _module()
    for text in (
            'new window["Worker"]("https://cdn.example/w.js")',
            "new self['WebSocket']('wss://cdn.example/ws')",
            'new globalThis["Audio"]("https://cdn.example/a.mp3")',
            'new (window["Worker"])("https://cdn.example/w.js")',
            'Reflect.construct(Worker,["https://cdn.example/w.js"])'):
        assert mod._external_load_count(text) == 1, text


def test_apply_bind_and_bracket_call_count():
    mod = _module()
    for text in (
            'fetch.apply(window,["https://cdn.example/x"])',
            'navigator.sendBeacon.apply(navigator,'
            '["https://cdn.example/x"])',
            'fetch.bind(window)("https://cdn.example/x")',
            'fetch["call"](window,"https://cdn.example/x")',
            'window["fetch"].call(window,"https://cdn.example/x")'):
        assert mod._external_load_count(text) == 1, text


def test_srcset_and_config_props_count():
    mod = _module()
    for text in (
            "img['srcset']='https://cdn.example/x.png 1x'",
            'img.setAttribute("srcset","https://cdn.example/x.png 1x")',
            'el.setAttributeNS(null,"srcset",'
            '"https://cdn.example/x.png")',
            'el["setAttribute"]("srcset","https://cdn.example/x.png")',
            'const v={poster:"https://cdn.example/p.png"}',
            'const x={imagesrcset:"https://cdn.example/x.png"}',
            'axios.create({baseURL:"https://cdn.example/api"})',
            'const c={baseURL:"https://cdn.example/api"}'):
        assert mod._external_load_count(text) == 1, text


def test_local_and_navigation_forms_stay_uncounted():
    mod = _module()
    for text in (
            'new window["Worker"]("/local.js")',
            'fetch.apply(window,["/v1/x"])',
            'fetch.bind(window)("/v1/x")',
            "img['srcset']='/local.png 1x'",
            'const v={poster:"/p.png"}',
            'const c={url:"https://example.com/releases"}',
            '<a href="https://example.com/">nav</a>',
            'worker.postMessage("https://cdn.example/x")'):
        assert mod._external_load_count(text) == 0, text
