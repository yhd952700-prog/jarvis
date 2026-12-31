"""cluster52: spaced optional-chain invocation and indirect spellings.

_entry_static_imports counted tight ?.() calls and cluster51
indirect call/apply/bind/Reflect.apply forms, but a spaced
optional-chain invocation (require ?. (...), define ?. ([...]),
import.meta.glob ?. (...)) read 0, as did require.call?.(...),
(require.call)(...), bind(...)?.() / bind(...).call(...),
Reflect['apply'] / Reflect?.apply / globalThis['Reflect'].apply
with a qualified callee (window.define, window['require']), and
double-indirect Function.prototype.call.call(require, ...) /
require.call.call(require, ...) forms. webpackMode: `eager`
(backtick value, comment gap before the colon) also read 0,
while require.context mode `lazy` (backtick) was over-counted.
Lazy modes, non-eager glob, bare bind and alias assignment stay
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


def test_spaced_optional_chain_invocation_counted():
    f = _module()._entry_static_imports
    assert f("require ?. ('./heavy')") == 1
    assert f("require.include ?. ('./heavy')") == 1
    assert f("define ?. (['./a'])") == 1
    assert f("System.register ?. (['./a'], () => {})") == 1
    assert f("require.context ?. ('./x', true)") == 1
    assert f("require['context'] ?. ('./x', true)") == 1
    assert f("importScripts ?. ('./a.js')") == 1
    assert f("import . meta . glob ?. ('./x/*', {eager: true})") == 1
    assert f("import.meta.globEager ?. ('./x/*')") == 1


def test_indirect_spellings_counted():
    f = _module()._entry_static_imports
    assert f("require.call?.(null, './heavy')") == 1
    assert f("require['call']?.(null, './heavy')") == 1
    assert f("require.bind?.(null, './heavy')()") == 1
    assert f("(require.call)(null, './heavy')") == 1
    assert f("(define.call)(null, ['./a'])") == 1
    assert f("require.bind(null, './heavy')?.()") == 1
    assert f("require.bind(null, './heavy').call(null)") == 1
    assert f("require.bind(null, './heavy').apply(null)") == 1
    assert f("Reflect['apply'](require, null, ['./heavy'])") == 1
    assert f("Reflect?.apply(require, null, ['./heavy'])") == 1
    assert f("Reflect.apply?.(require, null, ['./heavy'])") == 1
    assert f("globalThis['Reflect'].apply(require, null, ['./heavy'])") == 1
    assert f("Reflect.apply(window.define, null, [['./a']])") == 1
    assert f("Reflect.apply(window['require'], null, ['./heavy'])") == 1
    assert f("Function.prototype.call.call(require, null, './heavy')") == 1
    assert f("Function.prototype.call.apply(require, [null, './heavy'])") == 1
    assert f("require.call.call(require, null, './heavy')") == 1
    assert f("define.call.call(define, null, ['./a', './b'])") == 2
    assert f("importScripts.apply.call(importScripts, null, ['./a.js'])") == 1
    assert f("require.context.call.call(require.context, null, './x', true)") == 1
    assert f("import.meta.glob.call.call(import.meta.glob, null, './x/*', {eager: true})") == 1


def test_webpack_mode_and_lazy_backtick():
    f = _module()._entry_static_imports
    assert f("import(/* webpackMode: `eager` */ './heavy')") == 1
    assert f("import(/* webpackMode /*c*/: 'eager' */ './heavy')") == 1
    assert f("require.context('./x', true, /.*/, `lazy`)") == 0
    assert f("require.context('./x', true, /.*/, {mode: `weak`})") == 0
    assert f("require.context.call(null, './x', true, /.*/, `lazy`)") == 0


def test_lazy_and_uninvoked_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("import('./heavy')") == 0
    assert f("import.meta.glob('./x/*', {eager: false})") == 0
    assert f("import.meta.glob.call.call(import.meta.glob, null, './x/*')") == 0
    assert f("require.bind(null, './heavy')") == 0
    assert f("require.resolveWeak('./heavy')") == 0
    assert f("const r = require; r('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
