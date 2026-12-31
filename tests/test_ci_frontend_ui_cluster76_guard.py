"""cluster76: Promise race/any, Bluebird/async collections,
RxJS pipe operators, Proxy apply trap, generator yields,
lodash tap/chain, identity arrow callbacks and iterator/copy
residuals in entry import count.

cluster75 counted residual combinators and observable
residuals, but a race/any over resolved literals
(Promise.race([Promise.resolve('./x')]).then(require)), a
Bluebird/async collection (Promise.map(['./x'], require),
async.eachLimit(['./x'], 2, require)), an RxJS pipe
operator (of('./x').pipe(map(require)).subscribe()), a
Proxy apply trap (new Proxy(require, {apply: ...})('./x')),
a generator yielding literals ([...g()].forEach(require)),
a lodash tap/chain (_.tap('./x', require),
_.chain(['./x']).forEach(require).value()), an identity
arrow callback (['./x'].forEach(p => require(p))) and an
iterator/copy residual (['./x'].values().forEach(require),
for await over a literal list) still read 0. An
unsubscribed pipe stays lazy, and alias assignment,
Promise.reduce, async.waterfall callback-value chains and
an arrow-form pipe operator stay recorded exclusions.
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


def test_promise_race_any():
    f = _module()._entry_static_imports
    assert f("Promise.race([Promise.resolve('./x')])"
             ".then(require)") == 1
    assert f("Promise.any([Promise.resolve('./a'),"
             " Promise.resolve('./b')]).then(require)") == 1
    assert f("Promise.race([Promise.resolve(['./x'])])"
             ".then(define)") == 1


def test_bluebird_async_collections():
    f = _module()._entry_static_imports
    assert f("Promise.map(['./a', './b'], require)") == 2
    assert f("Promise.mapSeries(['./x'], require)") == 1
    assert f("Promise.each(['./x'], require)") == 1
    assert f("Promise.filter(['./x'], require)") == 1
    assert f("async.map(['./x'], require)") == 1
    assert f("async.eachSeries(['./x'], require)") == 1
    assert f("async.mapLimit(['./x'], 2, require)") == 1
    assert f("async.eachLimit(['./x'], 2, require)") == 1
    assert f("async.concat(['./x'], require)") == 1


def test_rxjs_pipe_operators():
    f = _module()._entry_static_imports
    assert f("of('./x').pipe(map(require)).subscribe()") == 1
    assert f("of('./x').pipe(tap(require)).subscribe()") == 1
    assert f("of('./x').pipe(filter(require)).subscribe()") == 1
    assert f("from(['./a', './b'])"
             ".pipe(mergeMap(require)).subscribe()") == 2
    assert f("of('./x').pipe(switchMap(require))"
             ".subscribe()") == 1
    assert f("of('./x').pipe(concatMap(require))"
             ".subscribe()") == 1
    assert f("of('./x').pipe(exhaustMap(require))"
             ".subscribe()") == 1
    assert f("of(['./x']).pipe(map(define)).subscribe()") == 1


def test_proxy_apply_and_generator():
    f = _module()._entry_static_imports
    assert f("new Proxy(require,"
             " {apply: (t, a, args) => t(...args)})('./x')") == 1
    assert f("new Proxy(define,"
             " {apply: (t, a, args) => t(...args)})(['./x'])") == 1
    assert f("function* g() { yield './a'; yield './b' }"
             " [...g()].forEach(require)") == 2
    assert f("function* g() { yield* ['./a', './b'] }"
             " [...g()].map(require)") == 2
    assert f("function* g() { yield './x' }"
             " Array.from(g()).forEach(require)") == 1
    assert f("function* g() { yield ['./x'] }"
             " [...g()].forEach(define)") == 1


def test_tap_chain_and_identity_arrow():
    f = _module()._entry_static_imports
    assert f("_.tap('./x', require)") == 1
    assert f("_.tap(['./x'], define)") == 1
    assert f("_.chain(['./x']).forEach(require).value()") == 1
    assert f("['./a', './b'].forEach(p => require(p))") == 2
    assert f("['./x'].map(p => require(p))") == 1
    assert f("['./x'].forEach((p) => { require(p) })") == 1
    assert f("['./x'].forEach(p => define([p]))") == 1
    assert f("of('./x').subscribe(p => require(p))") == 1
    assert f("from(['./x']).subscribe(p => require(p))") == 1
    assert f("Promise.resolve('./x')"
             ".then(p => require(p))") == 1


def test_iterator_copy_residuals():
    f = _module()._entry_static_imports
    assert f("['./x'].values().forEach(require)") == 1
    assert f("Iterator.from(['./x']).forEach(require)") == 1
    assert f("['./x'].slice().forEach(require)") == 1
    assert f("['./x'].concat(['./y']).forEach(require)") == 2
    assert f("['./x'].concat().forEach(require)") == 1
    assert f("['./x'].map(p => p).forEach(require)") == 1
    assert f("['./x'].flatMap(p => [p]).forEach(require)") == 1
    assert f("['./x'].flatMap(p => p).forEach(require)") == 1
    assert f("['./x'].filter(() => true)"
             ".forEach(require)") == 1
    assert f("for await (const p of ['./x']) require(p)") == 1


def test_negatives_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("of('./x').pipe(map(require))") == 0
    assert f("of('./x').pipe(map(p => require(p)))"
             ".subscribe()") == 0
    assert f("const p = new Proxy(require,"
             " {apply: (t, a, args) => t(...args)});"
             " p('./x')") == 0
    assert f("Promise.reduce(['./x'], require, null)") == 0
    assert f("async.waterfall([cb => cb(null, './x'),"
             " require])") == 0
    assert f("['./x'].entries().forEach(require)") == 0
    assert f("['./x'].keys().forEach(require)") == 0
    assert f("const r = require; r('./x')") == 0
