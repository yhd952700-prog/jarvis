"""fix18: external refs and scene names must not bypass the gates.

The budget for external script/style/font refs is 0, but the old
regex only counted src="https://..." with no spaces around '=':
protocol-relative //cdn, src = "...", unquoted src=https://... and
CSS @import all measured 0, so an external dependency could ship
while the gate stayed green. Separately, validate_manifest accepted
scene names like ../../evil, which capture/update_baseline turn into
screenshot paths outside the baseline directory.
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


def _measure(mod, tmp_path, html):
    root = tmp_path
    (root / "ui2-clean" / "assets").mkdir(parents=True, exist_ok=True)
    (root / "ui2-clean" / "icons").mkdir(parents=True, exist_ok=True)
    (root / "frontend" / "src" / "workbench").mkdir(parents=True, exist_ok=True)
    (root / "ui2-clean" / "assets" / "x.js").write_text("x")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (root / "ui2-clean" / "icons" / name).write_bytes(b"x")
    (root / "frontend" / "src" / "workbench" / "entry.ts").write_text("")
    (root / "ui2-workbench" / "rig").mkdir(parents=True, exist_ok=True)
    (root / "ui2-workbench" / "sw.js").write_text("x")
    (root / "ui2-workbench" / "rig" / "x.bin").write_bytes(b"x")
    # measure_budget fail-closed on missing PWA manifests /
    # twin index (cluster26/43): fixture must carry them.
    for tree in ("ui2-clean", "ui2-workbench"):
        (root / tree / "manifest.webmanifest").write_text("{}")
    (root / "ui2-workbench" / "index.html").write_text("<html></html>")
    (root / "ui2-clean" / "index.html").write_text(
        html + mod.ISLANDS_START + mod.ISLANDS_END, encoding="utf-8")
    return mod.measure_budget(root)


def test_external_ref_forms_all_counted(tmp_path):
    mod = _module()
    forms = [
        '<script src="//cdn.example.com/x.js"></script>',
        '<script src = "https://cdn.example.com/x.js"></script>',
        "<script src='https://cdn.example.com/x.js'></script>",
        "<script src=https://cdn.example.com/x.js></script>",
        '<link href="//cdn.example.com/x.css" rel="stylesheet">',
        '<style>@import url(https://fonts.example.com/x.css);</style>',
        '<style>@import "//fonts.example.com/x.css";</style>',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] >= 1, form
    font = _measure(
        mod, tmp_path,
        "<style>@font-face{src:url(//cdn.example.com/f.woff2)}</style>")
    assert font["external_font_refs_max"] >= 1
    # Local refs stay uncounted.
    local = _measure(
        mod, tmp_path,
        '<script src="assets/x.js"></script>'
        '<link href="icons/icon-192.png" rel="icon">')
    assert local["external_script_or_style_refs_max"] == 0
    assert local["external_font_refs_max"] == 0


def test_scene_names_must_be_safe_filenames():
    mod = _module()
    scenes = [{"name": name, "width": w, "height": h,
               **({"click_text": c} if c else {})}
              for name, (w, h, c) in mod.REQUIRED_SCENES.items()]
    for bad in ("../../evil", "a/b", "..", "", ".hidden", "a b"):
        manifest = {"threshold": 0.001, "delta": 8,
                    "scenes": scenes + [{"name": bad, "width": 10,
                                         "height": 10}]}
        manifest["files"] = {s["name"] + ".png": "0" * 64
                             for s in manifest["scenes"]}
        assert mod.validate_manifest(manifest), bad
    manifest = {"threshold": 0.001, "delta": 8, "scenes": scenes}
    manifest["files"] = {s["name"] + ".png": "0" * 64 for s in scenes}
    assert mod.validate_manifest(manifest) == []
