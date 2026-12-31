"""Patrol takeover80 guard: vulture dead-code single exit."""
from src.common.dead_code_scan import scan_dead_code


def test_dead_code_real():
    src = {
        "a.py": "def used():\n    return 1\n\ndef dead_fn():\n    return 2\n\nprint(used())\n",
        "b.py": "import os\nVALUE = 3\nprint(VALUE)\n",
    }
    out = scan_dead_code(src)
    assert out is not None
    names = {(r["file"], r["name"], r["kind"]) for r in out}
    assert ("a.py", "dead_fn", "function") in names
    assert ("b.py", "os", "import") in names
    assert all(r["confidence"] >= 60 for r in out)
    assert scan_dead_code({}) == []


def test_dead_code_fail_closed():
    # Upstream silently returns [] on syntax errors: must not fake-green.
    assert scan_dead_code({"a.py": "def broken(:"}) is None
    assert scan_dead_code({"a.py": "\x00"}) is None
    assert scan_dead_code({"a.py": None}) is None
    assert scan_dead_code(None) is None
    assert scan_dead_code({"a.py": "x = 1\n"}, min_confidence=101) is None
    assert scan_dead_code({"a.py": "x = 1\n"}, min_confidence=True) is None
