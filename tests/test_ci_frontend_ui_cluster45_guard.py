"""cluster45: AMD define/requirejs + importScripts pulls.

_entry_static_imports counted static import/export-from/
require, eager glob/context (cluster43) and webpackMode
eager dynamic import (cluster44), but AMD define()/
requirejs() dependency arrays load eagerly when the entry
module runs and measured 0, as did synchronous worker
importScripts(). System.import() is a lazy runtime load
and stays uncounted; a factory with no dependency array
pulls nothing.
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


def test_amd_dependency_arrays_counted():
    f = _module()._entry_static_imports
    assert f("define(['./heavy'], () => {})") == 1
    assert f("define('x', ['./a', './b'], () => {})") == 2
    assert f('requirejs(["./heavy"], () => {})') == 1
    assert f("import a from './a'\n"
             "define(['./heavy'], () => {})") == 2


def test_no_dependency_array_not_counted():
    f = _module()._entry_static_imports
    assert f("define(() => {})") == 0
    assert f("define('x', () => { const a = ['./no']; })") == 0
    assert f("System.import('./heavy')") == 0


def test_import_scripts_counted():
    f = _module()._entry_static_imports
    assert f("importScripts('./heavy.js');") == 1
    assert f("importScripts('./a.js', './b.js');") == 2


def test_real_entry_within_budget():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    measured = _module()._entry_static_imports(entry)
    assert measured <= budget["entry_static_imports_max"]
