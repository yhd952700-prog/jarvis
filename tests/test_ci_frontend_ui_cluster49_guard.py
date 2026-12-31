"""cluster49: parenthesised/bracket callees + BOM + eager gaps.

_entry_static_imports counted require/define/importScripts/
System.register in dotted and bracket-global spelling, but the
parenthesised callee ((require)('...'), (define)([...]),
(importScripts)('...'), (System.register)([...]),
(require.resolve)('...')), bracket-global require
(window['require']('...') and its AMD deps form), a comment
gap around the eager colon, `export default from '...'` and a
BOM before the first import all pulled into the first-screen
bundle uncounted. Alias assignment (const r = require) stays
uncounted: the variable form is not statically the loader.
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


def test_parenthesised_and_bracket_callees_counted():
    f = _module()._entry_static_imports
    assert f("(require)('./heavy')") == 1
    assert f("window['require']('./heavy')") == 1
    assert f("module['require']('./heavy')") == 1
    assert f("(require.resolve)('./heavy')") == 1
    assert f("(define)(['./heavy'], () => {})") == 1
    assert f("window['require'](['./heavy'], () => {})") == 1
    assert f("(System.register)(['./heavy'], () => {})") == 1
    assert f("(importScripts)('./a.js')") == 1


def test_bom_eager_comment_and_export_default_from_counted():
    f = _module()._entry_static_imports
    assert f("\ufeffimport x from './heavy'") == 1
    assert f("import.meta.glob('./x', {eager/*c*/: true})") == 1
    assert f("import.meta.glob('./x', {eager: /*c*/true})") == 1
    assert f("export default from './heavy'") == 1


def test_lazy_and_alias_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("export default function g() {}") == 0
    assert f("export default x") == 0
    assert f("import.meta.glob('./x', {eager/*c*/: false})") == 0
    assert f("require.ensure(['./heavy'], () => {})") == 0
    assert f("System.import('./heavy')") == 0
    assert f("const r = require; r('./heavy')") == 0
    assert f("import('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
