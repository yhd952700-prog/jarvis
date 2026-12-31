"""fix27: optional chaining / parenthesised callee / self.open /
WebSocketStream / srcset prop / manifest action / classid.

fix20-26 and cluster23-30 counted the dotted call, bracket call
and attribute forms, but fetch?.(...), serviceWorker?.register,
window?.["fetch"], (fetch)(...), self/top/parent.open,
new WebSocketStream("wss://..."), a srcset object prop, a
manifest share_target "action": target and .classid assignment
all measured 0 against the 0 external budget; entry
require?.("./heavy") likewise escaped the static-import count.
Local forms and navigation stay uncounted.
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


def test_optional_chaining_counts():
    mod = _module()
    for text in (
            'fetch?.("https://cdn.example/x")',
            'window.fetch?.("https://cdn.example/x")',
            'navigator.serviceWorker?.register('
            '"https://cdn.example/sw.js")',
            'cache?.add("https://cdn.example/x")',
            'window?.open("https://cdn.example/x")',
            'window?.["fetch"]("https://cdn.example/x")',
            'el.setAttribute?.("src","https://cdn.example/x")',
            'location.assign?.("https://cdn.example/x")',
            'axios?.get("https://cdn.example/x")'):
        assert mod._external_load_count(text) == 1, text


def test_parenthesised_and_window_alias_open_count():
    mod = _module()
    for text in (
            '(fetch)("https://cdn.example/x")',
            '(window.open)("https://cdn.example/x")',
            'self.open("https://cdn.example/x")',
            'top.open("https://cdn.example/x")',
            "parent['open']('https://cdn.example/x')"):
        assert mod._external_load_count(text) == 1, text


def test_websocket_stream_srcset_action_classid_count():
    mod = _module()
    for text in (
            'new WebSocketStream("wss://cdn.example/x")',
            "new self['WebSocketStream']('wss://cdn.example/x')",
            'Reflect.construct(WebSocketStream,'
            '["wss://cdn.example/x"])',
            'x={srcset:"https://cdn.example/a.png"}',
            '{"share_target":{"action":"https://cdn.example/share"}}',
            '{"srcset":"https://cdn.example/a.png"}',
            'obj.classid="https://cdn.example/x"'):
        assert mod._external_load_count(text) == 1, text


def test_entry_optional_require_counts():
    mod = _module()
    assert mod._entry_static_imports(
        'const x = require?.("./heavy")') == 1


def test_local_and_navigation_forms_stay_uncounted():
    mod = _module()
    for text in (
            'fetch?.("/v1/x")',
            '(fetch)("/v1/x")',
            'self.open("/local")',
            'x={srcset:"/a.png"}',
            'const c={url:"https://example.com/releases"}',
            '<a href="https://example.com/">nav</a>',
            'const v=a?.b; fetch("/v1/x")'):
        assert mod._external_load_count(text) == 0, text
