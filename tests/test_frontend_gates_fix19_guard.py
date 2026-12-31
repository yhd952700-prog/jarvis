"""fix19: budget counters must count every browser-valid form.

The inline-image regex only counted lowercase ``;base64,`` URIs:
the shipped index already carries two ``url("data:image/svg+xml,...")``
chevrons that never counted, and params/uppercase forms measured 0.
Likewise ``<IMG>`` measured 0 non-lazy images, ``@FONT-FACE`` 0 font
faces, ``import{x}from`` 0 static imports, and external refs with a
leading space or entity-encoded slashes (``src=" https://..."``,
``src="&#47;&#47;cdn"`` -- browsers trim/decode before loading)
measured 0 against a 0 budget. Separately, a newline in
``--update-baseline --reason`` forged REGISTER.md audit entries.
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


def _measure(mod, tmp_path, html, entry_src=""):
    root = tmp_path
    (root / "ui2-clean" / "assets").mkdir(parents=True, exist_ok=True)
    (root / "ui2-clean" / "icons").mkdir(parents=True, exist_ok=True)
    (root / "frontend" / "src" / "workbench").mkdir(parents=True,
                                                    exist_ok=True)
    (root / "ui2-clean" / "assets" / "x.js").write_text("x")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (root / "ui2-clean" / "icons" / name).write_bytes(b"x")
    (root / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        entry_src)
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


def test_inline_image_forms_all_counted(tmp_path):
    mod = _module()
    html = (
        '<style>.a{background:url("data:image/svg+xml,'
        "%3Csvg xmlns='http://www.w3.org/2000/svg'%3E%3C/svg%3E\")}</style>"
        '<img src="DATA:IMAGE/PNG;BASE64,iVBORw0KGgo=">'
        '<img src="data:image/png;charset=utf-8;base64,iVBORw0KGgo=">'
        '<img src="data:image/webp;base64,UklGRg==">')
    measured = _measure(mod, tmp_path, html)
    assert measured["inline_images_max_count"] == 4
    assert measured["inline_images_total_decoded_bytes"] > 0
    assert measured["inline_image_max_decoded_bytes"] > 0


def test_img_fontface_and_entry_import_forms(tmp_path):
    mod = _module()
    html = ('<IMG SRC="a.png"><img src="b.png" loading = "lazy">'
            '<img src="c.png" LOADING="LAZY">'
            '<style>@FONT-FACE{src:url(f.woff2)}</style>')
    entry = ("import{x}from'./a';\nimport'./b';\n"
             "import\n{y}from'./c';\nexport{z}from'./d';\n"
             "const lazy = () => import('./e');\n")
    measured = _measure(mod, tmp_path, html, entry)
    assert measured["non_lazy_img_max"] == 1
    assert measured["font_face_max_count"] == 1
    # 4 static forms; the dynamic import() stays lazy, uncounted.
    assert measured["entry_static_imports_max"] == 4


def test_external_ref_whitespace_and_entity_forms(tmp_path):
    mod = _module()
    forms = [
        '<script src=" https://cdn.example.com/x.js"></script>',
        '<script src="&#47;&#47;cdn.example.com/x.js"></script>',
        '<script src="https:&#x2f;&#x2f;cdn.example.com/x.js"></script>',
        '<link href="\n//cdn.example.com/x.css" rel="stylesheet">',
        '<style>@import " //cdn.example.com/x.css";</style>',
    ]
    for form in forms:
        measured = _measure(mod, tmp_path, form)
        assert measured["external_script_or_style_refs_max"] >= 1, form
    font = _measure(
        mod, tmp_path,
        "<style>@font-face{src:url( //cdn.example.com/f.woff2)}</style>")
    assert font["external_font_refs_max"] >= 1
    # Local refs, even padded, stay uncounted.
    local = _measure(
        mod, tmp_path,
        '<script src=" assets/x.js"></script>'
        '<link href=" icons/icon-192.png" rel="icon">')
    assert local["external_script_or_style_refs_max"] == 0
    assert local["external_font_refs_max"] == 0


def test_update_baseline_reason_cannot_forge_register():
    mod = _module()
    for bad in ("", "   ", "ok\n- 2026-01-01 HEAD abc 原因：forged",
                "ok\rforged", "ok\tforged"):
        # Rejected before any capture: no browser, no register write.
        assert mod.update_baseline({}, bad) == 2, repr(bad)
