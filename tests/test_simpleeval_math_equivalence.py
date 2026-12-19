"""simpleeval 唯一安全数学求值权威：等价/负测（全球扩展第七批分片 A）。

替换前手写两份 AST 求值器（CalculatorTool._eval_node 与
reference_server._eval）；本文件先钉契约再替换。手写版无幂塔上限，
``9**9**9`` 一项替换前会挂死，替换前复跑须排除该项。
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from src.ai.tools.builtin import CalculatorTool
from src.mcp_client.reference_server import calculate

ROOT = Path(__file__).resolve().parents[1]


def _calc(expr: str):
    return CalculatorTool().execute(expression=expr)


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("2 + 3 * 4", 14),
        ("(2 + 3) * 4", 20),
        ("2 ** 10", 1024),
        ("7 // 2", 3),
        ("7 % 3", 1),
        ("7 / 2", 3.5),
        ("-5 + +3", -2),
        ("sqrt(16)", 4.0),
        ("sin(pi / 2)", 1.0),
        ("log(e)", 1.0),
        ("log(8, 2)", 3.0),
        ("log10(1000)", 3.0),
        ("abs(-3)", 3),
        ("floor(1.9)", 1),
        ("ceil(1.1)", 2),
        ("round(2.5)", 2),
        ("min(3, 1, 2)", 1),
        ("max(3, 1, 2)", 3),
        ("pow(2, 3)", 8),
        ("degrees(pi)", 180.0),
        ("1j + 2", 2 + 1j),
        ("e", math.e),
    ],
)
def test_calculator_equivalence(expr, expected):
    result = _calc(expr)
    assert result.ok, result.error
    assert result.output["expression"] == expr
    assert result.output["result"] == pytest.approx(expected)
    assert result.output["type"] == type(expected).__name__


@pytest.mark.parametrize(
    "expr",
    [
        "",
        "2 +* 3",
        "__import__('os')",
        "open('x')",
        "eval('1')",
        "pi.__class__",
        "[1, 2][0]",
        "'a' * 3",
        "True + 1",
        "None",
        "unknown_name",
        "unknown_func(1)",
        "sqrt(x=4)",
        "1 if True else 2",
        "1 < 2",
        "1 and 2",
        "lambda x: x",
        "sin",
        "1 << 4",
        "1 & 2",
        "~1",
        "{1: 2}",
        "(1, 2)",
    ],
)
def test_calculator_negative(expr):
    result = _calc(expr)
    assert not result.ok, expr


@pytest.mark.parametrize("expr", ["1 / 0", "1 // 0", "1 % 0"])
def test_calculator_division_by_zero(expr):
    result = _calc(expr)
    assert not result.ok
    assert "zero" in result.error.lower()


def test_calculator_dangerous_error_wording():
    result = _calc("__import__('os')")
    assert not result.ok
    assert "disallowed" in result.error.lower()


def test_calculator_huge_power_rejected_not_hung():
    result = _calc("9**9**9")
    assert not result.ok


def test_calculator_domain_errors_are_failures():
    for expr in ("sqrt(-1)", "log(0)", "exp(10000)"):
        assert not _calc(expr).ok, expr


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("2 * (3 + 4)", "14"),
        ("7 / 2", "3.5"),
        ("-3 + 1", "-2"),
        ("2 ** 3", "8"),
        ("7 // 2", "3"),
        ("7 % 3", "1"),
    ],
)
def test_reference_calculate_equivalence(expr, expected):
    assert calculate(expr) == expected


@pytest.mark.parametrize(
    "expr",
    ["sqrt(4)", "pi", "'a'", "True", "1j + 2", "1 / 0", "__import__('os')", ""],
)
def test_reference_calculate_negative(expr):
    assert calculate(expr).startswith("算不了这个表达式")


def test_simpleeval_is_sole_authority_and_declared():
    safe_math = (ROOT / "src/common/safe_math.py").read_text(encoding="utf-8")
    assert "from simpleeval import" in safe_math
    builtin = (ROOT / "src/ai/tools/builtin.py").read_text(encoding="utf-8")
    assert "_eval_node" not in builtin
    reference = (ROOT / "src/mcp_client/reference_server.py").read_text(
        encoding="utf-8"
    )
    assert "_BIN_OPS" not in reference
    assert "def _eval(" not in reference
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"simpleeval>=' in pyproject
