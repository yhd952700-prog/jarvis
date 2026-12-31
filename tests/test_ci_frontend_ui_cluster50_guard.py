"""cluster50: gaps around member dots in eager pulls.

_entry_static_imports counted import.meta.glob / require.context /
System.register in tight dotted spelling, but whitespace or comment
gaps around the member dots (import . meta . glob, require .
context, System . register), spaced optional chains
(import.meta ?. glob) and spaced bracket access
(import.meta ?. ['glob']) are ordinary JS spelling and pulled the
same heavy modules into the first-screen bundle uncounted. Lazy
glob, lazy/weak context modes and System.import stay uncounted.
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


def test_spaced_member_dots_counted():
    f = _module()._entry_static_imports
    assert f("import.meta . glob('./x/*', {eager: true})") == 1
    assert f("import . meta . glob('./x/*', {eager: true})") == 1
    assert f("import.meta/*c*/.glob('./x/*', {eager: true})") == 1
    assert f("import/*c*/.meta.glob('./x/*', {eager: true})") == 1
    assert f("import.meta . globEager('./x/*')") == 1
    assert f("require . context('./x', true)") == 1
    assert f("require/*c*/.context('./x', true)") == 1
    assert f("require\n.\ncontext('./x', true)") == 1
    assert f("System . register(['./heavy'], () => {})") == 1
    assert f("System/*c*/.register(['./heavy'], () => {})") == 1


def test_spaced_optional_chain_and_bracket_counted():
    f = _module()._entry_static_imports
    assert f("import.meta ?. glob('./x/*', {eager: true})") == 1
    assert f("require ?. context('./x', true)") == 1
    assert f("System ?. register(['./heavy'], () => {})") == 1
    assert f("import.meta /*c*/ ['glob']('./x/*', {eager: true})") == 1
    assert f("require /*c*/ ['context']('./x', true)") == 1
    assert f("System /*c*/ ['register'](['./heavy'], () => {})") == 1
    assert f("import.meta ?. ['glob']('./x/*', {eager: true})") == 1
    assert f("require ?. ['context']('./x', true)") == 1
    assert f("System ?. ['register'](['./heavy'], () => {})") == 1


def test_lazy_spaced_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("import.meta . glob('./x/*')") == 0
    assert f("import.meta ?. glob('./x/*', {eager: false})") == 0
    assert f("require . context('./x', true, /.*./, 'lazy')") == 0
    assert f("require . context('./x', true, /.*./, 'weak')") == 0
    assert f("System . import('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
