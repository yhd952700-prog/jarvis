"""cluster54: bracket-access key spelling pulls.

_entry_static_imports knew only the tight quoted bracket form
(window['require'], require['context']), so a template literal
key (window[`require`], require[`context`], import.meta[`glob`],
System[`register`], require[`call`], Reflect[`apply`],
Function[`prototype`]) and whitespace/comment gaps inside the
brackets (window[ 'require' ], require[/*c*/'context']) -- the
same member access -- all read 0. Lazy context/glob,
resolveWeak, require.ensure, a bare bind and unknown keys stay
uncounted.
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


def test_template_literal_bracket_keys_counted():
    f = _module()._entry_static_imports
    assert f("window[`require`]('./heavy')") == 1
    assert f("window[`define`](['./a'])") == 1
    assert f("window[`requirejs`](['./a', './b'])") == 2
    assert f("globalThis[`importScripts`]('./x.js')") == 1
    assert f("require[`context`]('./x', true)") == 1
    assert f("require[`include`]('./heavy')") == 1
    assert f("require[`resolve`]('./heavy')") == 1
    assert f("import.meta[`glob`]('./x/*', {eager: true})") == 1
    assert f("import.meta[`globEager`]('./x/*')") == 1
    assert f("System[`register`](['./a'], () => {})") == 1
    assert f("require[`call`](null, './heavy')") == 1
    assert f("require[`apply`](null, ['./heavy'])") == 1
    assert f("require[`bind`](null, './heavy')()") == 1
    assert f("Reflect[`apply`](require, null, ['./heavy'])") == 1
    assert f("Reflect[`construct`](require, ['./heavy'])") == 1
    assert f("Function[`prototype`].call.call"
             "(require, null, './heavy')") == 1
    assert f("require.call[`call`](require, null, './heavy')") == 1
    assert f("Reflect.apply(window[`require`], null, ['./heavy'])") == 1


def test_bracket_interior_gaps_counted():
    f = _module()._entry_static_imports
    assert f("window[ 'require' ]('./heavy')") == 1
    assert f("window[/*c*/'require']('./heavy')") == 1
    assert f("window['require' /*c*/]('./heavy')") == 1
    assert f("window[//c\n'require']('./heavy')") == 1
    assert f("require[ 'context' ]('./x', true)") == 1
    assert f("require[ `context` ]('./x', true)") == 1
    assert f("import.meta[ 'glob' ]('./x/*', {eager: true})") == 1
    assert f("System[ 'register' ](['./a'], () => {})") == 1
    assert f("require[ 'call' ](null, './heavy')") == 1
    assert f("Reflect[ 'apply' ](require, null, ['./heavy'])") == 1
    assert f("Function[ 'prototype' ].call.call"
             "(require, null, './heavy')") == 1


def test_lazy_and_unknown_keys_not_counted():
    f = _module()._entry_static_imports
    assert f("import('./heavy')") == 0
    assert f("import.meta[`glob`]('./x/*')") == 0
    assert f("require[`context`]('./x', true, /.*/, 'lazy')") == 0
    assert f("require[`resolveWeak`]('./heavy')") == 0
    assert f("require[`ensure`](['./a'], () => {})") == 0
    assert f("require[`bind`](null, './heavy')") == 0
    assert f("window[`other`]('./heavy')") == 0
    assert f("obj[`require`]") == 0
    assert f("const r = require; r('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
