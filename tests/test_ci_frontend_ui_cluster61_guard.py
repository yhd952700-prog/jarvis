"""cluster61: nested-ternary, wrapped indirect, sequence callees.

cluster57-60 counted wrapped callees (parens, conditional
branches, logical/middle operands, parenthesised and
assignment branch callees), but three families still read 0:
a nested-ternary callee (a ? b ? require : g : h)('./x') /
(a ? g : b ? require : h)('./x'); a wrapped indirect callee
in the then-branch / first / middle operand
((a ? require.call : g)(null, './x'),
(a ? Reflect.apply : g)(require, null, ['./x']),
(a ? Function.prototype.call.call : g)(require, null,
'./x'), mirror included for double-indirect); and a
sequence-expression callee ((g, require.context)(...),
(a ? (0, require) : g)('./x')). Lazy context, non-eager
glob, a factory-only define, a bare bind and a pull name
discarded earlier in a sequence stay uncounted; a call site
whose other branch/operand already counted counts once.
Alias assignment after the fact and variable deps/eager
options remain recorded exclusions.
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


def test_nested_ternary_callee():
    f = _module()._entry_static_imports
    assert f("(a ? b ? require : g : h)('./x')") == 1
    assert f("(a ? b ? g : require : h)('./x')") == 1
    assert f("(a ? g : b ? require : h)('./x')") == 1
    assert f("(a ? b ? require.context : g : h)('./d', true, /x/)") == 1
    assert f("(a ? b ? import.meta.glob : g : h)('./x', {eager: true})") == 1
    assert f("(a ? b ? define : g : h)(['./a'], () => {})") == 1
    assert f("(a ? b ? c ? require : g : h : i)('./x')") == 1
    assert f("(a ? g : b ? c ? require : h : i)('./x')") == 1
    assert f("(a ? b ? require : require.context : h)('./x')") == 1


def test_wrapped_indirect_callee():
    f = _module()._entry_static_imports
    assert f("(a ? require.call : g)(null, './x')") == 1
    assert f("(require.call || g)(null, './x')") == 1
    assert f("(g || require.call || h)(null, './x')") == 1
    assert f("(a ? define.call : g)(null, ['./a'], () => {})") == 1
    assert f("(a ? importScripts.call : g)(null, './a')") == 1
    assert f("(a ? System.register.call : g)(null, ['./a'], () => {})") == 1
    assert f("(a ? require.context.call : g)(null, './d', true, /x/)") == 1
    assert f("(a ? import.meta.glob.call : g)(null, './x', {eager: true})") == 1
    assert f("(a ? (require.call) : g)(null, './x')") == 1
    assert f("(a ? require.bind : g)(null, './x')()") == 1
    assert f("(a ? Reflect.apply : g)(require, null, ['./x'])") == 1
    assert f("(Reflect.apply || g)(require, null, ['./x'])") == 1
    assert f("(g || Reflect.apply || h)(require, null, ['./x'])") == 1
    assert f("(a ? Reflect.construct : g)(require, ['./x'])") == 1
    assert f("(a ? Function.prototype.call.call : g)(require, null, './x')") == 1
    assert f("(a ? g : Function.prototype.call.call)(require, null, './x')") == 1
    assert f("(g || require.call.call)(require, null, './x')") == 1
    assert f("(a ? g : (require.call))(null, './x')") == 1
    assert f("((a ? g : require.call))(null, './x')") == 1


def test_sequence_callee():
    f = _module()._entry_static_imports
    assert f("(g, require.context)('./d', true, /x/)") == 1
    assert f("(g, import.meta.glob)('./x', {eager: true})") == 1
    assert f("(check(), require.context)('./d', true, /x/)") == 1
    assert f("(g, (require.context))('./d', true, /x/)") == 1
    assert f("((g, require))('./x')") == 1
    assert f("(a ? (0, require) : g)('./x')") == 1
    assert f("(a ? (check(), require) : g)('./x')") == 1
    assert f("(a ? g : (0, require.context))('./d', true, /x/)") == 1
    assert f("(g || (0, require.context))('./d', true, /x/)") == 1


def test_lazy_factory_and_no_double_count():
    f = _module()._entry_static_imports
    assert f("(a ? b ? require.context : g : h)('./d', true, /x/, 'lazy')") == 0
    assert f("(a ? b ? import.meta.glob : g : h)('./x')") == 0
    assert f("(a ? b ? define : g : h)(() => {})") == 0
    assert f("(a ? require.context.call : g)(null, './d', true, /x/, 'lazy')") == 0
    assert f("(a ? import.meta.glob.call : g)(null, './x')") == 0
    assert f("(a ? define.call : g)(null, () => {})") == 0
    assert f("(a ? require.bind : g)(null, './x')") == 0
    assert f("(a ? Reflect.apply : g)(g, null, ['./x'])") == 0
    assert f("(require, g)('./x')") == 0
    assert f("(a ? (require, g) : h)('./x')") == 0
    assert f("(0, require.context)('./d', true, /x/, 'lazy')") == 0
    assert f("(a ? require : b ? require.context : h)('./x')") == 1
    assert f("(a ? b ? require : g : require)('./x')") == 1
    assert f("(a ? g : require.call)(null, './x')") == 1
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
