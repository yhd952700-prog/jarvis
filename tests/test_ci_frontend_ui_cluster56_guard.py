"""cluster56: createRequire/webpack callee-spelling pulls.

_entry_static_imports knew only the plain createRequire
chain, so bracket-global (module['createRequire'](url)('./x')),
optional-chain (createRequire?.(url)('./x')), parenthesised
((createRequire)(url)('./x')), bracket ['resolve'] tails and
indirect factory invocation (.call/.apply(thisArg, './x'),
.bind(thisArg, './x')()) all read 0, as did indirect
__webpack_require__ (.call / Reflect.apply) and its
unicode-escaped identifier spelling. A bare bind, alias
calls, __webpack_require__.e/.t and __non_webpack_require__
stay uncounted. Reflect.apply(createRequire(url), ...) is a
recorded exclusion (factory nested in Reflect args).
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


def test_create_require_callee_spellings_counted():
    f = _module()._entry_static_imports
    assert f("module['createRequire'](import.meta.url)('./heavy')") == 1
    assert f("window[`createRequire`](import.meta.url)('./heavy')") == 1
    assert f("createRequire?.(import.meta.url)('./heavy')") == 1
    assert f("(createRequire)(import.meta.url)('./heavy')") == 1
    assert f("createRequire(import.meta.url)['resolve']('./heavy')") == 1
    assert f("createRequire(import.meta.url)?.['resolve']('./heavy')") == 1
    assert f("createRequire(import.meta.url)[`resolve`]('./heavy')") == 1


def test_create_require_indirect_invocation_counted():
    f = _module()._entry_static_imports
    assert f("createRequire(import.meta.url).call(null, './heavy')") == 1
    assert f("createRequire(import.meta.url).apply(null, ['./heavy'])") == 1
    assert f("createRequire(import.meta.url).bind(null, './heavy')()") == 1


def test_webpack_require_indirect_and_escaped_counted():
    f = _module()._entry_static_imports
    assert f("__webpack_require__.call(null, './heavy')") == 1
    assert f("Reflect.apply(__webpack_require__, null, ['./heavy'])") == 1
    assert f(r"__webpack_requ\u0069re__('./heavy')") == 1
    assert f("window['__webpack_require__']('./heavy')") == 1


def test_bare_bind_alias_and_async_not_counted():
    f = _module()._entry_static_imports
    assert f("createRequire(import.meta.url).bind(null, './heavy')") == 0
    assert f("const r = createRequire(import.meta.url); r('./heavy')") == 0
    assert f("__webpack_require__.e(5)") == 0
    assert f("__webpack_require__.t('./heavy')") == 0
    # cluster70 superseded: webpack's escape hatch loads the
    # module, so __non_webpack_require__ counts as an entry pull.
    assert f("__non_webpack_require__('./heavy')") == 1
    entry = ROOT / "frontend/src/workbench/entry.ts"
    if entry.exists():
        assert f(entry.read_text(encoding="utf-8")) == 19
