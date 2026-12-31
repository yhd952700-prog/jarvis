"""cluster26: JSON-block / connection external forms must count.

Earlier clusters counted tag attributes, dynamic import, the
network APIs, form submission and assignment forms. Still
measured 0 against the 0 external budget: importmap and
speculationrules script bodies (JSON mapping module names /
prerender targets to external URLs -- the tag itself has no src),
<meta http-equiv=refresh> auto-navigation, new WebTransport(),
RTC iceServers stun/turn urls, CSS image-set() bare-string
candidates, and a JSON "src": "https://..." (PWA manifest icons).
The manifests also sit at the tree roots outside assets/, so
measure_budget never scanned them at all.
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


def test_external_json_and_connection_forms_count():
    fg = _module()
    cases = [
        ('<script type="importmap">'
         '{"imports":{"x":"https://cdn.example/x.js"}}</script>', 1),
        ('<script type="importmap">{"imports":'
         '{"x":"https://cdn.example/x.js","y":"//cdn.example/y.js"}}'
         '</script>', 2),
        ('<script type="speculationrules">'
         '{"prerender":[{"urls":["https://evil.example/"]}]}</script>', 1),
        '<meta http-equiv="refresh" content="0; url=https://evil.example/">',
        '<meta content="5;URL=//evil.example/" http-equiv="refresh">',
        'new WebTransport("https://evil.example/wt")',
        '({iceServers:[{urls:"stun:stun.example:19302"}]})',
        ('({iceServers:[{urls:["turn:turn.example:3478",'
         '"turns:turn.example:5349"]}]})', 2),
        ('.a{background:image-set("https://cdn.example/a.png" 1x,'
         ' "//cdn.example/b.png" 2x)}', 2),
        '{"icons":[{"src":"https://cdn.example/i.png"}]}',
    ]
    for case in cases:
        text, want = case if isinstance(case, tuple) else (case, 1)
        assert fg._external_load_count(text) == want, text


def test_local_forms_stay_uncounted():
    fg = _module()
    cases = [
        '<script type="importmap">{"imports":{"x":"./x.js"}}</script>',
        '<meta property="og:url" content="https://example.com/page">',
        '.a{background:image-set("/a.png" 1x)}',
        '{"icons":[{"src":"icons/icon-192.png"}]}',
        'fetch("/v1/health")',
        '<a href="https://example.com/">nav</a>',
    ]
    for text in cases:
        assert fg._external_load_count(text) == 0, text


def test_manifests_are_scanned(tmp_path):
    fg = _module()
    root = tmp_path
    (root / "ui2-clean/assets").mkdir(parents=True)
    (root / "ui2-clean/icons").mkdir()
    (root / "ui2-workbench/rig").mkdir(parents=True)
    (root / "frontend/src/workbench").mkdir(parents=True)
    (root / "ui2-clean/index.html").write_text(
        fg.ISLANDS_START + fg.ISLANDS_END, encoding="utf-8")
    (root / "frontend/src/workbench/entry.ts").write_text(
        "", encoding="utf-8")
    (root / "ui2-clean/assets/a.js").write_text("", encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png",
                 "icon-512-maskable.png"):
        (root / "ui2-clean/icons" / name).write_bytes(b"x")
    (root / "ui2-workbench/sw.js").write_text("", encoding="utf-8")
    (root / "ui2-workbench/rig/r.glb").write_bytes(b"x")
    (root / "ui2-clean/manifest.webmanifest").write_text(
        '{"icons":[{"src":"https://cdn.example/i.png"}]}',
        encoding="utf-8")
    (root / "ui2-workbench/manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (root / "ui2-workbench/index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    measured = fg.measure_budget(root)
    assert measured["external_script_or_style_refs_max"] == 1
