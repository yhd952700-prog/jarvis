"""b21 guard: safe-math RecursionError reads documented ValueError."""
import pytest

from src.common.safe_math import evaluate_math_expression


def test_deeply_nested_reads_value_error():
    for expr in ("-" * 499 + "1", "-" * 5000 + "1",
                 "1" + "+1" * 5000, "9**9**9"):
        with pytest.raises(ValueError):
            evaluate_math_expression(expr)


def test_oversized_and_benign():
    with pytest.raises(ValueError):
        evaluate_math_expression("1+" * 5000 + "1")
    assert evaluate_math_expression("1+2*3") == 7
    assert evaluate_math_expression("-" * 100 + "1") == 1
    assert evaluate_math_expression("2**10") == 1024
