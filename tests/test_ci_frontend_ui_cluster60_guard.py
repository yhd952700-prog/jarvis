"""cluster60: parenthesised / assignment branch-operand callees.

cluster57-59 counted wrapped callees (double parens,
conditional branches, logical operands, middle operands), but
a callee parenthesised in place inside a branch/operand --
((require) || g)('./x'), (a ? (require) : g)('./x'),
(g || (require.context))('./x'), (g || (require) || h)('./x')
-- and an assignment-expression callee -- (a ? x = require :
g)('./x'), (x = require || g)('./x'), (x = require.context)
('./x'), (x = import.meta.glob)('./x', {eager: true}) -- all
read 0. Plain assignment callees already counted through the
')' before '('; member/glob assignment callees did not.
Lazy context, non-eager glob and factory-only define stay
uncounted; a call site whose other branch/operand is itself
a pull callee counts once. Nested ternary callees
(a ? b ? require : g : h) and wrapped Reflect/indirect
callees remain recorded exclusions.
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


def test_parenthesised_branch_and_operand():
    f = _module()._entry_static_imports
    assert f("((require) || g)('./heavy')") == 1
    assert f("((define) || g)(['./a'], () => {})") == 1
    assert f("((createRequire) || g)(url)('./heavy')") == 1
    assert f("(a ? (require) : g)('./heavy')") == 1
    assert f("(a ? ((require)) : g)('./heavy')") == 1
    assert f("(a ? (importScripts) : g)('./a')") == 1
    assert f("(a ? (import.meta.glob) : g)('./x', {eager: true})") == 1
    assert f("(a ? g : (require.context))('./d', true, /x/)") == 1
    assert f("(a ? g : (import.meta.glob))('./x', {eager: true})") == 1
    assert f("(g || (require.context))('./d', true, /x/)") == 1
    assert f("(g || (System.register))(['./a'], () => {})") == 1
    assert f("(g || (require) || h)('./heavy')") == 1
    assert f("(g || (require.context) || h)('./d', true, /x/)") == 1
    assert f("(a ? (require || g) : h)('./heavy')") == 1
    assert f("(a ? g : (require || h))('./heavy')") == 1


def test_assignment_expression_callee():
    f = _module()._entry_static_imports
    assert f("(x = require.context)('./d', true, /x/)") == 1
    assert f("(x ??= require.context)('./d', true, /x/)") == 1
    assert f("(x.y = require.context)('./d', true, /x/)") == 1
    assert f("(x = import.meta.glob)('./x', {eager: true})") == 1
    assert f("(x = import.meta.globEager)('./x')") == 1
    assert f("(a ? x = require : g)('./heavy')") == 1
    assert f("(a ? x = define : g)(['./a'], () => {})") == 1
    assert f("(a ? x = require.context : g)('./d', true, /x/)") == 1
    assert f("(a ? g : x = require.context)('./d', true, /x/)") == 1
    assert f("(x = require || g)('./heavy')") == 1
    assert f("(g || x = require.context)('./d', true, /x/)") == 1
    assert f("(g || (x = require.context))('./d', true, /x/)") == 1
    assert f("(a ? (x = require) : g)('./heavy')") == 1
    assert f("(g || (x = require) || h)('./heavy')") == 1


def test_lazy_factory_and_no_double_count():
    f = _module()._entry_static_imports
    assert f("(x = require.context)('./d', true, /x/, 'lazy')") == 0
    assert f("(x = import.meta.glob)('./x')") == 0
    assert f("(a ? (require.context) : g)('./d', true, /x/, 'lazy')") == 0
    assert f("(a ? (import.meta.glob) : g)('./x')") == 0
    assert f("((define) || g)(() => {})") == 0
    assert f("(g || (require.context) || h)('./d', true, /x/, 'lazy')") == 0
    assert f("(a ? (other) : g)('./heavy')") == 0
    assert f("(x = other)('./heavy')") == 0
    assert f("(a ? (require) : (require.context))('./heavy')") == 1
    assert f("((require) || (require.context))('./heavy')") == 1
    assert f("(a ? require : (require.context))('./heavy')") == 1
    assert f("((require.context) || require)('./d', true, /x/)") == 1
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
