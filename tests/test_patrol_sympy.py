from src.common.symbolic_math import factor_polynomial, solve_polynomial


def test_solve_and_factor_exact():
    assert solve_polynomial([1, 0, -4]) == ["-2", "2"]
    assert solve_polynomial([1, -3, 2]) == ["1", "2"]
    assert solve_polynomial(["1/2", "-1"]) == ["2"]
    assert solve_polynomial([1, 0, 0, -1]) == [
        "1",
        "-1/2 - sqrt(3)*I/2",
        "-1/2 + sqrt(3)*I/2",
    ] or set(solve_polynomial([1, 0, 0, -1])) == {
        "1",
        "-1/2 - sqrt(3)*I/2",
        "-1/2 + sqrt(3)*I/2",
    }
    assert factor_polynomial([1, 0, -1]) == "(x - 1)*(x + 1)"
    assert factor_polynomial([2, 4]) == "2*(x + 2)"


def test_garbage_fail_closed():
    for bad in (
        [],
        [1],
        [0, 1],
        [1, 0, 0, 0, 0, 0],
        [1, "__import__('os')"],
        [1, True],
        [1, 10**9],
        "x**2-4",
        None,
        123,
    ):
        assert solve_polynomial(bad) is None
        assert factor_polynomial(bad) is None
