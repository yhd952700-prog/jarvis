"""cluster63: built keys, spread tails, container callees,
IIFE variants.

cluster54-62 counted bracket/template/escaped/concatenated
keys, indirect/Reflect/wrapped/IIFE callees, but four
families still read 0: a key built from literals (template
interpolation window[`req${'uire'}`], ['req','uire'].join(''),
'req'.concat('uire'), String.fromCharCode(...),
String.raw`require`, octal-escaped window['\\162equire'],
parenthesised concatenation window[('req'+'uire')]); a
spread argument list on resolve/include, the createRequire
factory, __webpack_require__ and .call forms
(define.call(...[null, ['./a'], cb])); a callee taken
straight out of a container literal ([require][0]('./x'),
({r: require}).r('./x'), ({f: () => require}).f()('./x'));
and IIFE variants ((r = require) => r)()('./x'),
(() => (require))()('./x'), (() => a ? require : g)()('./x').
A variable key part, a wrong array slot, lazy context and
non-eager glob stay uncounted. Object.values/Map.get extraction was a recorded
exclusion here, counted from cluster64; alias assignment
remains a recorded exclusion.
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


def test_built_keys():
    f = _module()._entry_static_imports
    assert f("window[`req${'uire'}`]('./x')") == 1
    assert f("window[`require${''}`]('./x')") == 1
    assert f("window[['req','uire'].join('')]('./x')") == 1
    assert f("require[['con','text'].join('')]('./d', true, /x/)") == 1
    assert f("window['req'.concat('uire')]('./x')") == 1
    assert f("import.meta.glob('./x', {['eag'.concat('er')]: true})") == 1
    assert f("window[String.fromCharCode(114,101,113,117,105,114,101)]('./x')") == 1
    assert f("window[String.fromCodePoint(114,101,113,117,105,114,101)]('./x')") == 1
    assert f("window[String.raw`require`]('./x')") == 1
    assert f(r"window['\162equire']('./x')") == 1
    assert f("window[('req' + 'uire')]('./x')") == 1


def test_spread_tails():
    f = _module()._entry_static_imports
    assert f("require.resolve(...['./x'])") == 1
    assert f("require.include(...['./x'])") == 1
    assert f("createRequire(import.meta.url)(...['./x'])") == 1
    assert f("createRequire(import.meta.url).resolve(...['./x'])") == 1
    assert f("__webpack_require__(...['./x'])") == 1
    assert f("require.call(...[null, './x'])") == 1
    assert f("define.call(...[null, ['./a'], () => {}])") == 1
    assert f("System.register.call(...[null, ['./a'], () => {}])") == 1
    assert f("import.meta.glob.call(...[null, './x', {eager: true}])") == 1
    assert f("require.context.call(...[null, './d', true, /x/])") == 1


def test_container_and_iife_variants():
    f = _module()._entry_static_imports
    assert f("[require][0]('./x')") == 1
    assert f("[g, require][1]('./x')") == 1
    assert f("[define][0](['./a'], () => {})") == 1
    assert f("[createRequire(import.meta.url)][0]('./x')") == 1
    assert f("({r: require}).r('./x')") == 1
    assert f("({r: require})['r']('./x')") == 1
    assert f("({r: define}).r(['./a'], () => {})") == 1
    assert f("({f: () => require}).f()('./x')") == 1
    assert f("((r = require) => r)()('./x')") == 1
    assert f("((r = require) => { return r; })()('./x')") == 1
    assert f("(() => (require))()('./x')") == 1
    assert f("(() => { return (require); })()('./x')") == 1
    assert f("(() => a ? require : g)()('./x')") == 1
    assert f("(() => a ? g : require)()('./x')") == 1
    assert f("(() => require || g)()('./x')") == 1
    assert f("(() => g || require)()('./x')") == 1


def test_variable_wrong_slot_and_lazy_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("window[`req${name}`]('./x')") == 0
    assert f("window[['req', name].join('')]('./x')") == 0
    assert f("window['req'.concat(name)]('./x')") == 0
    assert f("[g, require][0]('./x')") == 0
    assert f("[require][1]('./x')") == 0
    assert f("({r: require}).s('./x')") == 0
    assert f("[require.context][0]('./d', true, /x/, 'lazy')") == 0
    assert f("require.context.call(...[null, './d', true, /x/, 'lazy'])") == 0
    assert f("import.meta.glob.call(...[null, './x'])") == 0
    assert f("[define][0](() => {})") == 0
    assert f("Object.values({r: require})[0]('./x')") == 1  # cluster64
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
