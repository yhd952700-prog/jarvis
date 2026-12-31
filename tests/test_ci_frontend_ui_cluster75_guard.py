"""cluster75: lodash/ramda residual combinators, Promise
rejection handlers, observable residuals, residual path
iteration and residual extraction in entry import count.

cluster74 counted collection/wrapper combinators and
observable subscription, but a residual combinator
(_.constant/R.always(require)()('./x'), _.invoke
({r: require}, 'r', './x'), _.invokeMap([require], 'call',
null, './x'), _.over/_.overEvery/_.overSome/R.juxt/
R.allPass/R.anyPass([require])('./x')), a rejection handler
(Promise.reject('./x').catch(require), .then(null,
require)), an observable residual (new BehaviorSubject
('./x').subscribe(require), of/from(...).subscribe
({next: require}), of/from(require).subscribe
(r => r('./x')), source.subscribe(require.bind(null,
'./x')), new Observable(s => s.next('./x')).subscribe
(require), throwError(() => './x').subscribe({error:
require}), of('./x').pipe().subscribe(require)), a
residual path iteration ('./a,./b'.split(',')
.forEach(require), [['./x']].flat().forEach(require),
Array.from(['./x']).forEach(require)), and a residual
extraction (async function g(){ return require }
g().then(r => r('./x')), String.prototype.replace.call
('./x', /.*/, require), R.prop/R.path keyed extraction)
still read 0. A lazy context, a wrong invoke/prop/path
key, a resolved-promise catch and an observer handler on
the wrong channel stay uncounted.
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


def test_lodash_ramda_residual_combinators():
    f = _module()._entry_static_imports
    assert f("_.constant(require)()('./x')") == 1
    assert f("R.always(require)()('./x')") == 1
    assert f("_.invoke({r: require}, 'r', './x')") == 1
    assert f("_.invoke({r: define}, 'r', ['./x'])") == 1
    assert f("_.invokeMap([require], 'call', null, './x')") == 1
    assert f("_.invokeMap([define], 'call', null, ['./x'])") == 1
    assert f("_.over([require])('./x')") == 1
    assert f("_.overEvery([require])('./x')") == 1
    assert f("_.overSome([require])('./x')") == 1
    assert f("R.juxt([require])('./x')") == 1
    assert f("R.allPass([require])('./x')") == 1
    assert f("R.anyPass([require])('./x')") == 1


def test_promise_rejection_handlers():
    f = _module()._entry_static_imports
    assert f("Promise.reject('./x').catch(require)") == 1
    assert f("Promise.reject('./x').then(null, require)") == 1
    assert f("Promise.reject(['./x']).catch(define)") == 1


def test_observable_residuals():
    f = _module()._entry_static_imports
    assert f("new BehaviorSubject('./x').subscribe(require)") == 1
    assert f("new BehaviorSubject(['./x']).subscribe(define)") == 1
    assert f("of('./a', './b').subscribe({next: require})") == 2
    assert f("from(['./x']).subscribe({next: require})") == 1
    assert f("of(require).subscribe(r => r('./x'))") == 1
    assert f("from([require]).subscribe(r => r('./x'))") == 1
    assert f("timer(0).subscribe(require.bind(null, './x'))") == 1
    assert f("source.subscribe(require.bind(null, './x'))") == 1
    assert f("new Observable(s => s.next('./x'))"
             ".subscribe(require)") == 1
    assert f("new Observable(s => { s.next('./a');"
             " s.next('./b') }).subscribe(require)") == 2
    assert f("throwError(() => './x')"
             ".subscribe({error: require})") == 1
    assert f("of('./x').pipe().subscribe(require)") == 1


def test_residual_path_iteration():
    f = _module()._entry_static_imports
    assert f("'./a,./b'.split(',').forEach(require)") == 2
    assert f("'./x'.split(',').map(require)") == 1
    assert f("[['./a'], ['./b']].flat().forEach(require)") == 2
    assert f("['./x'].flat(1).forEach(require)") == 1
    assert f("Array.from(['./a', './b']).forEach(require)") == 2
    assert f("Array.from(['./x']).map(require)") == 1
    assert f("Array.from(new Set(['./x'])).forEach(require)") == 1


def test_residual_extraction():
    f = _module()._entry_static_imports
    assert f("async function g(){ return require }"
             " g().then(r => r('./x'))") == 1
    assert f("async function g(){ return define }"
             " g().then(r => r(['./x']))") == 1
    assert f("String.prototype.replace.call"
             "('./x', /.*/, require)") == 1
    assert f("R.prop('r', {r: require})('./x')") == 1
    assert f("R.path(['a','r'], {a: {r: require}})('./x')") == 1


def test_negatives_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("_.over([require.context])('./d', 'lazy')") == 0
    assert f("_.invoke({r: require}, 'q', './x')") == 0
    assert f("R.prop('q', {r: require})('./x')") == 0
    assert f("Promise.resolve('./x').catch(require)") == 0
    assert f("of('./x').subscribe({error: require})") == 0
    assert f("throwError(() => './x')"
             ".subscribe({next: require})") == 0
    assert f("const r = require; r('./x')") == 0
    assert f("_.constant(noop)()('./x')") == 0
