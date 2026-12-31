"""cluster66: optional-chain/array-transform/Set-Map-callback/
generator/Proxy/WeakRef extraction in entry import count.

cluster65 counted array/getter/class extraction and spread
bind/call, but extraction one step further still read 0:
optional-chain extraction ([require]?.[0]?.('./x')), array
transforms ([require].filter(Boolean)[0], .reverse()/
.toReversed()/.flat()[0]), a Set/Map/Object.values forEach
callback, a generator/iterator next().value,
Object.freeze([require])[0], an extracted callee called via
.call, a function-declaration default parameter actually
invoked, new Proxy(require, {}), Array.prototype.at.call,
spread of a Set/Map-values, and new WeakRef(require).deref().
Lazy context, non-eager glob and alias assignment stay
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


def test_optional_chain_and_array_transforms():
    f = _module()._entry_static_imports
    assert f("[require]?.[0]?.('./x')") == 1
    assert f("[define]?.[0]?.(['./a', './b'])") == 2
    assert f("[import.meta.glob]?.[0]?.('./x', {eager: true})") == 1
    assert f("[require].filter(Boolean)[0]('./x')") == 1
    assert f("[require].reverse()[0]('./x')") == 1
    assert f("[require].toReversed()[0]('./x')") == 1
    assert f("[require].flat()[0]('./x')") == 1
    assert f("Object.freeze([require])[0]('./x')") == 1
    assert f("[...new Set([require])][0]('./x')") == 1
    assert f("[...new Map([['r', require]]).values()][0]('./x')") == 1


def test_callback_and_iterator_extraction():
    f = _module()._entry_static_imports
    assert f("new Set([require]).forEach(r => r('./x'))") == 1
    assert f("new Map([['r', require]]).forEach((r) => r('./x'))") == 1
    assert f("Object.values({r: require}).forEach(r => r('./x'))") == 1
    assert f("new Set([define]).forEach(r => r(['./a']))") == 1
    assert f("(function* () { yield require; })()"
             ".next().value('./x')") == 1
    assert f("[require][Symbol.iterator]().next().value('./x')") == 1


def test_proxy_weakref_default_param_and_call():
    f = _module()._entry_static_imports
    assert f("new Proxy(require, {})('./x')") == 1
    assert f("new WeakRef(require).deref()('./x')") == 1
    assert f("function f(r = require) { r('./x'); } f()") == 1
    assert f("[require][0].call(null, './x')") == 1
    assert f("Array.prototype.at.call([require], 0)('./x')") == 1
    assert f("Array.prototype.pop.call([require])('./x')") == 1


def test_lazy_and_alias_stay_uncounted():
    f = _module()._entry_static_imports
    assert f("[require.context]?.[0]?.('./d', true, /x/, 'lazy')") == 0
    assert f("[import.meta.glob].filter(Boolean)[0]('./x')") == 0
    assert f("new Set([require.context])"
             ".forEach(r => r('./d', true, /x/, 'lazy'))") == 0
    assert f("new Proxy(require.context, {})"
             "('./d', true, /x/, 'lazy')") == 0
    assert f("function f(r = require.context)"
             " { r('./d', true, /x/, 'lazy'); } f()") == 0
    assert f("const r = require; r('./x')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
