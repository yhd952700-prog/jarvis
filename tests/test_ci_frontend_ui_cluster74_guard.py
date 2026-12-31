"""cluster74: lodash/ramda collection and wrapper combinators,
residual array/Map/entries iteration, observable/deferred
subscription and container/Proxy extraction in entry import
count.

cluster73 counted lodash/ramda deferred/partial combinators,
but a collection/wrapper combinator (_.each/_.forEach/_.map
(['./x'], require), R.forEach/R.map(require, ['./x']),
_.attempt(require, './x'), _.flow([require])('./x'),
_.throttle/_.debounce(require, 0)('./x'), R.converge/
R.useWith(require, [])('./x'), _.bindKey({r: require}, 'r',
'./x')(), _.partial(require, _)('./x')), residual iteration
(['./x'].findLast/findLastIndex(require), ['./x']
.toReversed().forEach(require), ['./x'].with(0, './x')
.forEach(require), Array.of('./x').forEach(require),
Array.fromAsync(['./x']).then(a => a.forEach(require)),
new Map([['k', './x']]).values().forEach(require),
Object.entries({x: './x'}).forEach(([k, v]) => require(v)),
for (const v of ['./x']) require(v), Promise.all(['./x'])
.then(([v]) => require(v))), an observable/deferred
subscription (of('./x').subscribe(require), from(['./x'])
.subscribe(require), $.Deferred().resolve('./x')
.done(require), $.when('./x').done(require)), and a
container/Proxy extraction ([noop, require][1]('./x'),
{a: noop, b: require}.b('./x'), new Proxy(require, {})
.call(null, './x'), ({r: require}).r.call(null, './x'))
still read 0. A lazy context / non-eager glob, a wrong
bindKey/container key and short-circuit iteration past the
first literal stay uncounted.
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


def test_lodash_ramda_collection_wrapper():
    f = _module()._entry_static_imports
    assert f("_.each(['./x'], require)") == 1
    assert f("_.forEach(['./a', './b'], require)") == 2
    assert f("_.map(['./x'], require)") == 1
    assert f("R.forEach(require, ['./a', './b'])") == 2
    assert f("R.map(require, ['./x'])") == 1
    assert f("_.attempt(require, './x')") == 1
    assert f("_.flow([require])('./x')") == 1
    assert f("_.flowRight([require])('./x')") == 1
    assert f("_.throttle(require, 0)('./x')") == 1
    assert f("_.debounce(require, 0)('./x')") == 1
    assert f("_.throttle(importScripts, 0)('./x.js')") == 1
    assert f("R.converge(require, [])('./x')") == 1
    assert f("R.useWith(require, [])('./x')") == 1
    assert f("_.bindKey({r: require}, 'r', './x')()") == 1
    assert f("_.bindKey({r: define}, 'r', ['./x'])()") == 1
    assert f("_.partial(require, _)('./x')") == 1


def test_residual_iteration():
    f = _module()._entry_static_imports
    assert f("['./a', './b'].findLast(require)") == 1
    assert f("['./x'].findLastIndex(require)") == 1
    assert f("['./x'].toReversed().forEach(require)") == 1
    assert f("['./a', './b'].toReversed().forEach(require)") == 2
    assert f("['./x'].with(0, './y').forEach(require)") == 1
    assert f("Array.of('./a', './b').forEach(require)") == 2
    assert f("Array.fromAsync(['./x'])"
             ".then(a => a.forEach(require))") == 1
    assert f("new Map([['k', './x']]).values()"
             ".forEach(require)") == 1
    assert f("new Map([['a', './a'], ['b', './b']]).values()"
             ".forEach(require)") == 2
    assert f("Object.entries({x: './x'})"
             ".forEach(([k, v]) => require(v))") == 1
    assert f("for (const v of ['./a', './b']) require(v)") == 2
    assert f("for (const v of ['./x']) define([v])") == 1
    assert f("Promise.all(['./x']).then(([v]) => require(v))") == 1
    assert f("Promise.all(['./a', './b'])"
             ".then(([v, w]) => {require(v); require(w)})") == 2
    assert f("Promise.all(['./x']).then(([v]) => define([v]))") == 1


def test_observable_deferred():
    f = _module()._entry_static_imports
    assert f("of('./a', './b').subscribe(require)") == 2
    assert f("from(['./a', './b']).subscribe(require)") == 2
    assert f("$.Deferred().resolve('./x').done(require)") == 1
    assert f("$.when('./x').done(require)") == 1


def test_container_proxy_extraction():
    f = _module()._entry_static_imports
    assert f("[noop, require][1]('./x')") == 1
    assert f("({a: noop, b: require}).b('./x')") == 1
    assert f("new Proxy(require, {}).call(null, './x')") == 1
    assert f("new Proxy(define, {}).apply(null, [['./x']])") == 1
    assert f("new Proxy(require, {}).bind(null, './x')()") == 1
    assert f("({r: require}).r.call(null, './x')") == 1
    assert f("({r: define}).r.apply(null, [['./x']])") == 1


def test_negatives_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("_.throttle(require.context, 0)('./d', 'lazy')") == 0
    assert f("_.flow([import.meta.glob])('./x')") == 0
    assert f("_.flow([import.meta.glob])('./x', {eager: true})") == 1
    assert f("for (const v of ['./x'])"
             " require.context(v, 'lazy')") == 0
    assert f("_.bindKey({r: require}, 'q', './x')()") == 0
    assert f("({a: noop, b: require}).a('./x')") == 0
    assert f("const r = require; r('./x')") == 0
    assert f("_.bindKey({r: require}, 'r')()") == 0
