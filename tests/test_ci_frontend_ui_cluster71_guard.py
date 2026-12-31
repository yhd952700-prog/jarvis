"""cluster71: bound/partial callback, residual callback
receivers, default-parameter/setter invocation, async
iteration/iterator helpers and defineProperty/setPrototypeOf
extraction in entry import count.

cluster70 counted the callee handed over as a callback on
array/Set/Promise/timer receivers, but a bound callee with a
preset path handed to a scheduler or then
(setTimeout/queueMicrotask/requestAnimationFrame
(require.bind(null, './x')), Promise.resolve().then
(require.bind(null, './x')), _.partial/_.bind(require,
...)()), residual callback receivers (new Map([['k', './x']])
.forEach(require) -- Map forEach passes the value first,
['./b', './a'].sort/toSorted(require), './x'.replace(/.*/,
require), new Promise(res => res('./x')).then(require),
['./a', './b'].reduce/reduceRight(require)), a
default-parameter or setter invocation beyond the plain
function declaration (class/object method, function/class
constructor, async arrow and generator IIFEs, a named
generator with a default, ({set r(v) { v('./x'); }}).r =
require), async iteration and iterator helpers (async
function* yield, for await over a literal container,
[require].values().map/.forEach, Iterator.from([require])
.forEach, Array.fromAsync([require]).then(([r]) =>
r('./x'))), and a defineProperty getter / setPrototypeOf
extraction still read 0. A bound lazy context / non-eager
glob, a single-element sort/reduce (comparator/reducer
never called), a wrong defineProperty/setPrototypeOf key,
an uncalled or wrongly-called method and a bare bind stay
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


def test_bound_and_partial_callback():
    f = _module()._entry_static_imports
    assert f("setTimeout(require.bind(null, './x'))") == 1
    assert f("setInterval(require.bind(null, './x'), 100)") == 1
    assert f("queueMicrotask(require.bind(null, './x'))") == 1
    assert f("requestAnimationFrame"
             "(require.bind(null, './x'))") == 1
    assert f("window.setTimeout"
             "(require.bind(null, './x'))") == 1
    assert f("Promise.resolve().then"
             "(require.bind(null, './x'))") == 1
    assert f("_.partial(require, './x')()") == 1
    assert f("_.bind(require, null, './x')()") == 1
    assert f("setTimeout"
             "(import.meta.globEager.bind(null, './x'))") == 1


def test_residual_callback_receivers():
    f = _module()._entry_static_imports
    assert f("new Map([['k', './x']]).forEach(require)") == 1
    assert f("new Map([['a', './x'], ['b', './y']])"
             ".forEach(require)") == 2
    assert f("['./b', './a'].sort(require)") == 1
    assert f("['./b', './a'].toSorted(require)") == 1
    assert f("'./x'.replace(/.*/, require)") == 1
    assert f("'./x'.replaceAll(/.*/, require)") == 1
    assert f("'./x'.replace('./x', require)") == 1
    assert f("new Promise(res => res('./x'))"
             ".then(require)") == 1
    assert f("new Promise(res => res(['./x']))"
             ".then(define)") == 1
    assert f("['./a', './b'].reduce(require)") == 1
    assert f("['./a', './b'].reduceRight(require)") == 1


def test_default_parameter_and_setter_invocation():
    f = _module()._entry_static_imports
    assert f("class C { m(r = require) { r('./x'); } }"
             " new C().m()") == 1
    assert f("({ m(r = require) { r('./x'); } }).m()") == 1
    assert f("new (function(r = require)"
             " { r('./x'); })()") == 1
    assert f("new (class { constructor(r = require)"
             " { r('./x'); } })") == 1
    assert f("(async (r = require) => r('./x'))()") == 1
    assert f("(function* (r = require)"
             " { r('./x'); })().next()") == 1
    assert f("function* g(r = require) { r('./x'); }"
             " g().next()") == 1
    assert f("({ set r(v) { v('./x'); } }).r = require") == 1


def test_async_iteration_and_extraction():
    f = _module()._entry_static_imports
    assert f("async function* g() { yield require; }"
             " (await g().next()).value('./x')") == 1
    assert f("async function* g() { yield require; }"
             " g().next().then(({value: r})"
             " => r('./x'))") == 1
    assert f("for await (const r of [require]) r('./x')") == 1
    assert f("[require].values()"
             ".map(r => r('./x')).toArray()") == 1
    assert f("[require].values()"
             ".forEach(r => r('./x'))") == 1
    assert f("Iterator.from([require])"
             ".forEach(r => r('./x'))") == 1
    assert f("Array.fromAsync([require])"
             ".then(([r]) => r('./x'))") == 1
    assert f("Object.defineProperty({}, 'r',"
             " {get: () => require}).r('./x')") == 1
    assert f("Object.defineProperty({}, 'r',"
             " { get() { return require; } }).r('./x')") == 1
    assert f("Object.setPrototypeOf({}, {r: require})"
             ".r('./x')") == 1


def test_lazy_single_wrong_key_and_bare_uncounted():
    f = _module()._entry_static_imports
    assert f("setTimeout(require.context.bind"
             "(null, './d', 'lazy'))") == 0
    assert f("queueMicrotask"
             "(import.meta.glob.bind(null, './x'))") == 0
    assert f("setTimeout(require.bind(null))") == 0
    assert f("['./x'].sort(require)") == 0
    assert f("['./x'].reduce(require)") == 0
    assert f("class C { m(r = require) { r('./x'); } }") == 0
    assert f("class C { m(r = require) { r('./x'); } }"
             " new C().q()") == 0
    assert f("({ m(r = require) { r('./x'); } }).q()") == 0
    assert f("({ set r(v) { v('./x'); } }).r = g") == 0
    assert f("Object.defineProperty({}, 'r',"
             " {get: () => require}).q('./x')") == 0
    assert f("Object.setPrototypeOf({}, {r: require})"
             ".q('./x')") == 0
    assert f("const r = require;"
             " setTimeout(r.bind(null, './x'))") == 0
    assert f("paths.forEach(require)") == 0
    assert f("['./x'].forEach(g)") == 0
