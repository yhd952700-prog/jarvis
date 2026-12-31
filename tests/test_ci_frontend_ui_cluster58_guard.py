"""cluster58: conditional callee with a parenthesised condition.

cluster57 counted the then-branch of a conditional callee
(cond ? require : fallback)('./x'), but its pattern forbade
parentheses in the condition, so the everyday spelling
(check() ? require : fallback)('./x') read 0, and the
else-branch member mirror (check() ? fallback :
require.context)(...) read 0 too (the plain else-branch
already counted). The condition may contain nested
parenthesised calls and quoted strings; lazy context,
non-eager glob, factory-only define and a quoted
'? require :' inside the condition stay uncounted, and a
wrapped call whose other branch is itself a counted pull
callee is one call site, not double-counted.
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


def test_parenthesised_condition_then_branch_counted():
    f = _module()._entry_static_imports
    assert f("(check() ? require : fallback)('./heavy')") == 1
    assert f("(a.b() ? require : fallback)('./heavy')") == 1
    assert f("((check()) ? require : fallback)('./heavy')") == 1
    assert f("(check(1, 2) ? require : fallback)?.('./heavy')") == 1
    assert f("(check(')') ? require : fallback)('./heavy')") == 1
    assert f("(check(()=>true) ? require : fallback)('./heavy')") == 1
    assert f("(check({a: 1}) ? require : fallback)('./heavy')") == 1
    assert f("(check(a?b:c) ? require : fallback)('./heavy')") == 1
    assert f("(check() ? define : fallback)(['./a', './b'], () => {})") == 2
    assert f("(check() ? importScripts : fallback)('./a', './b')") == 2
    assert f("(check() ? System.register : fallback)(['./a'], () => {})") == 1
    assert f("(check() ? require.context : fallback)('./dir', true, /x/)") == 1
    assert f("(check() ? import.meta.glob : fallback)('./x', {eager: true})") == 1
    assert f("(check() ? createRequire : fallback)(import.meta.url)('./heavy')") == 1
    assert f("(check() ? require : check2() ? fallback : other)('./heavy')") == 1


def test_parenthesised_condition_else_member_counted():
    f = _module()._entry_static_imports
    assert f("(check() ? fallback : require.context)('./dir', true, /x/)") == 1
    assert f("(check() ? fallback : import.meta.glob)('./x', {eager: true})") == 1
    assert f("(check() ? fallback : require)('./heavy')") == 1


def test_lazy_factory_quoted_and_no_double_count():
    f = _module()._entry_static_imports
    assert f("(check() ? require.context : fallback)('./dir', true, /x/, 'lazy')") == 0
    assert f("(check() ? fallback : require.context)('./dir', true, /x/, 'lazy')") == 0
    assert f("(check() ? import.meta.glob : fallback)('./x')") == 0
    assert f("(check() ? fallback : import.meta.glob)('./x')") == 0
    assert f("(check() ? define : fallback)(() => {})") == 0
    assert f("(check('? require : x') ? fallback : other)('./heavy')") == 0
    assert f("(check() ? fallback : fallback)('./heavy')") == 0
    assert f("(check() ? require : require)('./heavy')") == 1
    assert f("(check() ? require.context : require.context)('./dir', true, /x/)") == 1
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
