"""cluster78: async producers, lodash/Ramda keying and
predicate collections, values extraction, literal argument
transforms, identity-callback transforms and R.bind with a
bound path in entry import count.

cluster77 counted Promise.delay, RxJS creation combinators,
Bacon/Kefir/xstream streams, pMap/object iteration,
identity-callback residuals, nested schedulers and literal
argument transforms, but an async producer (async IIFE /
named / const-arrow returning './x', require(await
Promise.resolve('./x')), a two-parameter or block Promise
executor, Promise.all destructured / allSettled r.value, an
async generator drained by for await), a lodash/Ramda
keying or predicate collection (_.sortBy/uniqBy/countBy/
keyBy/find/some/every/reject/partition/groupBy/orderBy/
differenceBy/reduceRight/transform, R.sortBy/groupBy/
partition/reject/uniqBy/chain, identity-arrow _.mapValues
/ R.mapObjIndexed, a sort comparator arrow), a values
extraction (_.values/R.values/_.toArray(...).forEach
(require), Object.values({...})[0] in a callee), a literal
behind String()/encodeURI/atob(btoa())/JSON.parse/
fromCharCode/fromCodePoint/_.toString/Buffer.from/
new URL/TextDecoder, an identity callback transforming its
parameter (p.trim(), String(p), p + ''), and
R.bind(require, null, './x')() still read 0. Alias
assignment, Function/eval construction, a variable path
list, dynamic import() / System.import, a localStorage
round-trip, require.ensure and a single-element sort
(comparator never runs) stay recorded exclusions.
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


def test_async_producers():
    f = _module()._entry_static_imports
    assert f("(async () => './x')().then(require)") == 1
    assert f("(async function() { return './x' })()"
             ".then(require)") == 1
    assert f("async function g() { return './x' }"
             " g().then(require)") == 1
    assert f("const g = async () => './x';"
             " g().then(require)") == 1
    assert f("require(await Promise.resolve('./x'))") == 1
    assert f("require(await (async () => './x')())") == 1
    assert f("require(await firstValueFrom(of('./x')))") == 1
    assert f("new Promise((res, rej) => res('./x'))"
             ".then(require)") == 1
    assert f("new Promise((res, rej) => { res('./x') })"
             ".then(require)") == 1
    assert f("new Promise(res => res('./x'))"
             ".then(p => require(p))") == 1
    assert f("Promise.all([Promise.resolve('./x')])"
             ".then(([p]) => require(p))") == 1
    assert f("Promise.allSettled([Promise.resolve('./x')])"
             ".then(([r]) => require(r.value))") == 1
    assert f("async function* g() { yield './x' }"
             " for await (const p of g()) require(p)") == 1


def test_keying_and_predicate_collections():
    f = _module()._entry_static_imports
    assert f("_.sortBy(['./x'], require)") == 1
    assert f("_.uniqBy(['./x'], require)") == 1
    assert f("_.countBy(['./x'], require)") == 1
    assert f("_.keyBy(['./x'], require)") == 1
    assert f("_.find(['./a', './b'], require)") == 1
    assert f("_.some(['./a', './b'], require)") == 1
    assert f("_.every(['./x'], require)") == 1
    assert f("_.reject(['./x'], require)") == 1
    assert f("_.partition(['./x'], require)") == 1
    assert f("_.groupBy(['./x'], require)") == 1
    assert f("_.orderBy(['./x'], [require])") == 1
    assert f("_.differenceBy(['./x'], [], require)") == 1
    assert f("_.reduceRight(['./x'],"
             " (a, p) => require(p), null)") == 1
    assert f("_.transform(['./x'],"
             " (a, p) => require(p))") == 1
    assert f("_.mapValues({a: './x'}, p => require(p))") == 1
    assert f("R.mapObjIndexed(p => require(p),"
             " {a: './x'})") == 1
    assert f("R.sortBy(require, ['./x'])") == 1
    assert f("R.groupBy(require, ['./x'])") == 1
    assert f("R.partition(require, ['./x'])") == 1
    assert f("R.reject(require, ['./x'])") == 1
    assert f("R.uniqBy(require, ['./x'])") == 1
    assert f("R.chain(require, ['./x'])") == 1
    assert f("['./a', './b'].sort((a, b) => require(a))") == 2


def test_values_extraction():
    f = _module()._entry_static_imports
    assert f("_.values({a: './x'}).forEach(require)") == 1
    assert f("_.values({a: './a', b: './b'})"
             ".forEach(require)") == 2
    assert f("R.values({a: './x'}).forEach(require)") == 1
    assert f("_.toArray({a: './x'}).forEach(require)") == 1
    assert f("require(Object.values({a: './x'})[0])") == 1
    assert f("require(_.values({a: './x'})[0])") == 1


def test_literal_transforms():
    f = _module()._entry_static_imports
    assert f("require(String('./x'))") == 1
    assert f("require(encodeURI('./x'))") == 1
    assert f("require(encodeURIComponent('./x'))") == 1
    assert f("require(atob(btoa('./x')))") == 1
    assert f("require(atob('Li94'))") == 1
    assert f("require(JSON.parse('\"./x\"'))") == 1
    assert f("require(String.fromCharCode(46, 47, 120))") == 1
    assert f("require(String.fromCodePoint(46, 47, 120))") == 1
    assert f("require(_.toString('./x'))") == 1
    assert f("require(R.toString('./x'))") == 1
    assert f("require(Buffer.from('./x').toString())") == 1
    assert f("require(Buffer.from('Li94', 'base64')"
             ".toString())") == 1
    assert f("require(new URL('./x', 'http://a/')"
             ".pathname)") == 1
    assert f("require(new URL('./x', 'http://a/').href)") == 1
    assert f("require(new TextDecoder().decode("
             "new Uint8Array([46, 47, 120])))") == 1


def test_identity_transform_and_bind():
    f = _module()._entry_static_imports
    assert f("['./x'].forEach(p => require(p.trim()))") == 1
    assert f("['./x'].forEach(p => require(p.toString()))") == 1
    assert f("['./x'].forEach(p => require(String(p)))") == 1
    assert f("['./x'].forEach(p => require(p + ''))") == 1
    assert f("R.bind(require, null, './x')()") == 1


def test_negatives_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("import('./x')") == 0
    assert f("System.import('./x')") == 0
    assert f("const r = require; r('./x')") == 0
    assert f("['./x'].sort(require)") == 0
    assert f("require(JSON.parse('123'))") == 0
    assert f("of('./x').subscribe(import.meta.glob)") == 0
    assert f("require.ensure(['./x'], require => {})") == 0
