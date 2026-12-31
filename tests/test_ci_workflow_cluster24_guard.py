"""CI scanner/lint tools must install hash-pinned, closure included.

``uv tool run --from "flake8==7.5.0"`` pins only the tool itself; its
transitive closure (pycodestyle/pyflakes, pip-audit's requests stack,
bandit's stevedore stack) resolved to whatever was latest on the day,
so the security/lint gates ran unverified code that changed without a
diff.  Bandit in the security job already installed from
``packaging/ci-bandit-requirements.txt`` with ``--require-hashes``;
the other nine call sites (flake8 x5, bandit x2, pip-audit x2 across
ci.yml/ci-cd.yml) floated.  Every such tool now installs into an
isolated venv from its hashed requirements file before running.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = {
    "flake8": "packaging/ci-flake8-requirements.txt",
    "bandit": "packaging/ci-bandit-requirements.txt",
    "pip-audit": "packaging/ci-pip-audit-requirements.txt",
}


def _workflows():
    return {
        wf.name: wf.read_text()
        for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    }


def test_no_uv_tool_run_anywhere():
    bad = [name for name, text in _workflows().items() if "uv tool run" in text]
    assert not bad, f"uv tool run floats the transitive closure: {bad}"


def test_hashed_tool_files_complete_and_wired():
    workflows = _workflows()
    joined = "\n".join(workflows.values())
    for tool, rel in TOOLS.items():
        text = (ROOT / rel).read_text()
        entries = re.findall(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)", text, re.M)
        assert entries, f"{rel}: no pinned entries"
        names = {name.lower() for name, _ in entries}
        assert tool in names, f"{rel}: {tool} itself is not pinned"
        hashed = text.count("--hash=sha256:")
        assert hashed >= len(entries), (
            f"{rel}: {len(entries)} pins but only {hashed} hashes"
        )
        assert f"--require-hashes -r {rel}" in joined, (
            f"{rel} is not installed with --require-hashes by any workflow"
        )
        assert f'"$RUNNER_TEMP/ci-{tool}/bin/{tool}"' in joined, (
            f"{tool} is not run from its isolated hashed venv"
        )
