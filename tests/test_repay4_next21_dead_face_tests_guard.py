"""repay4-next21 guard: dead datasets/feedback test配套 stays deleted.

src/datasets and src/feedback were truly deleted in earlier repay4
batches, but dated tests still imported them at top level, breaking
CI collection (45 errors). Those files only tested the deleted faces;
the one live survey-redaction test in sample-check-b is preserved.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELETED_TESTS = [
    "test_data_check_20261227.py", "test_data_check_b_20261228.py",
    "test_dataset_check_20261227.py", "test_dataset_check_b_20261228.py",
    "test_dataset_check_c_20261228.py", "test_dataset_check_d_20261228.py",
    "test_sample_check_20261227.py", "test_sample_check_c_20261228.py",
    "test_sample_check_d_20261228.py", "test_score_check_20261227.py",
]


def test_dead_face_tests_deleted():
    tracked = subprocess.run(
        ["git", "ls-files", "tests"], cwd=ROOT,
        capture_output=True, text=True).stdout.splitlines()
    for name in DELETED_TESTS:
        assert f"tests/{name}" not in tracked, name
        assert not (ROOT / "tests" / name).exists(), name


def test_no_test_imports_deleted_faces():
    out = subprocess.run(
        ["git", "grep", "-l", "-E",
         r"^(from|import) src\.(datasets|feedback)\b", "HEAD", "--", "tests"],
        cwd=ROOT, capture_output=True, text=True)
    # Working tree may differ from HEAD pre-commit; also scan disk files
    # present in this checkout.
    hits = []
    for path in (ROOT / "tests").glob("test_*.py"):
        if re.search(r"^(from|import) src\.(datasets|feedback)\b",
                     path.read_text(encoding="utf-8", errors="ignore"), re.M):
            hits.append(path.name)
    assert hits == [], hits
    assert out.returncode in (0, 1)
