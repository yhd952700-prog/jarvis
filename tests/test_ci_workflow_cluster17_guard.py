"""Runner images are pinned like every other tool version.

windows-installer.yml already pins windows-2022 (Hughes approved: never
run on a bare ``latest`` without recording the version), and actions,
Python, Node and uv are all pinned across the workflows -- but 43 jobs
still ran on ``ubuntu-latest``/``windows-latest``. A floating label means
GitHub silently moves the job to a new OS image (the ubuntu-latest
22.04 -> 24.04 migration broke jobs repo-wide), so a gate can go red --
or quietly change what it proves -- with no diff in this repo. Pin the
explicit image label everywhere; bumping it is then a reviewed diff.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RUNS_ON = re.compile(r"^\s*runs-on:\s*(\S+)\s*$", re.M)
PINNED = re.compile(r"^(ubuntu|windows|macos)-\d+(\.\d+)?$")


def test_every_job_pins_an_explicit_runner_image():
    bad = []
    seen = 0
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for label in RUNS_ON.findall(wf.read_text()):
            seen += 1
            if not PINNED.match(label):
                bad.append(f"{wf.name}: runs-on: {label}")
    assert seen, "no runs-on labels found; scan is broken"
    assert bad == [], f"floating runner labels: {bad}"
