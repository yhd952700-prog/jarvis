"""cluster70: callee-as-callback/Promise-combinator/nested
extraction in entry import count.

cluster69 counted for-of/iterator/Proxy.revocable extraction,
but handing the callee over as a callback instead of calling
it (['./x'].forEach/map/filter/flatMap(require), Array.from
(['./x'], require), Promise.resolve('./x').then(require),
setTimeout(require, 0, './x')), Promise combinators and an
identity then-chain (race/any/allSettled, .then(r => r).then
(r => r('./x'))), a callee nested one container deeper
([[require]][0][0], [{r: require}][0].r, ({a: {r: require}})
.a.r), the plural descriptors form, a Set/Map-values
Symbol.iterator step, a named generator declaration and
__non_webpack_require__('./x') still read 0. Short-circuit
iteration guarantees only the first literal; lazy context,
non-eager glob, a wrong nested key and alias assignment stay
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


def test_callee_as_callback():
    f = _module()._entry_static_imports
    assert f("['./x'].forEach(require)") == 1
    assert f("['./a', './b'].forEach(require)") == 2
    assert f("['./x'].map(require)") == 1
    assert f("['./x'].filter(require)") == 1
    assert f("['./x'].flatMap(require)") == 1
    assert f("['./x'].forEach(importScripts)") == 1
    assert f("['./x'].forEach(window.require)") == 1
    assert f("['./x'].forEach(createRequire(import.meta.url))") == 1
    assert f("['./x'].forEach(require, null)") == 1
    assert f("Object.values({a: './x'}).forEach(require)") == 1
    assert f("new Set(['./x']).forEach(require)") == 1
    assert f("Array.from(['./x'], require)") == 1
    assert f("Promise.resolve('./x').then(require)") == 1
    assert f("Promise.resolve(['./x']).then(define)") == 1
    assert f("setTimeout(require, 0, './x')") == 1
    assert f("setInterval(require, 0, './x')") == 1
    assert f("window.setTimeout(require, 0, './x')") == 1
    assert f("setTimeout(require.context, 0, './d')") == 1


def test_promise_combinators_and_nested():
    f = _module()._entry_static_imports
    assert f("Promise.race([require])"
             ".then(r => r('./x'))") == 1
    assert f("Promise.any([require])"
             ".then(r => r('./x'))") == 1
    assert f("Promise.allSettled([require])"
             ".then(([{value: r}]) => r('./x'))") == 1
    assert f("Promise.resolve(require).then(r => r)"
             ".then(r => r('./x'))") == 1
    assert f("[[require]][0][0]('./x')") == 1
    assert f("[{r: require}][0].r('./x')") == 1
    assert f("({a: {r: require}}).a.r('./x')") == 1
    assert f("Object.getOwnPropertyDescriptors"
             "({r: require}).r.value('./x')") == 1
    assert f("Object.getOwnPropertyDescriptors"
             "(window).require.value('./x')") == 1
    assert f("new Set([require])[Symbol.iterator]()"
             ".next().value('./x')") == 1
    assert f("function* g() { yield require; }"
             " g().next().value('./x')") == 1
    assert f("__non_webpack_require__('./x')") == 1
    assert f("__non_webpack_require__`./x`") == 1


def test_short_circuit_lazy_wrong_key_and_alias_uncounted():
    f = _module()._entry_static_imports
    assert f("['./a', './b'].some(require)") == 1
    assert f("['./a', './b'].find(require)") == 1
    assert f("['./x'].forEach(import.meta.glob)") == 0
    assert f("['./x'].forEach(import.meta.globEager)") == 1
    assert f("Promise.resolve('./x')"
             ".then(import.meta.glob)") == 0
    assert f("Promise.allSettled([require.context])"
             ".then(([{value: r}]) => r('./d', 'lazy'))") == 0
    assert f("({a: {r: require.context}})"
             ".a.r('./d', 'lazy')") == 0
    assert f("[{r: require}][0].q('./x')") == 0
    assert f("({a: {r: require}}).b.r('./x')") == 0
    assert f("setTimeout(require, 0)") == 0
    assert f("['./x'].forEach(g)") == 0
    assert f("const r = require; ['./x'].forEach(r)") == 0
    assert f("paths.forEach(require)") == 0
