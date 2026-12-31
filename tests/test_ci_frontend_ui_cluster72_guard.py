"""cluster72: residual scheduler/listener/observer bound
callback, Promise.try/setImmediate/nextTick direct call,
descriptor extraction, unary-prefix IIFE and bracket
numeric/template key or flat depth in entry import count.

cluster71 counted a bound callee handed to setTimeout/
queueMicrotask/requestAnimationFrame or a then, but a bound
callee handed to requestIdleCallback/setImmediate/scheduler
.postTask, a new IntersectionObserver/MutationObserver/
ResizeObserver, addEventListener or navigator.locks.request,
a direct Promise.try(require, './x') / setImmediate(require,
'./x') / process.nextTick(require, './x'), a descriptor
extraction (Object.defineProperties value/get, Object.create
(null, {r: {value: require}}), Reflect.get({r: require},
'r'), _.get/_.result/_.property, Map.prototype.get.call,
Set/Map.prototype.values.call(...).next().value), a
unary-prefix IIFE (!function(r) { r('./x'); }(require),
void/typeof/+/-/~, async/default-parameter/arrow forms), and
a bracket numeric/template key or flat depth ([require]
['0']/[+0]/[0.0]/[0x0]/[`0`], ({r: require})[`r`],
[require].flat(1)[0], [[require]].flat(2)[0]) still read 0.
A bound lazy context / non-eager glob, a wrong descriptor/
Reflect/Map/template key, an uncalled unary function and a
nested flat(0) stay uncounted.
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


def test_residual_bound_scheduler_listener_observer():
    f = _module()._entry_static_imports
    assert f("requestIdleCallback"
             "(require.bind(null, './x'))") == 1
    assert f("setImmediate(require.bind(null, './x'))") == 1
    assert f("process.nextTick"
             "(require.bind(null, './x'))") == 1
    assert f("scheduler.postTask"
             "(require.bind(null, './x'))") == 1
    assert f("new IntersectionObserver"
             "(require.bind(null, './x'))") == 1
    assert f("new MutationObserver"
             "(require.bind(null, './x'))") == 1
    assert f("new ResizeObserver"
             "(require.bind(null, './x'))") == 1
    assert f("new PerformanceObserver"
             "(require.bind(null, './x'))") == 1
    assert f("document.addEventListener"
             "('click', require.bind(null, './x'))") == 1
    assert f("el.addEventListener"
             "('click', require.bind(null, './x'))") == 1
    assert f("navigator.locks.request"
             "('x', require.bind(null, './x'))") == 1


def test_direct_scheduler_call():
    f = _module()._entry_static_imports
    assert f("Promise.try(require, './x')") == 1
    assert f("Promise.try(define, ['./x'])") == 1
    assert f("Promise.try(import.meta.globEager, './x')") == 1
    assert f("Promise.try(require.bind(null, './x'))") == 1
    assert f("setImmediate(require, './x')") == 1
    assert f("process.nextTick(require, './x')") == 1


def test_descriptor_extraction():
    f = _module()._entry_static_imports
    assert f("Object.defineProperties({},"
             " {r:{value:require}}).r('./x')") == 1
    assert f("Object.defineProperties({},"
             " {r:{get:()=>require}}).r('./x')") == 1
    assert f("Object.defineProperties({},"
             " {r:{get(){return require}}}).r('./x')") == 1
    assert f("Object.create(null,"
             " {r:{value:require}}).r('./x')") == 1
    assert f("Object.create(null,"
             " {r:{value:require, enumerable:true}})"
             ".r('./x')") == 1
    assert f("Object.create({},"
             " {r:{get:()=>require}}).r('./x')") == 1
    assert f("Reflect.get({r:require}, 'r')('./x')") == 1
    assert f("_.get({r:require}, 'r')('./x')") == 1
    assert f("_.result({r:require}, 'r')('./x')") == 1
    assert f("_.property('r')({r:require})('./x')") == 1
    assert f("Map.prototype.get.call"
             "(new Map([['r',require]]), 'r')('./x')") == 1
    assert f("Set.prototype.values.call"
             "(new Set([require])).next().value('./x')") == 1
    assert f("Map.prototype.values.call"
             "(new Map([['r',require]]))"
             ".next().value('./x')") == 1


def test_unary_prefix_iife():
    f = _module()._entry_static_imports
    assert f("!function(r){r('./x')}(require)") == 1
    assert f("void function(r){r('./x')}(require)") == 1
    assert f("+function(r){r('./x')}(require)") == 1
    assert f("-function(r){r('./x')}(require)") == 1
    assert f("~function(r){r('./x')}(require)") == 1
    assert f("typeof function(r){r('./x')}(require)") == 1
    assert f("delete function(r){r('./x')}(require)") == 1
    assert f("!async function(r){r('./x')}(require)") == 1
    assert f("!function(r = require){r('./x')}()") == 1
    assert f("void ((r) => r('./x'))(require)") == 1
    assert f("void (async (r) => r('./x'))(require)") == 1


def test_bracket_key_and_flat_depth():
    f = _module()._entry_static_imports
    assert f("[require]['0']('./x')") == 1
    assert f("[require][+0]('./x')") == 1
    assert f("[require][0.0]('./x')") == 1
    assert f("[require][0x0]('./x')") == 1
    assert f("[require][0b0]('./x')") == 1
    assert f("[require][00]('./x')") == 1
    assert f("[require][`0`]('./x')") == 1
    assert f("({r:require})[`r`]('./x')") == 1
    assert f("[require].flat(1)[0]('./x')") == 1
    assert f("[require].flat(Infinity)[0]('./x')") == 1
    assert f("[[require]].flat()[0]('./x')") == 1
    assert f("[[require]].flat(2)[0]('./x')") == 1
    assert f("[[require]].flat(Infinity)[0]('./x')") == 1


def test_lazy_wrong_key_and_uncalled_uncounted():
    f = _module()._entry_static_imports
    assert f("requestIdleCallback(require.context.bind"
             "(null, './d', 'lazy'))") == 0
    assert f("document.addEventListener('click',"
             " import.meta.glob.bind(null, './x'))") == 0
    assert f("Promise.try(require.context, './d', 'lazy')") == 0
    assert f("setImmediate(import.meta.glob, './x')") == 0
    assert f("Object.defineProperties({},"
             " {r:{value:require}}).q('./x')") == 0
    assert f("Object.create(null,"
             " {r:{get:()=>require}}).q('./x')") == 0
    assert f("Reflect.get({r:require}, 'q')('./x')") == 0
    assert f("_.get({r:require}, 'q')('./x')") == 0
    assert f("_.property('q')({r:require})('./x')") == 0
    assert f("Map.prototype.get.call"
             "(new Map([['r',require]]), 'q')('./x')") == 0
    assert f("!function(r){r('./x')}") == 0
    assert f("void function(r){r('./x')}") == 0
    assert f("({r:require})[`q`]('./x')") == 0
    assert f("[[require]].flat(0)[0]('./x')") == 0
    assert f("[require][1]('./x')") == 0
    assert f("const r = require;"
             " requestIdleCallback(r.bind(null, './x'))") == 0
    assert f("Promise.try(g, './x')") == 0
    assert f("document.addEventListener"
             "('click', g.bind(null, './x'))") == 0
