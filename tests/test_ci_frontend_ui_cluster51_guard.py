"""cluster51: indirect invocation of eager pulls.

_entry_static_imports counted direct require/define/requirejs/
System.register/require.context/import.meta.glob/importScripts
calls, but .call/.apply/bind()() and Reflect.apply(callee, ...)
forms pulled the same heavy modules into the first-screen bundle
uncounted. Also: require ?. ['include'/'resolve'] bracket gap,
eager: !false / !!true and line-comment gaps around the eager
colon read 0, while require.context mode 'lazy-once' (a lazy
mode) was over-counted. Lazy context modes, non-eager glob, a
bare bind without invocation and alias assignment stay uncounted.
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


def test_indirect_calls_counted():
    f = _module()._entry_static_imports
    assert f("require.call(null, './heavy')") == 1
    assert f("require . call(null, './heavy')") == 1
    assert f("require.apply(null, ['./heavy'])") == 1
    assert f("require.bind(null, './heavy')()") == 1
    assert f("window['require'].call(null, './heavy')") == 1
    assert f("require['call'](null, './heavy')") == 1
    assert f("define.call(null, ['./heavy'], () => {})") == 1
    assert f("define.apply(null, [['./a', './b'], () => {}])") == 2
    assert f("requirejs.call(null, ['./heavy'])") == 1
    assert f("importScripts.call(null, './heavy.js')") == 1
    assert f("importScripts.apply(null, ['./a.js', './b.js'])") == 2
    assert f("System.register.call(null, ['./heavy'], () => {})") == 1
    assert f("require.context.call(null, './x', true)") == 1
    assert f("import.meta.glob.call(null, './x/*', {eager: true})") == 1
    assert f("import.meta.globEager.call(null, './x/*')") == 1
    assert f("Reflect.apply(require, null, ['./heavy'])") == 1
    assert f("Reflect.apply(define, null, [['./a', './b'], () => {}])") == 2
    assert f("Reflect.apply(importScripts, null, ['./a.js'])") == 1


def test_bracket_gap_and_eager_spellings_counted():
    f = _module()._entry_static_imports
    assert f("require ?. ['include']('./heavy')") == 1
    assert f("require ?. ['resolve']('./heavy')") == 1
    assert f("import.meta.glob('./x/*', {eager: !false})") == 1
    assert f("import.meta.glob('./x/*', {eager: !!true})") == 1
    assert f("import.meta.glob('./x/*', {eager: //c\ntrue})") == 1
    assert f("import.meta.glob('./x/*', {eager //c\n: true})") == 1


def test_lazy_and_uninvoked_forms_not_counted():
    f = _module()._entry_static_imports
    assert f("require.context('./x', true, /.*/, 'lazy-once')") == 0
    assert f("require.context.call(null, './x', true, /.*/, 'lazy')") == 0
    assert f("import.meta.glob.call(null, './x/*')") == 0
    assert f("import.meta.glob('./x/*', {eager: false})") == 0
    assert f("require.bind(null, './heavy')") == 0
    assert f("require . resolveWeak('./heavy')") == 0
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
