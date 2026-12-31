"""cluster41: measure_budget scan coverage fail-open family.

Reversed islands markers measured bundle=0, duplicated markers
hid a second bundle in author source, a missing PWA manifest
was silently skipped, and whole shipped surfaces were never
external-scanned: .mjs/.cjs/.webmanifest assets, the
ui2-workbench runtime twin (index.html + assets/), rig text
(rig-engine.js/segment.py/README), and ui2-clean root
*.inline.js. Each measured 0 against the 0 budget.
"""
import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXT = "https://cdn.example/x.js"


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _root(tmp_path, index=None, extra=None, drop=()):
    m = _module()
    r = tmp_path
    (r / "ui2-clean/assets").mkdir(parents=True)
    (r / "ui2-clean/icons").mkdir()
    (r / "ui2-workbench/rig").mkdir(parents=True)
    (r / "frontend/src/workbench").mkdir(parents=True)
    files = {
        "ui2-clean/index.html": index or (
            f"<html>{m.ISLANDS_START}bundle{m.ISLANDS_END}</html>"),
        "ui2-clean/assets/a.js": "x=1",
        "ui2-clean/manifest.webmanifest": "{}",
        "ui2-workbench/manifest.webmanifest": "{}",
        "ui2-workbench/index.html": "<html>twin</html>",
        "ui2-workbench/sw.js": "x=1",
        "frontend/src/workbench/entry.ts": "export {}\n",
    }
    files.update(extra or {})
    for rel, content in files.items():
        if rel in drop:
            continue
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    for name in ("icon-192.png", "icon-512.png",
                 "icon-512-maskable.png"):
        (r / "ui2-clean/icons" / name).write_bytes(b"png")
    (r / "ui2-workbench/rig/r.png").write_bytes(b"png")
    return m, r


def test_baseline_root_measures_clean(tmp_path):
    m, r = _root(tmp_path)
    d = m.measure_budget(r)
    assert d["external_script_or_style_refs_max"] == 0
    assert d["external_font_refs_max"] == 0
    assert d["islands_bundle_raw_bytes"] > 0


def test_reversed_or_duplicated_markers_fail_closed(tmp_path):
    m = _module()
    for i, index in enumerate((
            f"<html>{m.ISLANDS_END}bundle{m.ISLANDS_START}</html>",
            f"<html>{m.ISLANDS_START}b{m.ISLANDS_END}"
            f"{m.ISLANDS_START}b2{m.ISLANDS_END}</html>",
            "<html>no markers</html>")):
        mm, r = _root(tmp_path / str(i), index=index)
        with pytest.raises(ValueError):
            mm.measure_budget(r)


def test_missing_manifest_or_twin_index_fail_closed(tmp_path):
    for i, drop in enumerate((
            ("ui2-clean/manifest.webmanifest",),
            ("ui2-workbench/manifest.webmanifest",),
            ("ui2-workbench/index.html",))):
        m, r = _root(tmp_path / str(i), drop=drop)
        with pytest.raises(ValueError):
            m.measure_budget(r)


def test_unscanned_shipped_surfaces_now_count(tmp_path):
    cases = {
        "ui2-clean/assets/b.mjs": f"import '{EXT}'",
        "ui2-clean/assets/b.cjs": f"require('{EXT}')",
        "ui2-clean/assets/b.webmanifest":
            '{"icons":[{"src":"https://cdn.example/i.png"}]}',
        "ui2-workbench/index.html": f'<script src="{EXT}"></script>',
        "ui2-workbench/assets/c.js": f"import '{EXT}'",
        "ui2-workbench/rig/rig.js": f"import '{EXT}'",
        "ui2-clean/copy.inline.js": f"import '{EXT}'",
    }
    for i, (rel, content) in enumerate(cases.items()):
        m, r = _root(tmp_path / str(i), extra={rel: content})
        d = m.measure_budget(r)
        assert d["external_script_or_style_refs_max"] >= 1, rel


def test_rig_external_font_counts(tmp_path):
    m, r = _root(tmp_path, extra={
        "ui2-workbench/rig/r.css":
            "@font-face{src:url(https://cdn.example/f.woff2)}"})
    d = m.measure_budget(r)
    assert d["external_font_refs_max"] >= 1
    # Mirror/rig @font-face does not double the exact-locked
    # clean-tree shipped_asset_font_face count.
    assert d["shipped_asset_font_face_max_count"] == 0


def test_mjs_chunk_is_lazy_not_non_js(tmp_path):
    m, r = _root(tmp_path, extra={
        "ui2-clean/assets/big.mjs": "x" * 5000})
    d = m.measure_budget(r)
    assert d["lazy_chunk_max_raw_bytes"] == 5000
    assert d["shipped_non_js_asset_max_raw_bytes"] == 0
