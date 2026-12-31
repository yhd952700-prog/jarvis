"""ci-cd test job must shard like ci.yml, never serial-rerun the suite.

The release workflow's test job ran the FULL suite serially three times
in one 120-minute job (unit marker split, integration marker split, a
full --cov rerun) with no redis/etcd services and no Go engine build.
At ~36753 tests one serial pass needs ~900+ minutes, so the job could
only time out with no verdict -- and build needs test, so the release
image could never publish through this path. The coverage threshold it
claimed was equally unreachable.

Pin the repaired shape: 32 fail-fast:false shard legs partitioning the
full set via scripts/ci_pytest_shard.py (same authority as ci.yml),
same services + Go engine, per-shard coverage data, and a combine gate
that requires exactly 32 data files before gating at 80. Build must
need the coverage gate with a CRITICAL-5 watchdog.
"""
import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CICD = ROOT / ".github" / "workflows" / "ci-cd.yml"


def _job_block(text, name):
    jobs = text.split("\njobs:\n", 1)[1]
    block = re.split(rf"^  {re.escape(name)}:\s*$", jobs, flags=re.M)[1]
    return re.split(r"^  [A-Za-z0-9_-]+:\s*$", block, flags=re.M)[0]


def test_cicd_test_job_shards_full_suite_once():
    text = CICD.read_text()
    block = _job_block(text, "test")
    assert "fail-fast: false" in block
    m = re.search(r"shard: \[([0-9, ]+)\]", block)
    assert m, "test job must declare a shard matrix"
    assert [int(x) for x in m.group(1).split(",")] == list(range(32))
    assert "scripts/ci_pytest_shard.py" in block
    assert "--shards 32" in block
    # No serial full-suite reruns left in the test job.
    assert "pytest tests/" not in block
    # Same runtime surface as ci.yml's test job.
    assert "redis:7-alpine@sha256:" in block
    assert "bitnamilegacy/etcd:3.5.9@sha256:" in block
    assert "go build -trimpath -o bin/jarvis-go-engine" in block
    # Publishing workflow: no package-manager/uv/go caches (cluster39).
    assert "package-manager-cache: false" in block
    assert "enable-cache: false" in block
    assert "cache: false" in block


def test_coverage_combine_gate_requires_all_shards():
    text = CICD.read_text()
    block = _job_block(text, "coverage")
    assert "needs: test" in block
    assert "needs.test.result" in block, "coverage needs a watchdog"
    assert "coverage-data-*" in block
    assert '-eq 32' in block, "missing shard data must fail the gate"
    assert "coverage combine" in block
    assert "coverage report --fail-under=80" in block
    build = _job_block(text, "build")
    assert "coverage" in build.split("needs:")[1].split("\n")[0]
    assert "needs.coverage.result" in build


def test_shard_coverage_data_wiring(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "ci_pytest_shard", ROOT / "scripts" / "ci_pytest_shard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(
        mod, "collect_nodeids",
        lambda target: ["tests/test_a.py::test_one"])
    seen = {}

    class _Proc:
        returncode = 0

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        seen["env"] = kw.get("env")
        return _Proc()

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    rc = mod.main(["--shard", "0", "--shards", "1",
                   "--coverage-data", "coverage-data-0", "tests/"])
    assert rc == 0
    assert "--cov=src" in seen["cmd"]
    assert seen["env"]["COVERAGE_FILE"] == "coverage-data-0"
    # Without the flag: no coverage args, env untouched (ci.yml shape).
    seen.clear()
    rc = mod.main(["--shard", "0", "--shards", "1", "tests/"])
    assert rc == 0
    assert "--cov=src" not in seen["cmd"]
    assert seen["env"] is None
