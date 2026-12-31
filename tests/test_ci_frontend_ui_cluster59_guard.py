"""cluster59: wrapped-callee residue in entry import counting.

cluster57/58 counted double-parenthesised, conditional and
logical-first/second-operand callees, but three everyday
spellings still read 0: three or more wrapping parens
(((require)))('./x'), an optional chain in the conditional
condition (cond?.x ? require : fallback)('./x') (then-branch
and else-member mirror), a pull callee as a middle logical
operand (g || require || fallback)('./x'), and the
else-branch / second operand wrapped in extra parens
((cond ? g : require))('./x') / ((g || require))('./x').
Lazy context, non-eager glob, factory-only define, ensure
and System.import stay uncounted; a call site whose other
operand/branch is itself a pull callee counts once.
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


def test_deep_parens_and_optional_chain_condition():
    f = _module()._entry_static_imports
    assert f("(((require)))('./heavy')") == 1
    assert f("((((define))))(['./a'], () => {})") == 1
    assert f("(((System.register)))(['./a'], () => {})") == 1
    assert f("(((require.context)))('./dir', true, /x/)") == 1
    assert f("(((import.meta.glob)))('./x', {eager: true})") == 1
    assert f("(((importScripts)))('./a')") == 1
    assert f("(((__webpack_require__)))('./heavy')") == 1
    assert f("(cond?.x ? require : fallback)('./heavy')") == 1
    assert f("(a?.b?.c ? define : fallback)(['./a'], () => {})") == 1
    assert f("(cond?.['x'] ? require.context : fallback)('./d', true, /x/)") == 1
    assert f("(a?.() ? import.meta.glob : fallback)('./x', {eager: true})") == 1
    assert f("(cond?.x ? fallback : require.context)('./d', true, /x/)") == 1
    assert f("(cond?.x ? fallback : import.meta.glob)('./x', {eager: true})") == 1
    assert f("((cond?.x ? require : fallback))('./heavy')") == 1


def test_middle_logical_and_extra_paren_else():
    f = _module()._entry_static_imports
    assert f("(g || require || fallback)('./heavy')") == 1
    assert f("(g && define && fallback)(['./a'], () => {})") == 1
    assert f("(g ?? require.context ?? fallback)('./d', true, /x/)") == 1
    assert f("(g || import.meta.glob || fallback)('./x', {eager: true})") == 1
    assert f("(g || System.register || fallback)(['./a'], () => {})") == 1
    assert f("(g || h || importScripts || fallback)('./a')") == 1
    assert f("((g || require || fallback))('./heavy')") == 1
    assert f("((cond ? g : require))('./heavy')") == 1
    assert f("(((cond ? g : define)))(['./a'], () => {})") == 1
    assert f("((g || require))('./heavy')") == 1
    assert f("(((g || require.context)))('./d', true, /x/)") == 1
    assert f("((cond ? g : require.context))('./d', true, /x/)") == 1


def test_lazy_factory_and_no_double_count():
    f = _module()._entry_static_imports
    assert f("(((require.context)))('./d', true, /x/, 'lazy')") == 0
    assert f("(((import.meta.glob)))('./x')") == 0
    assert f("(((define)))(() => {})") == 0
    assert f("(g || require.context || fallback)('./d', true, /x/, 'lazy')") == 0
    assert f("(g || import.meta.glob || fallback)('./x')") == 0
    assert f("(g || require.ensure || fallback)(['./a'], () => {})") == 0
    assert f("(((System.import)))('./heavy')") == 0
    assert f("(cond?.x ? fallback : other)('./heavy')") == 0
    assert f("(require || require || fallback)('./heavy')") == 1
    assert f("(g || require || require)('./heavy')") == 1
    assert f("((cond ? require : require))('./heavy')") == 1
    assert f("((require.context || require))('./d', true, /x/)") == 1
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
