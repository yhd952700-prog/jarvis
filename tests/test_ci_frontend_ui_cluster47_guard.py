"""cluster47: optional-chain/bracket residual spellings + quoted eager.

_entry_static_imports counted the dotted eager loaders and, since
cluster46, require?.context / require['context'] /
import.meta['glob'] / define?.() / importScripts?.(), but the
residual spellings of the same loaders still measured 0:
import.meta?.glob / ?.['glob'] with eager, a quoted 'eager' key,
require?.['context'/'include'/'resolve'], System?.register /
System['register'] dependency arrays, bracket-global
window['define'] / ['requirejs'] dependency arrays, and
globalThis['importScripts'] / ?.['importScripts']. Lazy forms
(lazy glob, lazy/weak context, System.import, require.ensure)
stay uncounted; 'weak' context loads nothing new, like
resolveWeak (cluster44).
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


def test_optional_chain_bracket_residuals_counted():
    f = _module()._entry_static_imports
    assert f("import.meta?.glob('./x', {eager: true})") == 1
    assert f("import.meta?.['glob']('./x', {eager: true})") == 1
    assert f("require?.['context']('./heavy', true)") == 1
    assert f("require?.['include']('./heavy')") == 1
    assert f("require?.['resolve']('./heavy')") == 1
    assert f("System?.register(['./heavy'], f)") == 1
    assert f("System['register'](['./heavy'], f)") == 1
    assert f("System?.['register'](['./a', './b'], f)") == 2
    assert f("window['define'](['./heavy'], f)") == 1
    assert f("window['requirejs'](['./heavy'], f)") == 1
    assert f("globalThis['importScripts']('./heavy.js')") == 1
    assert f("self?.['importScripts']('./a.js', './b.js')") == 2


def test_quoted_eager_key_counted():
    f = _module()._entry_static_imports
    assert f("import.meta.glob('./x', {'eager': true})") == 1
    assert f('import.meta.glob("./x", {"eager": true})') == 1
    assert f("import.meta.glob('./x', {eager: !0})") == 1


def test_lazy_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("import.meta?.glob('./x')") == 0
    assert f("import.meta.glob('./x', {'eager': false})") == 0
    assert f("require.context('./x', true, /a/, 'lazy')") == 0
    assert f("require.context('./x', true, /a/, 'weak')") == 0
    assert f("System.import('./heavy')") == 0
    assert f("require.ensure(['./heavy'], cb)") == 0
    assert f("define(() => {})") == 0


def test_real_entry_within_budget():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    measured = _module()._entry_static_imports(entry)
    assert measured <= budget["entry_static_imports_max"]
