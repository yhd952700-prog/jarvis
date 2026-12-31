"""cluster77: Promise.delay, RxJS creation combinators,
Bacon/Kefir/xstream streams, pMap/object iteration,
identity-callback residuals, nested schedulers and literal
argument transforms in entry import count.

cluster76 counted race/any, Bluebird/async collections, RxJS
pipe operators, Proxy apply, generator yields, lodash
tap/chain, identity arrows and iterator/copy residuals, but
a Promise.delay(0, './x').then(require), an RxJS creation
combinator (forkJoin/combineLatest/zip/merge/concat/defer
.subscribe(require), firstValueFrom/lastValueFrom(...).then
(require)), a Bacon.once/Kefir.constant/xs.of stream, a
pMap(['./x'], require) / _.forIn/forOwn/mapValues({a: './x'},
require) / R.forEachObjIndexed / _.eachRight, a reduce/some/
every/find identity arrow, a function/async identity
callback, entries() destructuring, a toSorted copy, a
scheduler nested inside an identity callback, and a literal
behind String.raw/structuredClone/JSON round-trip/
decodeURIComponent/URLSearchParams.get/object extraction/
generator next().value/R.tryCatch still read 0. Dynamic
import(), System.import, a localStorage round-trip and
require.ensure stay recorded exclusions.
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


def test_delay_and_rxjs_creation():
    f = _module()._entry_static_imports
    assert f("Promise.delay(0, './x').then(require)") == 1
    assert f("forkJoin([of('./x')]).subscribe(require)") == 1
    assert f("combineLatest([of('./x')])"
             ".subscribe(require)") == 1
    assert f("zip(of('./a'), of('./b'))"
             ".subscribe(require)") == 2
    assert f("merge(of('./x')).subscribe(require)") == 1
    assert f("concat(of('./x')).subscribe(require)") == 1
    assert f("defer(() => of('./x')).subscribe(require)") == 1
    assert f("firstValueFrom(of('./x')).then(require)") == 1
    assert f("lastValueFrom(of('./x')).then(require)") == 1
    assert f("firstValueFrom(from(['./a', './b']))"
             ".then(require)") == 1
    assert f("lastValueFrom(from(['./a', './b']))"
             ".then(require)") == 1


def test_streams_and_object_iteration():
    f = _module()._entry_static_imports
    assert f("Bacon.once('./x').onValue(require)") == 1
    assert f("Kefir.constant('./x').onValue(require)") == 1
    assert f("xs.of('./x').addListener({next: require})") == 1
    assert f("pMap(['./a', './b'], require)") == 2
    assert f("_.forIn({a: './x'}, require)") == 1
    assert f("_.forOwn({a: './x'}, require)") == 1
    assert f("_.mapValues({a: './x'}, require)") == 1
    assert f("R.forEachObjIndexed(require, {a: './x'})") == 1
    assert f("_.eachRight(['./x'], require)") == 1


def test_identity_callback_residuals():
    f = _module()._entry_static_imports
    assert f("['./a', './b'].reduce((a, p) => require(p),"
             " null)") == 2
    assert f("_.reduce(['./x'], (a, p) => require(p),"
             " null)") == 1
    assert f("R.reduce((a, p) => require(p), null,"
             " ['./x'])") == 1
    assert f("['./a', './b'].some(p => { require(p);"
             " return true })") == 1
    assert f("['./x'].every(p => { require(p);"
             " return true })") == 1
    assert f("['./x'].find(p => { require(p);"
             " return true })") == 1
    assert f("['./x'].forEach(function(p) { require(p) })") == 1
    assert f("['./x'].forEach(async p => require(p))") == 1
    assert f("['./x'].entries()"
             ".forEach(([i, p]) => require(p))") == 1
    assert f("['./x'].toSorted().forEach(require)") == 1


def test_nested_scheduler():
    f = _module()._entry_static_imports
    assert f("['./x'].forEach(p => { setTimeout(() =>"
             " require(p)) })") == 1
    assert f("Promise.resolve('./x').then(p =>"
             " setTimeout(() => require(p)))") == 1
    assert f("of('./x').subscribe(p => queueMicrotask(() =>"
             " require(p)))") == 1


def test_argument_transforms():
    f = _module()._entry_static_imports
    assert f("require(String.raw`./x`)") == 1
    assert f("require(structuredClone('./x'))") == 1
    assert f("require(JSON.parse(JSON.stringify('./x')))") == 1
    assert f("require(decodeURIComponent('%2E%2Fx'))") == 1
    assert f("require(new URLSearchParams('p=./x')"
             ".get('p'))") == 1
    assert f("require({p: './x'}.p)") == 1
    assert f("function* g() { yield './x' }"
             " require(g().next().value)") == 1
    assert f("R.tryCatch(require, () => {})('./x')") == 1


def test_negatives_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("import('./x')") == 0
    assert f("System.import('./x')") == 0
    assert f("localStorage.setItem('k', './x');"
             " require(localStorage.getItem('k'))") == 0
    assert f("require.ensure(['./x'], require => {})") == 0
    assert f("require({p: './x'}.q)") == 0
    assert f("require(new URLSearchParams('p=./x')"
             ".get('q'))") == 0
    assert f("of('./x').subscribe(import.meta.glob)") == 0
    assert f("const r = require; r('./x')") == 0
