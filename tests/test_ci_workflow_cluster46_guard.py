"""Shard job timeout must cover collect cap + run cap + overhead.

ci_pytest_shard.py caps its two subprocesses separately: full
collection <=900s, then the shard run <=3000s -- 65 min before
checkout/setup/deps. ci.yml and ci-cd.yml gave the test job
timeout-minutes: 60, so the runner cancelled heavy shards before
the script's own rc=124 verdict could ever fire (latest terminal
CI 52920303145: 12 of 32 shards cancelled, no verdict). The job
timeout must exceed collect cap + run cap + >=10 min overhead so
a hung/heavy shard produces the script's honest verdict, never a
runner cancellation. Caps are read from the script, not restated.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
SCRIPT = ROOT / "scripts" / "ci_pytest_shard.py"


def _caps():
    text = SCRIPT.read_text(encoding="utf-8")
    caps = []
    for name in ("COLLECT_TIMEOUT_S", "SHARD_RUN_TIMEOUT_S"):
        m = re.search(rf"^{name} = (\d+)$", text, re.M)
        assert m, f"{name} constant missing from ci_pytest_shard.py"
        caps.append(int(m.group(1)))
    return caps  # [collect, run]


def _test_job_timeout_minutes(name):
    text = (WF / name).read_text(encoding="utf-8")
    m = re.search(r"(?m)^  test:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
                  text, re.S)
    assert m, f"{name}: no test job"
    t = re.search(r"timeout-minutes:\s*(\d+)", m.group(1))
    assert t, f"{name}: test job must declare timeout-minutes"
    return int(t.group(1))


def test_shard_job_timeout_covers_collect_plus_run_caps():
    collect, run = _caps()
    need_s = collect + run + 10 * 60
    for name in ("ci.yml", "ci-cd.yml"):
        job_s = _test_job_timeout_minutes(name) * 60
        assert job_s >= need_s, (
            f"{name}: test job timeout {job_s}s < collect {collect}s "
            f"+ run {run}s + 600s overhead; runner cancels the shard "
            "before ci_pytest_shard's rc=124 verdict can fire"
        )
