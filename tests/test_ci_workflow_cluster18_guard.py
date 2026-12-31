"""Release-asset downloads are checksum-verified before extraction.

SpotBugs already downloads to a file and runs ``sha256sum -c`` before
``tar`` (whitehat-trigger73.yml), but both Gitleaks installs piped
``curl`` straight into ``tar -xz``: a pinned version with no integrity
check, so a compromised or corrupted asset would be installed and run
as a security gate with nothing noticing. Every workflow step that
downloads an external release asset must verify its sha256 in the same
step, before extraction; piping a download into an extractor makes
that impossible and is refused outright.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOWNLOAD = re.compile(r"releases/download/")
PIPE_EXTRACT = re.compile(r"\bcurl\b[^\n]*\|\s*(tar|unzip|bash|sh)\b")
CHECKSUM = re.compile(r"\bsha256sum\s+-c\b")


def _steps(text):
    # Split on step starts ("- name:" / "- uses:") at any indent; each
    # chunk is one step's text, which is the unit that must self-verify.
    parts = re.split(r"(?m)^(?=\s*- (?:name|uses):)", text)
    return [p for p in parts if p.strip()]


def test_release_downloads_are_sha256_verified_before_extraction():
    bad = []
    seen = 0
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for step in _steps(wf.read_text()):
            if not DOWNLOAD.search(step):
                continue
            seen += 1
            name = step.strip().splitlines()[0].strip()
            if PIPE_EXTRACT.search(step):
                bad.append(f"{wf.name}: {name}: download piped into extractor")
            elif not CHECKSUM.search(step):
                bad.append(f"{wf.name}: {name}: no sha256sum -c in step")
    assert seen, "no release downloads found; scan is broken"
    assert bad == [], f"unverified release downloads: {bad}"
