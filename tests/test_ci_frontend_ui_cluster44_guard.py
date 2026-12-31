"""cluster44: eager dynamic-import / require.include pulls.

_entry_static_imports counted static import/export-from/
require and (cluster43) eager glob/context pulls, but a
dynamic import() carrying the webpack magic comment
webpackMode: "eager" bundles the module into the entry
chunk with no separate chunk, exactly like a static import,
and measured 0. require.include() folds a module into the
current chunk and require.resolve() bundles it for its id;
both measured 0 too. Lazy modes (lazy/lazy-once), weak mode
and resolveWeak pull nothing new and stay uncounted.
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_eager_dynamic_import_counted():
    f = _module()._entry_static_imports
    assert f('const x = import(/* webpackMode: "eager" */'
             " './heavy')") == 1
    assert f("const x = import(/* webpackMode: 'eager' */"
             " './heavy')") == 1
    assert f('const x = import(/*webpackMode:"eager"*/'
             "'./heavy')") == 1
    assert f('const x = import(/* webpackChunkName: "h",'
             ' webpackMode: "eager" */ \'./heavy\')') == 1
    assert f("import a from './a'\n"
             'const x = import(/* webpackMode: "eager" */'
             " './heavy')") == 2


def test_lazy_dynamic_import_not_counted():
    f = _module()._entry_static_imports
    assert f("const x = import('./heavy')") == 0
    assert f('const x = import(/* webpackMode: "lazy" */'
             " './heavy')") == 0
    assert f('const x = import(/* webpackMode: "lazy-once" */'
             " './heavy')") == 0
    assert f('const x = import(/* webpackMode: "weak" */'
             " './heavy')") == 0
    assert f('const x = import(/* webpackPreload: true */'
             " './heavy')") == 0


def test_require_include_and_resolve_counted():
    f = _module()._entry_static_imports
    assert f("require.include('./heavy');") == 1
    assert f("const id = require.resolve('./heavy');") == 1
    assert f("require /*c*/ . /*c*/ include('./heavy');") == 1
    assert f("const id = require.resolveWeak('./heavy');") == 0
    assert f("require.ensure(['./heavy'], () => {});") == 0


def test_real_entry_within_budget():
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    measured = _module()._entry_static_imports(entry)
    assert measured <= budget["entry_static_imports_max"]
