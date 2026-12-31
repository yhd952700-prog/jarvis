"""Guards for the Scorecard governance fixes (2026-12-25).

SecurityPolicyID: a real SECURITY.md must stay at the repo root with a
private reporting channel. FuzzingID: the ClusterFuzzLite integration
(Dockerfile/build.sh/workflow/fuzz target) must stay wired, actions
SHA-pinned, top-level permissions read-only, and the fuzz target's
invariants must hold on a seed corpus. Branch protection and code
review are owner decisions and are deliberately not asserted here.
"""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_security_policy_present_with_private_reporting():
    text = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    assert "security/advisories/new" in text
    assert "info@liuhaoglobal.com" in text
    assert "Supported versions" in text


def test_clusterfuzzlite_integration_wired():
    assert (ROOT / ".clusterfuzzlite" / "Dockerfile").is_file()
    build = (ROOT / ".clusterfuzzlite" / "build.sh").read_text(encoding="utf-8")
    assert "compile_python_fuzzer fuzz/fuzz_redaction.py" in build
    workflow = (ROOT / ".github" / "workflows" / "fuzzing.yml").read_text(
        encoding="utf-8"
    )
    assert "permissions:\n  contents: read" in workflow
    uses = re.findall(r"uses:\s*(\S+)", workflow)
    assert uses and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses), uses


def test_fuzz_target_seed_corpus():
    spec = importlib.util.spec_from_file_location(
        "fuzz_redaction", ROOT / "fuzz" / "fuzz_redaction.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for seed in (
        b"",
        b"hello",
        b"mail me at a@example.com",
        b"token=sk-1234567890abcdef",
        b"C:\\Users\\bob\\secret.txt",
        bytes(range(256)),
    ):
        module.test_one_input(seed)


def test_pinned_dependencies_surfaces():
    """PinnedDependenciesID: every container image is digest-pinned and
    every pip install of registry packages is hash-pinned.

    The 9 open alerts (2026-12-26) were: Dockerfile 3 images + 2 pip
    commands, ci.yml bandit/semgrep pip commands, ClusterFuzzLite
    image + pip command. Local editable install (-e .) is the only
    pip surface without hashes; it installs this repo, not a registry
    package.
    """
    for rel in ("Dockerfile", ".clusterfuzzlite/Dockerfile"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        froms = re.findall(r"^FROM\s+(\S+)", text, re.M)
        assert froms and all("@sha256:" in f for f in froms), (rel, froms)
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    for line in docker.splitlines():
        if "pip install" in line and "-e ." not in line:
            assert "--require-hashes" in line, line
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "--require-hashes -r packaging/ci-bandit-requirements.txt" in ci
    assert "--require-hashes -r packaging/ci-semgrep-requirements.txt" in ci
    build = (ROOT / ".clusterfuzzlite" / "build.sh").read_text(encoding="utf-8")
    assert "pip3 install" not in build and "pip install" not in build
    for rel in (
        "requirements.txt",
        "packaging/ci-bandit-requirements.txt",
        "packaging/ci-semgrep-requirements.txt",
        "packaging/docker-migrations-requirements.txt",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        pkgs = re.findall(r"^[A-Za-z0-9_.-]+==", text, re.M)
        hashed = re.findall(r"^[A-Za-z0-9_.-]+==[^\n]*\\\n\s+--hash=sha256:", text, re.M)
        assert pkgs and len(pkgs) == len(hashed), (rel, len(pkgs), len(hashed))
