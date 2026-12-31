"""vault/security cluster39: shared-mirror name census guard.

Static counting audit (2026-12-31): redaction and leak_scan deliberately
duplicate the evasion machinery, and earlier guards pin the mirrors they
knew about one name at a time (cluster32 tables, cluster34 named
entities, cluster37 encoded tokens). Census of the live modules found
shared names no guard pins: compiled patterns _CRED_LABEL_VARIANT,
_SPACED_LABEL, _SPACED_CN_LABEL and function _fold_cred_label_variants
are byte-identical today, so drift in any of them would be silent --
the same failure mode as cluster32's missing Greek capitals, one layer
over. This guard enumerates every shared name generically instead of
listing names, so a future shared table/pattern/function is pinned the
day it appears, and floors the census counts so deleting a mirror
cannot shrink the guard green.
"""
import ast
import re
from pathlib import Path

from src.common import leak_scan, redaction
from src.common.redaction import REDACTION_VERSION

ROOT = Path(__file__).resolve().parents[1]

# Census floors measured 2026-12-31: 4 shared tables
# (_CONFUSABLES 42, _CRED_LABEL_CANON 63, _LEET 9, _NAMED_ENTITIES 34),
# 6 shared compiled patterns, 2 shared functions.
MIN_SHARED_TABLES = 4
MIN_SHARED_PATTERNS = 6
MIN_SHARED_FUNCTIONS = 2


def _shared(predicate):
    return sorted(
        name for name in dir(redaction)
        if not name.startswith("__")
        and hasattr(leak_scan, name)
        and predicate(getattr(redaction, name))
        and predicate(getattr(leak_scan, name))
    )


def test_shared_tables_identical():
    names = _shared(lambda v: isinstance(v, (set, frozenset, list, tuple, dict)))
    assert len(names) >= MIN_SHARED_TABLES, names
    for name in names:
        assert getattr(redaction, name) == getattr(leak_scan, name), name


def test_shared_patterns_identical():
    names = _shared(lambda v: isinstance(v, re.Pattern))
    assert len(names) >= MIN_SHARED_PATTERNS, names
    for name in names:
        a, b = getattr(redaction, name), getattr(leak_scan, name)
        assert a.pattern == b.pattern, name
        assert a.flags == b.flags, name


def _function_dumps(path):
    return {
        node.name: ast.dump(node)
        for node in ast.parse(path.read_text(encoding="utf-8")).body
        if isinstance(node, ast.FunctionDef)
    }


def test_shared_functions_identical():
    red = _function_dumps(ROOT / "src/common/redaction.py")
    leak = _function_dumps(ROOT / "src/common/leak_scan.py")
    names = sorted(set(red) & set(leak))
    assert len(names) >= MIN_SHARED_FUNCTIONS, names
    for name in names:
        assert red[name] == leak[name], name


def test_version_pin():
    assert REDACTION_VERSION == "58"
