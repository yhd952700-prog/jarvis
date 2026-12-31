"""cluster43: eager glob/context pulls + manifest size.

_entry_static_imports counted import/export-from/require
spellings, but eager directory pulls bundle every matched
module into the entry exactly like static imports and
measured 0: import.meta.glob(p, {eager: true}) and
globEager (Vite), require.context(dir, true, re) (webpack,
sync by default). One call hid a whole heavy directory
behind the entry-import budget. Lazy glob and
require.context mode 'lazy' stay uncounted.

The PWA manifests were external-scanned but never sized:
a multi-MB manifest shipped outside every budget key.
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


def test_eager_glob_and_context_counted():
    f = _module()._entry_static_imports
    assert f("const x = import.meta.glob('./heavy/*.tsx',"
             " {eager: true})") == 1
    assert f("const x = import.meta.glob(['./a', './b'],"
             " { eager: true, import: 'default' })") == 1
    assert f("const x = import.meta.globEager('./heavy/*.tsx')") == 1
    assert f("const x = require.context('./heavy', true,"
             " /\\.tsx$/)") == 1
    assert f("const x = require.context('./heavy', true,"
             " /\\.tsx$/, 'sync')") == 1
    assert f("import a from './a'\n"
             "const x = import.meta.glob('./h/*',"
             " {eager: true})") == 2


def test_lazy_glob_and_context_not_counted():
    f = _module()._entry_static_imports
    assert f("const x = import.meta.glob('./heavy/*.tsx')") == 0
    assert f("const x = import.meta.glob('./heavy/*.tsx',"
             " {eager: false})") == 0
    assert f("const x = require.context('./heavy', true,"
             " /\\.tsx$/, 'lazy')") == 0
    assert f("export {}\n") == 0


def _root(tmp_path, extra=None):
    m = _module()
    r = tmp_path
    (r / "ui2-clean/assets").mkdir(parents=True)
    (r / "ui2-clean/icons").mkdir()
    (r / "ui2-workbench/rig").mkdir(parents=True)
    (r / "frontend/src/workbench").mkdir(parents=True)
    files = {
        "ui2-clean/index.html":
            f"<html>{m.ISLANDS_START}bundle{m.ISLANDS_END}</html>",
        "ui2-clean/assets/a.js": "x=1",
        "ui2-clean/manifest.webmanifest": "{}",
        "ui2-workbench/manifest.webmanifest": "{}",
        "ui2-workbench/index.html": "<html>twin</html>",
        "ui2-workbench/sw.js": "x=1",
        "ui2-workbench/rig/r.js": "x=1",
        "frontend/src/workbench/entry.ts": "export {}\n",
    }
    files.update(extra or {})
    for rel, content in files.items():
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png",
                 "icon-512-maskable.png"):
        (r / "ui2-clean/icons" / name).write_bytes(b"PNG")
    return m, r


def test_manifest_sized(tmp_path):
    m, r = _root(tmp_path, {
        "ui2-workbench/manifest.webmanifest": "x" * 5000,
    })
    measured = m.measure_budget(r)
    assert measured["manifest_max_bytes"] == 5000


def test_budget_key_registered():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    assert budget["manifest_max_bytes"] == 670
