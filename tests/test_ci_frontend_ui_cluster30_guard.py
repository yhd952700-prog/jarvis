"""cluster30: qualified-constructor / cache.add / concat load
forms count as external; entry same-line imports count.

Earlier clusters counted tag src/href, network APIs, form
submission, property assignment, setAttribute, importmap and
entity/JS/CSS-escape spellings. Still measured 0 against the 0
external budget: a quoted ">" before background=, Cache API
cache.add (addAll was fix24), qualified constructors
(new window.Worker / self.WebSocket / globalThis.EventSource /
window.Audio / self.Request), the unquoted src: object prop
compiled JSX/bundles emit, a literal split across concatenated
strings (fetch("https:" + "//cdn/x")), axios by name, and a
manifest start_url. Entry static-import counting counted one
per line, so a second import/export-from after ';' on the same
line pulled its module uncounted.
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


def test_notation_load_forms_count():
    fg = _module()
    cases = [
        '<td title="a>b" background="https://cdn.example/x.png">',
        'cache.add("https://cdn.example/x.js")',
        'new window.Worker("https://cdn.example/w.js")',
        'new self.WebSocket("wss://cdn.example/x")',
        'new globalThis.EventSource("https://cdn.example/x")',
        'new window.Audio("https://cdn.example/a.mp3")',
        'new self.Request("https://cdn.example/x")',
        'jsx("img",{src:"https://cdn.example/x.png"})',
        'fetch("https:" + "//cdn.example/x")',
        'el.src = "https://" + "cdn.example/x.png"',
        'axios.get("https://cdn.example/x")',
        'axios("https://cdn.example/x")',
        '{"start_url":"https://cdn.example/"}',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    fg = _module()
    cases = [
        '<td title="a>b" background="/local.png">',
        'cache.add("/local/x.js")',
        'new window.Worker("/local/w.js")',
        'jsx("img",{src:"/local.png"})',
        'jsx("a",{href:"https://example.com/docs"})',
        'fetch("/v1/" + "items")',
        'axios.get("/v1/items")',
        'seen.add("https://example.com/docs")',
        '{"start_url":"/"}',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 0, text
    # fix29 superseded the scheme-only local expectation:
    # fetch('https:' + host) completes off-origin at runtime.
    assert fg._external_load_count('fetch("https:" + host)') == 1


def test_entry_same_line_forms_count():
    fg = _module()
    assert fg._entry_static_imports(
        'import a from "./a"; import b from "./b";\n') == 2
    assert fg._entry_static_imports(
        'import "./a";import "./b";\n') == 2
    assert fg._entry_static_imports(
        'export {a} from "./a"; export {b} from "./b";\n') == 2
    assert fg._entry_static_imports(
        'import a from "./a";\nimport b from "./b";\n') == 2
    assert fg._entry_static_imports(
        'import a from "./a"; import type {B} from "./b";\n') == 1
    assert fg._entry_static_imports(
        'import type {A} from "./a";\n') == 0
