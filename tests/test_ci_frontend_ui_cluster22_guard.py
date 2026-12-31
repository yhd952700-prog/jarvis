"""cluster22: entry static-import budget must count every pull form.

measure_budget counted only lines starting "import " in entry.ts.
fix19 counted no-space imports and same-line re-exports, but
indented imports and multi-line re-exports
`export {\n x,\n} from "./x"` still pull a module into the
first-screen bundle exactly like a named import -- the very thing
the entry_static_imports_max budget exists to force into dynamic
import() lazy chunks -- while the measured count stayed put.
Type-only imports (erased at build) and dynamic import() (the
lazy path) must not count.
"""
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

ENTRY_FORMS = (
    'import { a } from "./a";\n'
    'import"./heavy-side-effect";\n'
    'import{b} from "./b";\n'
    '  import { c } from "./c";\n'
    'import * as ns from "./d";\n'
    'export { e } from "./e";\n'
    'export * from "./f";\n'
    'export {\n  g,\n} from "./g";\n'
    'import type { T } from "./t";\n'
    'export const local = 1;\n'
    'const lazy = () => import("./lazy");\n'
    'import("./dyn");\n'
)


def _module():
    spec = importlib.util.spec_from_file_location(
        "jarvis_frontend_gates", ROOT / "scripts" / "frontend_gates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _synthetic_root(tmp_path):
    (tmp_path / "ui2-clean" / "icons").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "assets").mkdir(parents=True)
    (tmp_path / "frontend" / "src" / "workbench").mkdir(parents=True)
    (tmp_path / "ui2-workbench" / "rig").mkdir(parents=True)
    (tmp_path / "ui2-clean" / "index.html").write_text(
        "/*__JARVIS_ISLANDS_START__*/x/*__JARVIS_ISLANDS_END__*/",
        encoding="utf-8")
    (tmp_path / "frontend" / "src" / "workbench" / "entry.ts").write_text(
        ENTRY_FORMS, encoding="utf-8")
    for name in ("icon-192.png", "icon-512.png", "icon-512-maskable.png"):
        (tmp_path / "ui2-clean" / "icons" / name).write_bytes(b"x" * 10)
    (tmp_path / "ui2-clean" / "assets" / "chunk.js").write_text(
        "x", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "sw.js").write_bytes(b"x" * 40)
    (tmp_path / "ui2-workbench" / "rig" / "base.png").write_bytes(b"x" * 50)
    # cluster26/43: measure_budget fail-closes on missing PWA
    # manifests / workbench twin index; synthetic root carries them.
    (tmp_path / "ui2-clean" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "manifest.webmanifest").write_text(
        "{}", encoding="utf-8")
    (tmp_path / "ui2-workbench" / "index.html").write_text(
        "<html>twin</html>", encoding="utf-8")
    return tmp_path


def test_measure_counts_every_static_pull_form(tmp_path):
    measured = _module().measure_budget(_synthetic_root(tmp_path))
    assert measured["entry_static_imports_max"] == 8


def test_shipped_entry_count_within_budget():
    mod = _module()
    budget = json.loads((ROOT / "frontend/gates/perf-budget.json")
                        .read_text(encoding="utf-8"))
    entry_src = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    count = mod._entry_static_imports(entry_src)
    assert 0 < count <= budget["entry_static_imports_max"], (
        count, budget["entry_static_imports_max"])


def test_tightened_entry_budget_fails_closed(tmp_path):
    mod = _module()
    root = _synthetic_root(tmp_path)
    measured = mod.measure_budget(root)
    budget = {k: 10 ** 9 for k in measured if not k.startswith("_")}
    budget["entry_static_imports_max"] = 7
    budget["$comment"] = "cluster22 guard"
    failures = mod.check_budget(root, budget)
    assert any("entry_static_imports" in f for f in failures), failures
