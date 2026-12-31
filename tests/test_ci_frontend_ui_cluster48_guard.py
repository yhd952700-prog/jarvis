"""cluster48: comment/brace-prefixed declarations + computed eager.

_entry_static_imports counted line-start and ';'-separated static
imports and line-start export-from, but a block comment or a
closing brace before the declaration on the same line
(`/*c*/ import x from ...`, `{} import x from ...`,
`/*c*/ export * from ...`) pulled a heavy island into the
first-screen bundle uncounted. A computed ['eager'] key and
truthy !!1 / 1 eager values likewise hid an eager glob.
Dynamic import(, import.meta, import/export type (erased) and
lazy/false eager forms stay uncounted.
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


def test_comment_brace_prefixed_imports_counted():
    f = _module()._entry_static_imports
    assert f("/*c*/ import x from './heavy'") == 1
    assert f("/*c*/ import './heavy'") == 1
    assert f("/*a*/ /*b*/ import x from './heavy'") == 1
    assert f("{} import x from './heavy'") == 1
    assert f("import a from './a'\n/*c*/ import b from './b'") == 2


def test_comment_brace_prefixed_exports_counted():
    f = _module()._entry_static_imports
    assert f("/*c*/ export * from './heavy'") == 1
    assert f("{} export * as ns from './heavy'") == 1
    assert f("/*c*/ export {x} from './heavy'") == 1


def test_computed_eager_key_counted():
    f = _module()._entry_static_imports
    assert f("import.meta.glob('./x', {['eager']: true})") == 1
    assert f('import.meta.glob("./x", {["eager"]: true})') == 1
    assert f("import.meta.glob('./x', {eager: !!1})") == 1
    assert f("import.meta.glob('./x', {eager: 1})") == 1


def test_erased_and_lazy_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("/*c*/ import type x from './heavy'") == 0
    assert f("/*c*/ export type {x} from './heavy'") == 0
    assert f("if (x) {} import('./heavy')") == 0
    assert f("/*c*/ import('./heavy')") == 0
    assert f("import.meta.glob('./x')") == 0
    assert f("import.meta.glob('./x', {['eager']: false})") == 0
    assert f("import.meta.glob('./x', {eager: 0})") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
