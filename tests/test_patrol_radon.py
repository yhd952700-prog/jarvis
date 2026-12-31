from src.common.code_complexity import scan_complexity


def test_complexity_and_fail_closed():
    src = {"a.py": "def f(x):\n    if x:\n        return 1\n    return 0\n"}
    out = scan_complexity(src)
    assert out == [
        {"file": "a.py", "name": "f", "complexity": 2, "line": 1, "rank": "A"}
    ]
    assert scan_complexity({"bad.py": "def broken(:"}) is None
    assert scan_complexity({"a.py": 123}) is None
    assert scan_complexity("not-a-dict") is None
    assert scan_complexity({}) == []


def test_garbage_never_partial():
    mixed = {"ok.py": "def g():\n    return 1\n", "bad.py": "\x00"}
    assert scan_complexity(mixed) is None
