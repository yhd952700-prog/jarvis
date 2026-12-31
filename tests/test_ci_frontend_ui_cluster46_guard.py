"""cluster46: AMD require/System.register deps + spelling forms.

_entry_static_imports counted AMD define()/requirejs()
dependency arrays (cluster45) but plain AMD require([...], cb)
and System.register([...], ...) measured 0, as did the
deprecated import.meta.globEagerDefault alias and the
optional-chain / bracket-access spellings of the eager
loaders cluster43-45 counted (require?.context,
require['context'], import.meta['glob'] eager, define?.([...]),
importScripts?.(), require?.include/resolve). Lazy forms
(require.ensure async chunk, System.import, lazy glob/context)
stay uncounted.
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


def test_amd_require_and_system_register_counted():
    f = _module()._entry_static_imports
    assert f("require(['./heavy'], cb)") == 1
    assert f("require(['./a', './b'], cb)") == 2
    assert f("System.register(['./heavy'], function () {})") == 1
    assert f("require('./heavy')") == 1


def test_optional_chain_and_bracket_spellings_counted():
    f = _module()._entry_static_imports
    assert f("require?.context('./heavy', true)") == 1
    assert f("require['context']('./heavy', true)") == 1
    assert f("import.meta.globEagerDefault('./heavy/*.ts')") == 1
    assert f("import.meta['glob']('./x', {eager: true})") == 1
    assert f("import.meta.glob?.('./x', {eager: true})") == 1
    assert f("define?.(['./heavy'], f)") == 1
    assert f("importScripts?.('./heavy.js')") == 1
    assert f("require?.include('./heavy')") == 1
    assert f("require?.resolve('./heavy')") == 1


def test_lazy_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("require.ensure(['./heavy'], cb)") == 0
    assert f("System.import('./heavy')") == 0
    assert f("import.meta.glob('./x')") == 0
    assert f("require.context('./x', true, /a/, 'lazy')") == 0
    assert f("define(() => {})") == 0


def test_real_entry_within_budget():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    measured = _module()._entry_static_imports(entry)
    assert measured <= budget["entry_static_imports_max"]
