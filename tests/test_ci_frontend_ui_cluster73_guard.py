"""cluster73: lodash/ramda deferred and partial combinators,
prototype iterator borrowed with .call, a path bound in a
later bind, an event-emitter bound handler and a lodash
object-copy extraction in entry import count.

cluster72 counted a bound callee handed to a residual
scheduler/listener/observer, but a lodash/ramda deferred or
partial combinator (_.defer/_.delay(require, './x'),
_.wrap('./x', require)(), _.times(1, require.bind(null,
'./x')), _.partialRight/R.partial/R.partialRight(require,
['./x'])(), R.tap/R.apply/R.call/R.applyTo, R.bind/_.ary/
_.rearg/_.overArgs(require, ...)('./x')), a prototype
iterator borrowed with .call (Array.prototype.forEach.call
(['./x'], require), [].map.call, Set/Map.prototype
.forEach.call), a path bound in a later bind
(require.bind(null).bind(null, './x')()), an event-emitter
bound handler (emitter.on/once/addListener/prependListener
('x', require.bind(null, './x')), el.onclick =
require.bind(null, './x')), and a lodash object-copy
extraction (_.assign/_.defaults/_.merge/_.extend({},
{r: require}).r('./x'), _.pick({r: require}, 'r').r('./x'),
_.omit({r: require, q: 1}, 'q').r('./x')) still read 0.
A bound lazy context / non-eager glob, a wrong copy/pick/
omit key, a bare double bind and short-circuit iteration
past the first literal stay uncounted.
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


def test_lodash_ramda_deferred_partial():
    f = _module()._entry_static_imports
    assert f("_.defer(require, './x')") == 1
    assert f("_.defer(define, ['./x'])") == 1
    assert f("_.delay(require, 0, './x')") == 1
    assert f("_.delay(importScripts, 0, './x.js')") == 1
    assert f("_.wrap('./x', require)()") == 1
    assert f("_.wrap(['./x'], define)()") == 1
    assert f("_.times(1, require.bind(null, './x'))") == 1
    assert f("_.partialRight(require, './x')()") == 1
    assert f("R.partial(require, ['./x'])()") == 1
    assert f("R.partialRight(require, ['./x'])()") == 1
    assert f("R.tap(require, './x')") == 1
    assert f("R.apply(require, ['./x'])") == 1
    assert f("R.call(require, './x')") == 1
    assert f("R.applyTo('./x', require)") == 1
    assert f("R.bind(require, null)('./x')") == 1
    assert f("_.ary(require, 1)('./x')") == 1
    assert f("_.rearg(require, 0)('./x')") == 1
    assert f("_.overArgs(require, [])('./x')") == 1
    assert f("_.defer(import.meta.glob, './x',"
             " {eager: true})") == 1


def test_prototype_iterator_call():
    f = _module()._entry_static_imports
    assert f("Array.prototype.forEach.call"
             "(['./x'], require)") == 1
    assert f("Array.prototype.map.call(['./x'], require)") == 1
    assert f("Array.prototype.filter.call"
             "(['./x'], require)") == 1
    assert f("Array.prototype.flatMap.call"
             "(['./x'], require)") == 1
    assert f("[].forEach.call(['./x'], require)") == 1
    assert f("[].map.call(['./x'], require)") == 1
    assert f("Array.prototype.forEach.call"
             "(['./a', './b'], require)") == 2
    assert f("Array.prototype.find.call(['./x'], require)") == 1
    assert f("Array.prototype.some.call"
             "(['./a', './b'], require)") == 1
    assert f("Array.prototype.every.call"
             "(['./x'], require)") == 1
    assert f("Array.prototype.reduce.call"
             "(['./a', './b'], require)") == 1
    assert f("Set.prototype.forEach.call"
             "(new Set(['./x']), require)") == 1
    assert f("Map.prototype.forEach.call"
             "(new Map([['k', './x']]), require)") == 1


def test_later_bind_and_emitter_handler():
    f = _module()._entry_static_imports
    assert f("require.bind(null).bind(null, './x')()") == 1
    assert f("require.bind(null).bind(null)"
             ".bind(null, './x')()") == 1
    assert f("emitter.on('x', require.bind(null, './x'))") == 1
    assert f("emitter.once('x',"
             " require.bind(null, './x'))") == 1
    assert f("socket.on('data',"
             " require.bind(null, './x'))") == 1
    assert f("ee.addListener('x',"
             " require.bind(null, './x'))") == 1
    assert f("emitter.prependListener('x',"
             " require.bind(null, './x'))") == 1
    assert f("emitter.prependOnceListener('x',"
             " require.bind(null, './x'))") == 1
    assert f("process.on('exit',"
             " require.bind(null, './x'))") == 1
    assert f("process.once('exit',"
             " require.bind(null, './x'))") == 1
    assert f("el.onclick = require.bind(null, './x')") == 1
    assert f("window.onload = require.bind(null, './x')") == 1
    assert f("document.onkeydown ="
             " require.bind(null, './x')") == 1


def test_lodash_object_copy_extraction():
    f = _module()._entry_static_imports
    assert f("_.assign({}, {r: require}).r('./x')") == 1
    assert f("_.assignIn({}, {r: require}).r('./x')") == 1
    assert f("_.extend({}, {r: require}).r('./x')") == 1
    assert f("_.defaults({}, {r: require}).r('./x')") == 1
    assert f("_.defaultsDeep({}, {r: require}).r('./x')") == 1
    assert f("_.merge({}, {r: require}).r('./x')") == 1
    assert f("_.pick({r: require}, 'r').r('./x')") == 1
    assert f("_.omit({r: require, q: 1}, 'q').r('./x')") == 1


def test_lazy_wrong_key_and_bare_uncounted():
    f = _module()._entry_static_imports
    assert f("_.defer(g, './x')") == 0
    assert f("_.defer(import.meta.glob, './x')") == 0
    assert f("_.delay(require.context, 0, './d', 'lazy')") == 0
    assert f("_.wrap('./x', g)()") == 0
    assert f("_.times(1, require.context.bind"
             "(null, './d', 'lazy'))") == 0
    assert f("R.tap(g, './x')") == 0
    assert f("R.partial(g, ['./x'])()") == 0
    assert f("R.partial(require.context,"
             " ['./d', 'lazy'])()") == 0
    assert f("Array.prototype.forEach.call(['./x'], g)") == 0
    assert f("Array.prototype.reduce.call(['./x'], require)") == 0
    assert f("require.bind(null).bind(null, './x')") == 0
    assert f("emitter.on('x', g.bind(null, './x'))") == 0
    assert f("emitter.on('x', require.context.bind"
             "(null, './d', 'lazy'))") == 0
    assert f("emitter.on('x',"
             " import.meta.glob.bind(null, './x'))") == 0
    assert f("el.onclick = g.bind(null, './x')") == 0
    assert f("_.assign({}, {r: require}).q('./x')") == 0
    assert f("_.assign({}, {r: require.context})"
             ".r('./d', 'lazy')") == 0
    assert f("_.pick({r: require}, 'q').r('./x')") == 0
    assert f("_.omit({r: require, q: 1}, 'r').r('./x')") == 0
