"""cluster57: wrapped callee expression pulls.

_entry_static_imports knew only callees sitting immediately
before the call paren, so a wrapped callee read 0 in every
spelling: double-parenthesised ((require))('./x') /
((define))([...]) / ((System.register))([...]),
parenthesised or sequence member callees
(require.context)(...) / (0, import.meta.glob)(...,
{eager: true}), the then-branch of a conditional callee
(cond ? require : fallback)('./x') and its else-branch
member mirror (cond ? fallback : require.context)(...),
and a logical first operand (require || fallback)('./x') /
(define ?? fallback)([...]) / (importScripts &&
fallback)('./x') with its second-operand member mirror.
Optional-call tails pull the same way. Lazy context modes,
non-eager glob, factory-only define and a wrapped call
whose other branch is itself a counted pull callee (one
call site) stay uncounted / not double-counted. A
condition containing parentheses ((check() ? require :
fallback)('./x')) is a recorded exclusion.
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


def test_double_parenthesised_and_member_wrapped_counted():
    f = _module()._entry_static_imports
    assert f("((require))('./heavy')") == 1
    assert f("((define))(['./a', './b'], () => {})") == 2
    assert f("((importScripts))('./a', './b')") == 2
    assert f("((System.register))(['./a'], () => {})") == 1
    assert f("((require.include))('./heavy')") == 1
    assert f("((__webpack_require__))('./heavy')") == 1
    assert f("(require.context)('./dir', true, /x/)") == 1
    assert f("(0, require.context)('./dir', true, /x/)") == 1
    assert f("(import.meta.glob)('./x', {eager: true})") == 1
    assert f("(0, import.meta.glob)('./x', {eager: true})") == 1
    assert f("((import.meta.globEager))('./x')") == 1


def test_conditional_callee_counted():
    f = _module()._entry_static_imports
    assert f("(cond ? require : fallback)('./heavy')") == 1
    assert f("(cond ? define : fallback)(['./a', './b'], () => {})") == 2
    assert f("(cond ? importScripts : fallback)('./a', './b')") == 2
    assert f("(cond ? System.register : fallback)(['./a'], () => {})") == 1
    assert f("(cond ? System['register'] : fallback)(['./a'], () => {})") == 1
    assert f("(cond ? require.context : fallback)('./dir', true, /x/)") == 1
    assert f("(cond ? fallback : require.context)('./dir', true, /x/)") == 1
    assert f("(cond ? import.meta.glob : fallback)('./x', {eager: true})") == 1
    assert f("(cond ? fallback : import.meta.glob)('./x', {eager: true})") == 1
    assert f("(cond ? require.include : fallback)('./heavy')") == 1
    assert f("(cond ? createRequire : fallback)(import.meta.url)('./heavy')") == 1
    assert f("(cond ? window.require : fallback)('./heavy')") == 1
    assert f("(cond ? require : fallback)?.('./heavy')") == 1


def test_logical_first_operand_counted():
    f = _module()._entry_static_imports
    assert f("(require || fallback)('./heavy')") == 1
    assert f("(require ?? fallback)('./heavy')") == 1
    assert f("(require && fallback)('./heavy')") == 1
    assert f("(define || fallback)(['./a'], () => {})") == 1
    assert f("(requirejs || fallback)(['./a'], () => {})") == 1
    assert f("(importScripts && fallback)('./a')") == 1
    assert f("(System.register || fallback)(['./a'], () => {})") == 1
    assert f("(require.context || fallback)('./dir', true, /x/)") == 1
    assert f("(fallback || require.context)('./dir', true, /x/)") == 1
    assert f("(import.meta.glob || fallback)('./x', {eager: true})") == 1
    assert f("(createRequire || fallback)(import.meta.url)('./heavy')") == 1
    assert f("(__webpack_require__ || fallback)('./heavy')") == 1


def test_lazy_factory_and_no_double_count():
    f = _module()._entry_static_imports
    assert f("(cond ? require.context : fallback)('./dir', true, /x/, 'lazy')") == 0
    assert f("(cond ? fallback : require.context)('./dir', true, /x/, 'lazy')") == 0
    assert f("(cond ? import.meta.glob : fallback)('./x')") == 0
    assert f("(fallback || import.meta.glob)('./x')") == 0
    assert f("(cond ? define : fallback)(() => {})") == 0
    assert f("((define))(() => {})") == 0
    assert f("(require || require)('./heavy')") == 1
    assert f("(define || define)(['./a', './b'], () => {})") == 2
    assert f("(cond ? require : define)(['./a'], () => {})") == 1
    assert f("(require.context || require.context)('./dir', true, /x/)") == 1
    assert f("(cond ? fallback : fallback)('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
