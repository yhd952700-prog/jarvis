"""Workflow cluster49 guard: test steps must not silently skip.

ci.yml's unit-test shard step and integration-test step were wrapped in
``if [ -d tests/ ]; then ... else echo "... - skipping"; fi``. If the
directory is renamed, moved, or a sparse/partial checkout drops it, the
step exits 0 having run zero tests -- the exact fake-green shape the
gate_contract no-skip step and cluster44 zero-file lint guard exist to
kill. The ci-cd.yml twin already runs the shard script unconditionally.
Test execution must be unconditional: a missing tests directory is a
red step, never a skipped one.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"

_SKIP_ECHO = re.compile(r"No [^\"]*directory found - skipping")
_DIR_GUARD = re.compile(r"if \[ -d [^\]]+\]; then")


def test_no_directory_existence_skip_around_test_execution():
    workflows = sorted(WF.glob("*.yml"))
    assert len(workflows) >= 18, "workflow census shrank"
    for wf in workflows:
        text = wf.read_text()
        assert not _SKIP_ECHO.search(text), (
            f"{wf.name}: silent directory-missing skip echo"
        )
        assert not _DIR_GUARD.search(text), (
            f"{wf.name}: directory-existence conditional can skip execution"
        )


def test_ci_test_steps_run_unconditionally():
    text = (WF / "ci.yml").read_text()
    assert "python scripts/ci_pytest_shard.py --shard" in text
    assert "python -m pytest tests/integration/" in text
    assert (ROOT / "tests").is_dir(), "tests/ missing from tree"
    assert (ROOT / "tests" / "integration").is_dir(), (
        "tests/integration/ missing from tree"
    )
