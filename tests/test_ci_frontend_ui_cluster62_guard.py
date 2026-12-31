"""cluster62: escaped/concatenated keys, Reflect spread and
factory callee, IIFE-returned callee.

cluster54-61 counted bracket/template keys, unicode-escaped
identifiers, indirect/Reflect/double-indirect and wrapped
callees, but four families still read 0: a quoted key with a
hex escape (window['\\x72equire'], {'eag\\x65r': true}); a
concatenated bracket key (window['req' + 'uire'],
{['eag' + 'er']: true}); Reflect.apply spread over its
argument list and Reflect.apply / double-indirect with the
createRequire factory's require as callee; and an
immediately-invoked function returning the pull callee
((() => require)()('./x')). Lazy context, non-eager glob,
factory-only define, an async arrow (returns a promise) and
a variable concatenation part stay uncounted. Alias
assignment after the fact and variable deps/eager options
remain recorded exclusions.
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


def test_escaped_and_concatenated_keys():
    f = _module()._entry_static_imports
    assert f(r"window['\x72equire']('./x')") == 1
    assert f(r"require['\x63ontext']('./d', true, /x/)") == 1
    assert f(r"window[`\x72equire`]('./x')") == 1
    assert f(r"import.meta.glob('./x', {'eag\x65r': true})") == 1
    assert f("window['req' + 'uire']('./x')") == 1
    assert f('window["req" + /*c*/ \'uire\'](\'./x\')') == 1
    assert f("window[`req` + 'uire']('./x')") == 1
    assert f("window['r' + 'equ' + 'ire']('./x')") == 1
    assert f("require['con' + 'text']('./d', true, /x/)") == 1
    assert f("import.meta['g' + 'lob']('./x', {eager: true})") == 1
    assert f("import.meta.glob('./x', {['eag' + 'er']: true})") == 1
    assert f("Reflect['ap' + 'ply'](require, null, ['./x'])") == 1
    assert f("window['def' + 'ine'](['./a'], () => {})") == 1
    assert f("module['create' + 'Require'](import.meta.url)('./x')") == 1
    assert f("window['import' + 'Scripts']('./x')") == 1
    assert f("System['reg' + 'ister'](['./a'], () => {})") == 1


def test_reflect_spread_and_factory_callee():
    f = _module()._entry_static_imports
    assert f("Reflect.apply(...[require, null, ['./x']])") == 1
    assert f("Reflect.construct(...[require, ['./x']])") == 1
    assert f("Reflect.apply(...[define, null, [['./a'], () => {}]])") == 1
    assert f("Reflect.apply(createRequire(import.meta.url), null, ['./x'])") == 1
    assert f("Reflect.apply(module.createRequire(import.meta.url), null, ['./x'])") == 1
    assert f("Reflect.apply(window['createRequire'](import.meta.url), null, ['./x'])") == 1
    assert f("Function.prototype.call.call(createRequire(import.meta.url), null, './x')") == 1
    assert f("Function.prototype.call.apply(createRequire(import.meta.url), [null, './x'])") == 1


def test_iife_returned_callee():
    f = _module()._entry_static_imports
    assert f("(() => require)()('./x')") == 1
    assert f("(() => { return require; })()('./x')") == 1
    assert f("(() => { return require })?.()('./x')") == 1
    assert f("(() => require.context)()('./d', true, /x/)") == 1
    assert f("(() => import.meta.glob)()('./x', {eager: true})") == 1
    assert f("(() => define)()(['./a'], () => {})") == 1
    assert f("(() => createRequire(import.meta.url))()('./x')") == 1
    assert f("(function () { return require; })()('./x')") == 1
    assert f("(function named() { return require.context; })()('./d', true, /x/)") == 1


def test_lazy_async_and_no_false_count():
    f = _module()._entry_static_imports
    assert f(r"window['require\x00']('./x')") == 0
    assert f("window['req' + name]('./x')") == 0
    assert f("require['con' + 'text']('./d', true, /x/, 'lazy')") == 0
    assert f("import.meta['g' + 'lob']('./x')") == 0
    assert f("Reflect.apply(...[g, null, ['./x']])") == 0
    assert f("(() => require.context)()('./d', true, /x/, 'lazy')") == 0
    assert f("(() => import.meta.glob)()('./x')") == 0
    assert f("(() => define)()(() => {})") == 0
    assert f("(() => require.ensure)()(['./x'], () => {})") == 0
    assert f("(async () => require)()('./x')") == 0
    assert f("(() => g)()('./x')") == 0
    assert f("x = (() => require)(); x('./x')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
