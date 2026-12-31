"""natsort real-run guard: natural sort via mature MIT library."""
from src.common.natural_sort import natural_sorted


def test_natural_order():
    assert natural_sorted(["file10.txt", "file2.txt", "file1.txt"]) == [
        "file1.txt", "file2.txt", "file10.txt"]
    assert natural_sorted(["a1.10", "a1.2", "a1.9"]) == ["a1.2", "a1.9", "a1.10"]


def test_chinese_names():
    assert natural_sorted(["报告10.md", "报告2.md"]) == ["报告2.md", "报告10.md"]


def test_garbage_none():
    assert natural_sorted(None) is None
    assert natural_sorted("file1") is None
    assert natural_sorted([1, 2]) is None
    assert natural_sorted([]) == []
