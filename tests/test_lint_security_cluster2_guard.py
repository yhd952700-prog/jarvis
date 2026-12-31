"""Lint/Security cluster2 guard: no shadowed top-level defs.

Duplicate top-level function definitions silently shadow earlier
tests (flake8 F811): the first copy never runs. Kernel registry
section 6 and a lint-audit chinese-negative test were duplicated
verbatim; GDPR consent tests referenced helpers of a face deleted
in shard11 (F821). Pin both classes shut.

Orphan cluster: deleting a face must delete its tests in the same
batch; a test_*.py left with helpers only (gdpr-check-b) collects
zero tests and silently guards nothing. Pin that shut too.
"""
import ast
import collections
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_no_duplicate_top_level_defs_in_tests_or_scripts():
    offenders = []
    for base in ("tests", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            tree = ast.parse(path.read_text(errors="ignore"))
            names = [n.name for n in tree.body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            for name, count in collections.Counter(names).items():
                if count > 1:
                    offenders.append(f"{path.relative_to(ROOT)}:{name}x{count}")
            if base == "tests" and path.name.startswith("test_"):
                has_test = any(
                    (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and n.name.startswith("test_"))
                    or (isinstance(n, ast.ClassDef)
                        and n.name.startswith("Test"))
                    for n in ast.walk(tree))
                if not has_test:
                    offenders.append(
                        f"{path.relative_to(ROOT)}:zero-tests")
    assert offenders == []


def test_deleted_gdpr_consent_face_tests_stay_deleted():
    assert not (ROOT / "tests" / "test_consent_check_c_20261227.py").exists()
    text = (ROOT / "tests" / "test_consent_check_f_20261227.py").read_text()
    assert "_rec(" not in text and "_cm(" not in text
