"""cluster68: tagged-template/Promise/callback/computed-key
extraction in entry import count.

cluster67 counted IIFE-parameter/with/Proxy-get extraction,
but a tagged-template callee (require`./x`), a Promise/async
extraction (Promise.resolve(require).then(r => r('./x'))),
callback residue ([require].flatMap, Object.entries
destructured entry, Array.from mapFn) and a computed key
extracted from a literal container (window[['require'][0]])
still read 0. Lazy context, non-eager glob, a tagged glob
(no eager option) and alias assignment stay uncounted.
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


def test_tagged_template_callee():
    f = _module()._entry_static_imports
    assert f("require`./x`") == 1
    assert f("window.require`./x`") == 1
    assert f("(require)`./x`") == 1
    assert f("require.resolve`./x`") == 1
    assert f("require.include`./x`") == 1
    assert f("require.context`./d`") == 1
    assert f("importScripts`./x`") == 1
    assert f("__webpack_require__`./x`") == 1
    assert f("createRequire(import.meta.url)`./x`") == 1
    assert f("require`./x${1}`") == 1


def test_promise_async_extraction():
    f = _module()._entry_static_imports
    assert f("Promise.resolve(require).then(r => r('./x'))") == 1
    assert f("Promise.resolve(require).then(function (r) "
             "{ r('./x'); })") == 1
    assert f("Promise.all([require]).then(([r]) => r('./x'))") == 1
    assert f("new Promise(res => res(require))"
             ".then(r => r('./x'))") == 1
    assert f("(await Promise.resolve(require))('./x')") == 1
    assert f("(await (async () => require)())('./x')") == 1
    assert f("(await (async () => { return require; })())"
             "('./x')") == 1
    assert f("Promise.resolve(define)"
             ".then(r => r(['./x'], () => {}))") == 1


def test_callback_and_computed_key_residue():
    f = _module()._entry_static_imports
    assert f("[require].flatMap(r => r('./x'))") == 1
    assert f("[require].some(r => r('./x'))") == 1
    assert f("[require].every(r => r('./x'))") == 1
    assert f("[require].filter(r => r('./x'))") == 1
    assert f("[require].find(r => r('./x'))") == 1
    assert f("[require].reduce((_, r) => r('./x'), null)") == 1
    assert f("Object.values({r: require}).map(r => r('./x'))") == 1
    assert f("Object.values({r: require})"
             ".flatMap(r => r('./x'))") == 1
    assert f("Object.entries({r: require})"
             ".forEach(([k, r]) => r('./x'))") == 1
    assert f("Object.entries({r: require})"
             ".map(([k, r]) => r('./x'))") == 1
    assert f("Array.from([require], r => r('./x'))") == 1
    assert f("window[['require'][0]]('./x')") == 1
    assert f("require[['context'][0]]('./d')") == 1
    assert f("window[Object.keys({require: 1})[0]]('./x')") == 1
    assert f("System[['register'][0]](['./x'], () => {})") == 1


def test_lazy_and_alias_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("import.meta.glob`./x`") == 0
    assert f("Promise.resolve(require.context)"
             ".then(r => r('./d', 'lazy'))") == 0
    assert f("Promise.resolve(import.meta.glob)"
             ".then(r => r('./x'))") == 0
    assert f("Promise.resolve(import.meta.glob)"
             ".then(r => r('./x', {eager: true}))") == 1
    assert f("require[Object.keys({context: 1})[0]]"
             "('./d', 'lazy')") == 0
    assert f("Promise.resolve(g).then(r => r('./x'))") == 0
    assert f("[g].flatMap(r => r('./x'))") == 0
    assert f("window[['g'][0]]('./x')") == 0
    assert f("const r = require; r('./x')") == 0
