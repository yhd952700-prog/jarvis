"""fix25: global-prefixed constructors / bracket calls / escaped
slash / notification-media forms.

fix20-24 and cluster23-29 counted the bare constructor, dotted
call and literal-scheme forms, but new window.Worker /
new self.Worker / new globalThis.WebSocket / new (Worker)(...),
bracket calls (window["fetch"], el['setAttribute']('src',...),
location['assign']), fetch.call(window, url), a JSON/JS escaped
slash ("https:\\/\\/cdn..."), Notification/showNotification
icon/image/badge options, navigator.fetchLater and object
classid / applet object attributes all measured 0 against the 0
external budget. Bare open() stays uncounted (ambiguous), local
forms and <a href> navigation stay uncounted.
"""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
B = chr(92)


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_global_prefixed_and_paren_constructors_count():
    mod = _module()
    for text in (
            'new window.Worker("https://cdn.example/x.js")',
            'new self.Worker("https://cdn.example/x.js")',
            'new globalThis.WebSocket("wss://cdn.example")',
            'new window.Audio("https://cdn.example/a.mp3")',
            'new window.Request("https://cdn.example/")',
            'new window.EventSource("https://cdn.example/")',
            'new window.SharedWorker("https://cdn.example/x.js")',
            'new window.WebTransport("https://cdn.example/")',
            'new (Worker)("https://cdn.example/x.js")'):
        assert mod._external_load_count(text) == 1, text


def test_bracket_calls_and_escaped_slash_count():
    mod = _module()
    for text in (
            "el['setAttribute']('src','https://cdn.example/x.js')",
            'window["fetch"]("https://cdn.example/")',
            "self['importScripts']('https://cdn.example/x.js')",
            "location['assign']('https://cdn.example/')",
            "location['replace']('https://cdn.example/')",
            'fetch.call(window,"https://cdn.example/")',
            'fetch("https:' + B + '/' + B + '/cdn.example/")',
            '"url": "https:' + B + '/' + B + '/cdn.example/x"'):
        assert mod._external_load_count(text) == 1, text


def test_notification_fetchlater_and_legacy_attrs_count():
    mod = _module()
    assert mod._external_load_count(
        'new Notification("hi",{icon:"https://cdn.example/i.png"})') == 1
    assert mod._external_load_count(
        'reg.showNotification("hi",'
        '{image:"https://cdn.example/i.png",'
        'badge:"https://cdn.example/b.png"})') == 2
    assert mod._external_load_count(
        'navigator.fetchLater("https://cdn.example/")') == 1
    assert mod._external_load_count(
        '<object classid="https://cdn.example/x"></object>') == 1
    assert mod._external_load_count(
        '<applet object="https://cdn.example/x"></applet>') == 1


def test_local_and_navigation_forms_stay_uncounted():
    mod = _module()
    for text in (
            'new window.Worker("/local.js")',
            'window["fetch"]("/v1/x")',
            "location['assign']('/home')",
            'fetch("' + B + '/v1/x")',
            '<a href="https://example.com/">nav</a>',
            'new Notification("hi",{icon:"/i.png"})'):
        assert mod._external_load_count(text) == 0, text
    # cluster35: bare open is window.open, counted.
    assert mod._external_load_count(
        'open("https://cdn.example/")') == 1
