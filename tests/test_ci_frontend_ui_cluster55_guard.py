"""cluster55: createRequire/webpack/escaped-name/truthy-eager pulls.

_entry_static_imports knew only the plain spellings, so
createRequire(import.meta.url)('./heavy') (also ?.() and
.resolve), __webpack_require__('./heavy') / (123),
unicode-escaped identifiers (requ\\u0069re, def\\u0069ne,
System.reg\\u0069ster, Reflect.\\u0061pply, {eag\\u0065r: true}),
truthy non-boolean eager values (eager: 2 / 10 / 0.5 / -1 /
'x' / [] / {} / Boolean(1) / !!'x' / !'' / ~0 / Symbol())
and parenthesised Reflect / double-indirect callees
((Reflect.apply)(...), (Function.prototype.call).call(...))
all read 0. Lazy import/glob, falsy eager values,
__webpack_require__.e, require.ensure/resolveWeak, a bare
bind and alias calls stay uncounted.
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


def test_create_require_and_webpack_pulls_counted():
    f = _module()._entry_static_imports
    assert f("createRequire(import.meta.url)('./heavy')") == 1
    assert f("createRequire(import.meta.url)?.('./heavy')") == 1
    assert f("(createRequire(import.meta.url))('./heavy')") == 1
    assert f("createRequire(import.meta.url).resolve('./heavy')") == 1
    assert f("module.createRequire(import.meta.url)('./heavy')") == 1
    assert f("__webpack_require__('./heavy')") == 1
    assert f("__webpack_require__(123)") == 1
    assert f("(__webpack_require__)('./heavy')") == 1


def test_unicode_escaped_identifiers_counted():
    f = _module()._entry_static_imports
    assert f(r"requ\u0069re('./heavy')") == 1
    assert f(r"\u0072equire('./heavy')") == 1
    assert f(r"def\u0069ne(['./heavy'], () => {})") == 1
    assert f(r"Syst\u0065m.register(['./a'], () => {})") == 1
    assert f(r"require.c\u006fntext('./d', true, /x/)") == 1
    assert f(r"require.includ\u0065('./heavy')") == 1
    assert f(r"importScr\u0069pts('./a.js')") == 1
    assert f(r"Reflect.\u0061pply(require, null, ['./heavy'])") == 1
    assert f(r"require.\u0063all(null, './heavy')") == 1
    assert f(r"import.meta.glob('./x', {eag\u0065r: true})") == 1


def test_truthy_eager_values_counted():
    f = _module()._entry_static_imports
    for value in ("2", "10", "1.5", "0.5", "-1", "1n", "0x10",
                  "Infinity", "'x'", "'false'", "[]", "{}",
                  "Boolean(1)", "!!'x'", "!''", "!null", "~0",
                  "/x/", "function() {}", "class {}", "new Map()",
                  "`x`", "Symbol()"):
        assert f("import.meta.glob('./x', {eager: %s})" % value) == 1, value


def test_parenthesised_indirect_callees_counted():
    f = _module()._entry_static_imports
    assert f("(Reflect.apply)(require, null, ['./heavy'])") == 1
    assert f("((Reflect.construct))(require, ['./heavy'])") == 1
    assert f("(Function.prototype.call).call"
             "(require, null, './heavy')") == 1
    assert f("(require.call).call(require, null, './heavy')") == 1


def test_lazy_falsy_and_alias_not_counted():
    f = _module()._entry_static_imports
    assert f("import('./heavy')") == 0
    assert f("import.meta.glob('./x')") == 0
    for value in ("0", "0n", "0.0", "''", "null", "undefined",
                  "NaN", "false", "!true", "void 0", "-0"):
        assert f("import.meta.glob('./x', {eager: %s})" % value) == 0, value
    assert f("__webpack_require__.e(5)") == 0
    assert f("require.ensure(['./a'], () => {})") == 0
    assert f("require.resolveWeak('./heavy')") == 0
    assert f("require.bind(null, './heavy')") == 0
    assert f("const r = createRequire(import.meta.url); r('./heavy')") == 0
    assert f("const r = require; r('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
