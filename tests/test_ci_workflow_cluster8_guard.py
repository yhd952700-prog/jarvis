"""Scanner pipes must not mask the scanner's exit code (cluster8).

GitHub's default bash is `bash -e {0}` without pipefail, so
`pip-audit ... | tee results.txt` exits with tee's status: the
dependency-CVE hard gate in ci.yml and ci-cd.yml could find a
vulnerability, exit 1, and still show green. The gitleaks install
`curl ... | tar -xz` had the same masking shape. Every workflow
run block that pipes into tee/tar must set pipefail first.
"""
import pathlib
import re

WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
PIPE = re.compile(r"\|\s*(tee|tar)\b")


def _offenders():
    bad = []
    for path in sorted(WF.glob("*.yml")):
        lines = path.read_text().splitlines()
        for i, line in enumerate(lines):
            if line.lstrip().startswith("#") or "pipefail" in line or not PIPE.search(line):
                continue
            # walk back to the start of this step
            guarded = False
            for prev in reversed(lines[:i]):
                if "pipefail" in prev:
                    guarded = True
                    break
                if prev.lstrip().startswith("- name:") or prev.lstrip().startswith("- uses:"):
                    break
            if not guarded:
                bad.append(f"{path.name}:{i + 1}: {line.strip()}")
    return bad


def test_scanner_pipes_set_pipefail():
    assert _offenders() == []
