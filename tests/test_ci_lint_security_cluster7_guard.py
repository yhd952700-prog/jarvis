"""Lint/security cluster7 guard: dangerous-call scan outside src/.

Bandit's CI gate scans only src/ (HIGH), so shipped Python in
plugins/solutions/sdk/packaging/scripts had no dangerous-call gate at
all: plugins/excel evaluated formula strings with raw eval() (a formula
could run __import__('os')...), invisible to every lint/security job.
Pin the whole shipped surface: no eval/exec builtin calls, no
os.system, no subprocess shell=True, no pickle/marshal/yaml.load.
String literals and method calls named eval/exec are not builtin calls
and stay legal.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("plugins", "solutions", "sdk", "packaging", "scripts")
UNSAFE_ATTRS = {
    ("os", "system"),
    ("pickle", "load"),
    ("pickle", "loads"),
    ("marshal", "load"),
    ("marshal", "loads"),
    ("yaml", "load"),
}


def _violations(tree_root: Path) -> list[str]:
    found = []
    for path in sorted(tree_root.rglob("*.py")):
        try:
            module = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue  # compile/flake gates own syntax errors
        for node in ast.walk(module):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            rel = path.relative_to(ROOT)
            if isinstance(func, ast.Name) and func.id in ("eval", "exec"):
                found.append(f"{rel}:{node.lineno} {func.id}()")
            elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                pair = (func.value.id, func.attr)
                if pair in UNSAFE_ATTRS:
                    found.append(f"{rel}:{node.lineno} {pair[0]}.{pair[1]}()")
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) \
                        and kw.value.value is True:
                    found.append(f"{rel}:{node.lineno} shell=True")
    return found


def test_no_dangerous_calls_outside_src():
    violations = []
    for tree in TREES:
        tree_root = ROOT / tree
        assert tree_root.is_dir(), f"shipped tree missing: {tree}"
        violations.extend(_violations(tree_root))
    assert violations == [], (
        "dangerous calls in shipped non-src Python (Bandit only scans "
        f"src/): {violations}"
    )


def test_excel_formula_cannot_execute_code():
    source = (ROOT / "plugins/excel/excel_plugin.py").read_text(encoding="utf-8")
    assert "evaluate_math_expression" in source
    module = ast.parse(source)
    bare = [
        node.lineno
        for node in ast.walk(module)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in ("eval", "exec")
    ]
    assert bare == []
