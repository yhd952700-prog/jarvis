"""cluster28: SW registration + remaining load-attribute forms count.

Earlier clusters counted tag src/href, network APIs, form
submission, .src/.href/.poster/.action assignment and
setAttribute('src'|'href'|'poster'|'action'|'formaction').
Still measured 0 against the 0 external budget:
serviceWorker.register() fetching/installing code off-origin,
data/background/manifest/codebase/archive/ping via setAttribute,
property assignment, or object/applet/html attributes, an
msapplication tile/config meta, and a comment between from and
an import/export specifier.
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


def test_sw_and_remaining_load_forms_count():
    fg = _module()
    cases = [
        'navigator.serviceWorker.register("https://cdn.example/sw.js")',
        'navigator.serviceWorker.register("//cdn.example/sw.js")',
        'el.setAttribute("data", "https://cdn.example/x.swf")',
        'el.setAttribute("background", "https://cdn.example/bg.png")',
        'a.setAttribute("ping", "https://cdn.example/track")',
        'el.setAttribute("manifest", "https://cdn.example/app.appcache")',
        'el.setAttribute("codebase", "https://cdn.example/")',
        'obj.data = "https://cdn.example/x.swf"',
        'el.background = "https://cdn.example/bg.png"',
        '<object codebase="https://cdn.example/"></object>',
        '<applet archive="https://cdn.example/x.jar"></applet>',
        '<html manifest="https://cdn.example/app.appcache">',
        ('<meta name="msapplication-TileImage" '
         'content="https://cdn.example/tile.png">'),
        ('<meta name="msapplication-config" '
         'content="https://cdn.example/browserconfig.xml">'),
        'import x from /*c*/ "https://cdn.example/x.js";',
        'export * from /*c*/ "https://cdn.example/x.js";',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 1, text


def test_local_forms_stay_uncounted():
    fg = _module()
    cases = [
        'navigator.serviceWorker.register("/sw.js")',
        'el.setAttribute("data", "/local/x.swf")',
        'obj.data = "/local/x.swf"',
        '<object codebase="/local/"></object>',
        '<html manifest="/app.appcache">',
        '<meta name="msapplication-TileImage" content="/tile.png">',
        'import x from /*c*/ "./local.js";',
        'export * from /*c*/ "./local.js";',
        '<a href="https://example.com/">nav</a>',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 0, text
    # cluster38 superseded the og:image local expectation: share
    # images are fetched by crawlers/previewers, so they count.
    assert fg._external_load_count(
        '<meta property="og:image" content="https://cdn.example/og.png">'
    ) == 1


def test_combined_forms_sum():
    fg = _module()
    text = ('navigator.serviceWorker.register("https://cdn.example/sw.js");'
            '<object codebase="https://cdn.example/"></object>')
    assert fg._external_load_count(text) == 2
