"""Windows package-manager installs in workflows pin an exact version.

Actions are SHA-pinned, runners and service images are pinned, and
downloaded binaries are hash-checked, but ``choco install innosetup``
floated: the Inno Setup compiler that builds the formal installer could
change under CI with no diff. Every ``choco install`` / ``winget install``
in a workflow must carry an exact ``--version`` pin.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
INSTALL = re.compile(r"^\s*(?:choco|winget)\s+install\b.*$", re.M)
PINNED = re.compile(r"--version[=\s]\d")


def test_workflow_package_installs_are_version_pinned():
    bad = []
    seen = 0
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for line in INSTALL.findall(wf.read_text()):
            seen += 1
            if not PINNED.search(line):
                bad.append(f"{wf.name}: unpinned install: {line.strip()}")
    assert not bad, "\n".join(bad)
    assert seen, "no choco/winget installs found"
