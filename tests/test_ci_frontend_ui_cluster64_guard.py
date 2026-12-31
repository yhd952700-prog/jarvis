"""cluster64: extracted callees, transformed keys, bind-then-call.

cluster54-63 counted bracket/template/escaped/concatenated/
built keys and indirect/Reflect/wrapped/IIFE/container
callees, but a callee extracted rather than named still
read 0: Reflect.get(window, 'require')('./x'),
Object.values({r: require})[0]('./x'), Object.entries/
assign/fromEntries/freeze and spread copies,
Object.getOwnPropertyDescriptor(...).value,
new Map([['r', require]]).get('r')('./x'),
new Set([require]).values().next().value('./x') (the
Object.values/Map.get forms were cluster63's recorded
exclusions). A key built by a literal string transform
(window[atob('cmVxdWlyZQ==')], decodeURIComponent,
'eriuqer'.split('').reverse().join(''), 'xrequire'.slice(1),
'REQUIRE'.toLowerCase(), trim/replace/substring forms)
read 0. Bind-then-call (require.bind(null)('./x'),
define.bind(null)([...]), import.meta.glob.bind(null)
(..., {eager: true}), Function.prototype.bind.call
(require, null)('./x')) read 0, while
require.context.bind(null)('./d', 'lazy') false-counted
through the indirect loop. Lazy context, non-eager glob,
a wrong Map/object key, a bare bind and alias assignment
stay uncounted.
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


def test_reflect_get_extraction():
    f = _module()._entry_static_imports
    assert f("Reflect.get(window, 'require')('./x')") == 1
    assert f("Reflect.get(window, 'define')(['./a', './b'])") == 2
    assert f("Reflect.get(require, 'context')('./d', true)") == 1
    assert f("Reflect.get(import.meta, 'glob')('./x', {eager: true})") == 1
    assert f("Reflect.get(System, 'register')(['./a'])") == 1
    assert f("Reflect.get(module, 'createRequire')(url)('./x')") == 1
    assert f("Reflect.get(globalThis, 'importScripts')('./x.js')") == 1
    assert f("Reflect['get'](window, 'require')('./x')") == 1
    assert f("Reflect?.get(window, 'require')('./x')") == 1
    assert f("Reflect.get(window, 'req' + 'uire')('./x')") == 1


def test_object_map_set_extraction():
    f = _module()._entry_static_imports
    assert f("Object.values({r: require})[0]('./x')") == 1
    assert f("Object.values({r: require.context})[0]('./d', true)") == 1
    assert f("Object.entries({d: define})[0][1](['./a'])") == 1
    assert f("Object.assign({}, {r: require}).r('./x')") == 1
    assert f("Object.assign({r: require})['r']('./x')") == 1
    assert f("Object.fromEntries([['r', require]]).r('./x')") == 1
    assert f("Object.freeze({r: require}).r('./x')") == 1
    assert f("({...{r: require}}).r('./x')") == 1
    assert f("[...[require]][0]('./x')") == 1
    assert f("Object.values({r: createRequire(url)})[0]('./x')") == 1
    assert f("Object.getOwnPropertyDescriptor(window, 'require').value('./x')") == 1
    assert f("Object.getOwnPropertyDescriptor(require, 'context')['value']('./d', true)") == 1
    assert f("new Map([['r', require]]).get('r')('./x')") == 1
    assert f("new Map([['a', g], ['r', require]]).get('r')('./x')") == 1
    assert f("new Set([require]).values().next().value('./x')") == 1
    assert f("new Set([require.context]).keys().next().value('./d', true)") == 1


def test_transformed_keys():
    f = _module()._entry_static_imports
    assert f("window[atob('cmVxdWlyZQ==')]('./x')") == 1
    assert f("window[decodeURIComponent('%72equire')]('./x')") == 1
    assert f(r"window[unescape('%72equire')]('./x')") == 1
    assert f("window['eriuqer'.split('').reverse().join('')]('./x')") == 1
    assert f("window['xrequire'.slice(1)]('./x')") == 1
    assert f("window['requirex'.substring(0, 7)]('./x')") == 1
    assert f("window['requXre'.replace('X', 'i')]('./x')") == 1
    assert f("window['REQUIRE'.toLowerCase()]('./x')") == 1
    assert f("window[' REQUIRE '.trim().toLowerCase()]('./x')") == 1
    assert f("require['CONTEXT'.toLowerCase()]('./d', true)") == 1
    assert f("import.meta.glob('./x', {['EAGER'.toLowerCase()]: true})") == 1


def test_bind_then_call():
    f = _module()._entry_static_imports
    assert f("require.bind(null)('./x')") == 1
    assert f("define.bind(null)(['./a', './b'])") == 2
    assert f("require.context.bind(null)('./d', true)") == 1
    assert f("import.meta.glob.bind(null)('./x', {eager: true})") == 1
    assert f("System.register.bind(null)(['./a'])") == 1
    assert f("importScripts.bind(null)('./x.js')") == 1
    assert f("require.bind(null).call(null, './x')") == 1
    assert f("require.bind(null).apply(null, ['./x'])") == 1
    assert f("Function.prototype.bind.call(require, null)('./x')") == 1
    assert f("Function.prototype.bind.apply(require, [null])('./x')") == 1
    assert f("(require.bind(null))('./x')") == 1
    assert f("(require).bind(null)('./x')") == 1


def test_lazy_wrong_key_and_bare_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("Reflect.get(import.meta, 'glob')('./x')") == 0
    assert f("Reflect.get(require, 'context')('./d', true, /x/, 'lazy')") == 0
    assert f("Reflect.get(require, 'ensure')(['./x'], () => {})") == 0
    assert f("Object.values({r: require.context})[0]('./d', true, /x/, 'lazy')") == 0
    assert f("Object.assign({}, {r: require}).s('./x')") == 0
    assert f("new Map([['r', require]]).get('a')('./x')") == 0
    assert f("window['foo'.toLowerCase()]('./x')") == 0
    assert f("require.context.bind(null)('./d', true, /x/, 'lazy')") == 0
    assert f("import.meta.glob.bind(null)('./x')") == 0
    assert f("require.bind(null)") == 0
    assert f("require.bind(null, './x')()") == 1
    assert f("const r = require; r('./x')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
