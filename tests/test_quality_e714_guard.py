"""E714 (`not x is y`) must not creep back into src/.

CI Lint runs flake8 (pycodestyle has no E714), so the 153 occurrences
fixed in the [quality] batch were invisible to the gate while ruff
(pyproject select includes E) flagged them. Pin the shape with AST:
a `not` applied directly to an `is` comparison is always clearer as
`is not`, with identical semantics.
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_no_not_is_comparisons_in_src():
    offenders = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.UnaryOp)
                and isinstance(node.op, ast.Not)
                and isinstance(node.operand, ast.Compare)
                and any(isinstance(op, ast.Is) for op in node.operand.ops)
            ):
                offenders.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    assert offenders == [], (
        "E714 `not x is y` in src/ (write `x is not y`): " + ", ".join(offenders)
    )
