"""fix42: entry/config dangling forms in frontend guardrails.

RequireJS data-main, SSI include, Stimulus file values, JS
worker/wasm config assignments, Monaco getWorkerUrl, legacy
install/navigation calls, Turbo/htmx local targets and the
remaining manifest keys (sidebar/theme/user_scripts/
dictionaries/default_locale/settings overrides/input
components/file browser/webview/languages) all load local
files without using src/href, so they used to pass silently.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_frontend_guardrails",
    ROOT / "scripts" / "check_frontend_guardrails.py")
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


def test_entry_and_config_forms_are_collected():
    html = (
        '<script data-main="gone-main" src="require.js"></script>'
        '<div data-gallery-src-value="gone.png"'
        ' data-gallery-image-value="gone2.png"></div>'
        '<!--#include file="gone-frag.html" -->'
        '<!--#include virtual="gone-virt.html" -->'
    )
    refs = [ref for ref, _sub, _dir in GUARD._collect_html_refs(html)]
    for expected in ("gone-main.js", "gone.png", "gone2.png",
                     "gone-frag.html", "gone-virt.html"):
        assert expected in refs, expected
    js = (
        "pdfjsLib.GlobalWorkerOptions.workerSrc='gone-worker.js';"
        "Module.wasmBinaryFile='gone.wasm';"
        "const cfg={mainScriptUrlOrBlob:'gone-main.js'};"
        "self.MonacoEnvironment={getWorkerUrl:()=>'gone-m.js'};"
        "window.external.AddSearchProvider('gone.xml');"
        "navigator.mozApps.install('gone.webapp');"
        "navigator.registerContentHandler('text/html',"
        "'gone-handler.html','x');"
        "sidebar.addPanel('x','gone-panel.html');"
        "sidebar.addSearchEngine('gone-engine.xml',"
        "'gone-icon.png','x','y');"
        "InstallTrigger.install({x:'gone.xpi'});"
        "chrome.webstore.install('gone.crx');"
        "document.loadOverlay('gone.xul');"
        "window.openDialog('gone-dialog.html');"
        "Turbo.visit('gone-turbo.html');"
        "htmx.ajax('GET','gone-htmx.html','#x');"
        "cordova.InAppBrowser.open('gone-iab.html');"
        "shell.openExternal('gone-ext.html');"
        "window.showModalDialog('gone-modal.html');"
    )
    js_refs = GUARD._js_literal_refs(js)
    for expected in (
            "gone-worker.js", "gone.wasm", "gone-main.js",
            "gone-m.js", "gone.xml", "gone.webapp",
            "gone-handler.html", "gone-panel.html",
            "gone-engine.xml", "gone-icon.png", "gone.xpi",
            "gone.crx", "gone.xul", "gone-dialog.html",
            "gone-turbo.html", "gone-htmx.html", "gone-iab.html",
            "gone-ext.html", "gone-modal.html"):
        assert expected in js_refs, expected
    # Backend absolute routes and external URLs stay unjudged
    # by _local_target; benign config values are not refs.
    assert GUARD._js_literal_refs(
        "const cfg={workerCount:4};") == []


def test_manifest_remaining_keys_dangle(tmp_path):
    ui2 = tmp_path / "ui2-clean"
    ui2.mkdir()
    manifest = {
        "name": "x",
        "icons": [{"src": "icon.png", "sizes": "192x192"}],
        "sidebar_action": {"default_panel": "gone-panel.html",
                           "default_icon": "gone-icon.png"},
        "theme": {"images": {"theme_frame": "gone-frame.png",
                             "additional_backgrounds":
                                 ["gone-bg.png"]}},
        "user_scripts": {"api_script": "gone-api.js"},
        "dictionaries": {"en": "dictionaries/gone.dic"},
        "default_locale": "en",
        "chrome_settings_overrides": {
            "homepage": "gone-home.html",
            "startup_pages": ["gone-start.html"],
            "search_provider": {"favicon_url": "gone-fav.png"}},
        "input_components": [{"input_view": "gone-input.html",
                              "options_page": "gone-opts.html"}],
        "file_browser_handlers": [
            {"default_icon": "gone-fb.png"}],
        "webview": {"partitions": [
            {"accessible_resources": ["gone-wv.html"]}]},
        "languages": {"en": {"chrome_resources":
                             {"x": "gone-lang.json"}}},
    }
    (ui2 / "icon.png").write_bytes(b"x")
    (ui2 / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    (ui2 / "index.html").write_text(
        '<link rel="manifest" href="manifest.webmanifest">'
        '<!--#include file="gone-ssi.html" -->',
        encoding="utf-8")
    problems = GUARD.check_ui2(ui2)
    joined = "\n".join(problems)
    for expected in (
            "gone-panel.html", "gone-icon.png", "gone-frame.png",
            "gone-bg.png", "gone-api.js", "dictionaries/gone.dic",
            "_locales/en/messages.json", "gone-home.html",
            "gone-start.html", "gone-fav.png", "gone-input.html",
            "gone-opts.html", "gone-fb.png", "gone-wv.html",
            "gone-lang.json", "gone-ssi.html"):
        assert expected in joined, expected
