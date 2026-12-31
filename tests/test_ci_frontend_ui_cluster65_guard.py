"""cluster65: array/getter/class extraction, spread bind/call.

cluster64 counted Reflect.get/Object/Map/Set extraction,
transformed keys and bind-then-call, but extraction one
step further still read 0: array extraction
([require].at(0)('./x'), .pop()/.shift()/.find(cb),
.slice()[0], .concat()[0], Array.from/of and the callback
form [require].forEach(r => r('./x'))), a getter/method/
class-field extraction (({get r() { return require; }}).r
('./x'), class C { static r = require; } C.r('./x')), and
a spread bind/call (define.bind(...[null])([...]),
Function.prototype.bind.call(...[require, null])('./x'),
createRequire(url).call(null, ...['./x'])). Lazy context,
non-eager glob, a wrong getter/class key, a bare bind and
alias assignment stay uncounted.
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


def test_array_extraction():
    f = _module()._entry_static_imports
    assert f("[require].at(0)('./x')") == 1
    assert f("[require].at(-1)('./x')") == 1
    assert f("[require].pop()('./x')") == 1
    assert f("[require].shift()('./x')") == 1
    assert f("[require].find(() => true)('./x')") == 1
    assert f("[require.context].find(r => true)('./d', true)") == 1
    assert f("[require].slice()[0]('./x')") == 1
    assert f("[require].concat()[0]('./x')") == 1
    assert f("Array.from([require])[0]('./x')") == 1
    assert f("Array.of(require)[0]('./x')") == 1
    assert f("Array.of(define)[0](['./a', './b'])") == 2
    assert f("[require].forEach(r => r('./x'))") == 1
    assert f("[require].map((r) => r('./x'))") == 1
    assert f("[define].forEach(function (r) { r(['./a']) })") == 1
    assert f("[require.context].forEach(r => r('./d', true))") == 1
    assert f("[import.meta.glob].forEach("
             "r => r('./x', {eager: true}))") == 1


def test_getter_method_class_extraction():
    f = _module()._entry_static_imports
    assert f("({get r() { return require; }}).r('./x')") == 1
    assert f("({get r() { return require.context; }})"
             ".r('./d', true)") == 1
    assert f("({get r() { return require; }})['r']('./x')") == 1
    assert f("({r() { return require; }}).r()('./x')") == 1
    assert f("class C { static r = require; } C.r('./x')") == 1
    assert f("class C { static r = require.context; }"
             " C.r('./d', true)") == 1
    assert f("class C { r = require; } new C().r('./x')") == 1
    assert f("new (class { r = require; })().r('./x')") == 1
    assert f("class C { static r = createRequire(url); }"
             " C.r('./x')") == 1


def test_spread_bind_call():
    f = _module()._entry_static_imports
    assert f("define.bind(...[null])(['./a', './b'])") == 2
    assert f("import.meta.glob.bind(...[null])"
             "('./x', {eager: true})") == 1
    assert f("System.register.bind(...[null])(['./a'])") == 1
    assert f("importScripts.bind(...[null])('./x.js')") == 1
    assert f("require.bind(...[null])('./x')") == 1
    assert f("Function.prototype.bind.call"
             "(...[require, null])('./x')") == 1
    assert f("Function.prototype.bind.apply"
             "(...[require, [null]])('./x')") == 1
    assert f("createRequire(url).call(null, ...['./x'])") == 1
    assert f("module.createRequire(url).call(null, ...['./x'])") == 1


def test_lazy_wrong_key_and_bare_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("[require.context].at(0)('./d', true, /x/, 'lazy')") == 0
    assert f("[import.meta.glob].pop()('./x')") == 0
    assert f("[require.context].forEach("
             "r => r('./d', true, /x/, 'lazy'))") == 0
    assert f("({get r() { return require; }}).s('./x')") == 0
    assert f("({get r() { return require.context; }})"
             ".r('./d', true, /x/, 'lazy')") == 0
    assert f("class C { static r = require; } C.s('./x')") == 0
    assert f("new (class { r = require; })().s('./x')") == 0
    assert f("define.bind(...[null])") == 0
    assert f("require.context.bind(...[null])"
             "('./d', true, /x/, 'lazy')") == 0
    assert f("import.meta.glob.bind(...[null])('./x')") == 0
    assert f("const r = require; r('./x')") == 0
    assert f("const {require: r} = window; r('./x')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
