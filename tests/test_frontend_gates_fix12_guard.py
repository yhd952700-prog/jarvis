"""fix12: standalone lazy chunks must not reference sibling asset files.

The single-file workbench embeds LAZY_CHUNKS as blob URLs; a chunk that
dynamic-imports "./uPlot.esm-<hash>.js" or resolves its pdf worker via
new URL("./file-preview-pdf.worker.js", import.meta.url) points at a
blob-relative path that does not exist, so the usage chart / PDF preview
die only in the standalone form. build-standalone must embed those
sibling assets into the lazy registry and rewrite the references.
"""
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIBLING = re.compile(
    r'(?:import\(|new URL\()\s*(?:/\*.*?\*/\s*)?"\./([A-Za-z0-9_.-]+\.js)"',
    re.S)


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_build_standalone", ROOT / "ui2-clean" / "build-standalone.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _chunks(mod):
    return {name: (ROOT / "ui2-clean" / "assets" / name).read_text(
        encoding="utf-8") for name in mod.LAZY_CHUNKS}


def test_standalone_expands_sibling_refs_into_registry():
    mod = _module()
    expanded = mod.expand_chunks(_chunks(mod))
    # every lazy chunk present, sibling targets embedded too
    assert set(mod.LAZY_CHUNKS) <= set(expanded)
    for name, code in expanded.items():
        leftovers = SIBLING.findall(code)
        assert not leftovers, f"{name} still references siblings {leftovers}"
    # the two known sibling consumers now read the registry
    assert '__JARVIS_LAZY__["uPlot' in expanded["secondary-islands.js"] or \
        any(n.startswith("uPlot") for n in expanded)
    assert '__JARVIS_LAZY__["file-preview-pdf.worker.js"]' in \
        expanded["file-preview.js"]
    assert "file-preview-pdf.worker.js" in expanded


def test_lazy_registry_accepts_expanded_chunks():
    mod = _module()
    html = mod.lazy_registry(mod.expand_chunks(_chunks(mod)))
    assert "uPlot" in html and "file-preview-pdf.worker.js" in html
