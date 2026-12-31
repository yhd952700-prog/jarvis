"""cluster23: namespace re-export and importScripts must count.

The entry static-import budget missed
`export * as ns from "./heavy"` -- a namespace re-export pulls
the module into the first-screen bundle exactly like
`export * from`, but the pattern required `from` right after
`*`, so it measured 0. fix20's external-load counter likewise
counted dynamic import("https://...") but not
importScripts("//cdn/..."), the worker form of the same
external code load, against the 0 external budget.
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_root(tmp_path, chunk="", entry=""):
    (tmp_path / "ui2-clean" / "icons").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "assets").mkdir(parents=True)
    (tmp_path / "frontend" / "src" / "workbench").mkdir(parents=True)
    (tmp_path / "ui2-workbench" / "rig").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "index.html").write_text(
        "/*__JARVIS_ISLANDS_START__*/x/*__JARVIS_ISLANDS_END__*/",
        encoding="utf-8")
    (tmp_path / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        entry, encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (tmp_path / "ui2-clean" / "icons" / name).write_bytes(b"x" * 10)
    (tmp_path / "ui2-clean" / "assets" / "chunk.js").write_text(
        chunk or "x", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "sw.js").write_bytes(b"x" * 40)
    (tmp_path / "ui2-workbench" / "rig" / "base.png").write_bytes(b"x" * 50)
    # cluster26/43: measure_budget fail-closes on missing PWA
    # manifests / workbench twin index; synthetic root carries them.
    (tmp_path / "ui2-clean" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    return tmp_path


def test_namespace_reexport_counts_as_entry_pull(tmp_path):
    root = _synthetic_root(
        tmp_path,
        entry=('export * as ns from "./heavy";\n'
               'export * from "./also-heavy";\n'
               'export type * as tns from "./types";\n'))
    measured = _module().measure_budget(root)
    assert measured["entry_static_imports_max"] == 2


def test_import_scripts_external_counts(tmp_path):
    root = _synthetic_root(
        tmp_path,
        chunk=('importScripts("//cdn.example/a.js");'
               'importScripts("https://cdn.example/b.js");'
               'importScripts("./local.js");'))
    measured = _module().measure_budget(root)
    assert measured["external_script_or_style_refs_max"] == 2


def test_shipped_budgets_still_zero_external():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    assert budget["external_script_or_style_refs_max"] == 0
