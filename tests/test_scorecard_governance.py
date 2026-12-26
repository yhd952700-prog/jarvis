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
