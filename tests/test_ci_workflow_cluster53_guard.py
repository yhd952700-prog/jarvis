"""Image-build gate must not convert NOT_VERIFIED into green.

scripts/verify_image_build.py exits 3 when no Docker CLI/daemon is
available, and its own contract says that code is non-zero on purpose:
a CI job that silently goes green because the daemon vanished is worse
than one that turns red. ci.yml's build job nevertheless converted
exit 3 to a ::warning:: + exit 0, so a vanished daemon read as Build
Verification success (and gate-check green) with no image ever built --
the same fake-green first-run-e2e.yml already refuses for its exit 3.
The GitHub-hosted ubuntu-24.04 runner ships a Docker daemon, so exit 3
in this job is an environment regression, not a structural absence.

The job timeout also made the script's verdict unreachable in the worst
case: --build-timeout 1200 + --health-timeout 420 = 27 minutes inside a
30-minute job that also checks out, sets up Python/uv and syncs locked
deps first (cluster46 arithmetic). 45 keeps the verdict reachable.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


def _build_job():
    text = (WF / "ci.yml").read_text(encoding="utf-8")
    m = re.search(r"(?m)^  build:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
                  text, re.S)
    assert m, "ci.yml: no build job"
    return m.group(1)


def test_image_build_not_verified_stays_red():
    assert len(list(WF.glob("*.yml"))) >= 18, "workflow census shrank"
    steps = re.split(r"(?m)^      - ", _build_job())[1:]
    gates = [s for s in steps
             if s.startswith("name: Verify the staging image builds")]
    assert len(gates) == 1, f"image-build steps={len(gates)}"
    gate = gates[0]
    assert "scripts/verify_image_build.py" in gate
    assert "::error::NOT VERIFIED (exit 3)" in gate, (
        "exit 3 must surface as an error annotation, not a warning")
    assert "exit 0" not in gate, (
        "exit 3 converted to exit 0: a vanished Docker daemon would "
        "read as Build Verification success with no image built")
    assert 'exit "$code"' in gate, (
        "script verdict must propagate unchanged (0 pass, 1 fail, "
        "3 not-verified)")


def test_build_job_timeout_covers_script_caps():
    job = _build_job()
    m = re.search(r"(?m)^    timeout-minutes: (\d+)$", job)
    assert m, "build job lost timeout-minutes"
    caps = re.search(
        r"verify_image_build\.py --build-timeout (\d+) "
        r"--health-timeout (\d+)", job)
    assert caps, "image-build caps vanished; re-derive this guard"
    script_minutes = (int(caps.group(1)) + int(caps.group(2))) / 60
    assert int(m.group(1)) >= script_minutes + 10, (
        f"job timeout {m.group(1)}m leaves under 10m over the "
        f"script caps ({script_minutes:.0f}m) for checkout/setup/"
        "uv-sync; the runner would cancel before the verdict")
