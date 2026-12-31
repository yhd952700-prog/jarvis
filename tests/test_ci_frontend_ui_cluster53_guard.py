"""cluster53: comment/paren argument gaps, Reflect.construct,
parenthesised callee, bracket-verb double-indirect pulls.

_entry_static_imports counted require('./x') but a comment gap
or parentheses around the specifier (require(/*c*/'./x'),
require(('./x')), require.include/resolve likewise) read 0.
Reflect.apply(callee, ...) counted but Reflect.construct
(callee, [args]) -- the same invocation -- and a parenthesised
callee (Reflect.apply((require), ...)) read 0, as did bracket
verb access in double-indirect pulls (require['call']['call'],
Function.prototype['call'].call, Function['prototype'].call
.call) and a parenthesised double-indirect callee. Lazy
context/glob, resolveWeak, require.ensure, bare bind, alias
assignment and the triple-indirect chain (which collapses to a
bare Function.prototype.call and pulls nothing) stay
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


def test_comment_and_paren_argument_counted():
    f = _module()._entry_static_imports
    assert f("require(/*c*/'./heavy')") == 1
    assert f("require(//c\n'./heavy')") == 1
    assert f("require(('./heavy'))") == 1
    assert f("require((('./heavy')))") == 1
    assert f("require((/*c*/'./heavy'))") == 1
    assert f("require?.(/*c*/'./heavy')") == 1
    assert f("window['require'](('./heavy'))") == 1
    assert f("require.include(/*c*/'./heavy')") == 1
    assert f("require.resolve(('./heavy'))") == 1
    assert f("require.include?.(/*c*/'./heavy')") == 1
    assert f("require.resolve?.(('./heavy'))") == 1


def test_reflect_construct_and_paren_callee_counted():
    f = _module()._entry_static_imports
    assert f("Reflect.construct(require, ['./heavy'])") == 1
    assert f("Reflect.construct(define, [['./a', './b']])") == 2
    assert f("Reflect['construct'](require, ['./heavy'])") == 1
    assert f("Reflect?.construct(require, ['./heavy'])") == 1
    assert f("Reflect.construct?.(require, ['./heavy'])") == 1
    assert f("globalThis['Reflect'].construct(require, ['./heavy'])") == 1
    assert f("Reflect.construct(window['require'], ['./heavy'])") == 1
    assert f("Reflect.construct(require.context, ['./x', true])") == 1
    assert f("Reflect.apply((require), null, ['./heavy'])") == 1
    assert f("Reflect.apply((window.define), null, [['./a']])") == 1
    assert f("Reflect.construct((require), ['./heavy'])") == 1


def test_bracket_verb_double_indirect_counted():
    f = _module()._entry_static_imports
    assert f("require['call']['call'](require, null, './heavy')") == 1
    assert f("require['call'].call(require, null, './heavy')") == 1
    assert f("require.call['call'](require, null, './heavy')") == 1
    assert f("require['apply']['call'](require, null, ['./heavy'])") == 1
    assert f("Function.prototype['call'].call(require, null, './heavy')") == 1
    assert f("Function['prototype'].call.call(require, null, './heavy')") == 1
    assert f("Function.prototype.call.call((require), null, './heavy')") == 1
    assert f("require.call.call((require), null, './heavy')") == 1


def test_lazy_and_uninvoked_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("import('./heavy')") == 0
    assert f("require.ensure(['./a'], () => {})") == 0
    assert f("require.resolveWeak(/*c*/'./heavy')") == 0
    assert f("require.bind(null, './heavy')") == 0
    assert f("const r = require; r('./heavy')") == 0
    assert f("Reflect.construct(require.context, ['./x', true, /.*/, 'lazy'])") == 0
    assert f("Reflect.construct(import.meta.glob, ['./x/*'])") == 0
    assert f("Reflect.construct(other, ['./heavy'])") == 0
    assert f("require.call.call.call(require, null, './heavy')") == 0
    assert f("require()") == 0
    assert f("require((x))") == 0
