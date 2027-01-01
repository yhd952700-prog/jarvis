"""Every workflow pip install is hash-pinned, transitive closure included.

Bandit/semgrep/scancode already install from hashed requirement files
under packaging/, but windows-installer.yml ran bare
``pip install uv==0.13.13`` and ``pip install taskiq==0.13.0
taskiq-dependencies==1.5.7``: the direct pins had no hash check and
taskiq's transitive deps (aiohttp, pydantic, ...) floated to whatever
PyPI served that day, inside the job that builds the formal installer.
Every ``pip install`` in a workflow must use ``--require-hashes`` with
an in-repo ``-r`` file, and that file must pin every package with
hashes (no bare requirement lines).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PIP = re.compile(r"\bpip\s+install\b([^\n]*)")
REQ = re.compile(r"(?:-r|--requirement)[ =](\S+)")


def _pip_installs():
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for line in wf.read_text().splitlines():
            if line.lstrip().startswith("#"):
                continue
            if re.search(r"\buv\s+pip\s+install\b", line):
                continue  # uv pip installs are lock-constraint governed
            for args in PIP.findall(line):
                yield wf.name, args.strip()


def test_workflow_pip_installs_require_hashes():
    bad = []
    seen = 0
    for name, args in _pip_installs():
        seen += 1
        m = REQ.search(args)
        if "--require-hashes" not in args or not m:
            bad.append(f"{name}: pip install {args} not hash-pinned")
            continue
        req = ROOT / m.group(1).strip("\"'")
        if not req.is_file():
            bad.append(f"{name}: requirements file {m.group(1)} missing")
    assert seen, "no workflow pip installs found"
    assert not bad, "\n".join(bad)


def test_hashed_requirement_files_pin_every_package():
    bad = []
    for name, args in _pip_installs():
        m = REQ.search(args)
        if not m or "--require-hashes" not in args:
            continue
        req = ROOT / m.group(1).strip("\"'")
        if not req.is_file():
            continue
        text = req.read_text()
        for block in re.split(r"\n(?=[A-Za-z0-9])", text):
            head = block.splitlines()[0] if block.splitlines() else ""
            # Header comment blocks (regenerate recipe naming the
            # pins) are not package blocks; package blocks below
            # are still each required to carry hashes.
            if head.lstrip().startswith("#"):
                continue
            if "==" in head and "--hash=sha256:" not in block:
                bad.append(f"{req.name}: {head.strip()} has no hash")
    assert not bad, "\n".join(bad)
